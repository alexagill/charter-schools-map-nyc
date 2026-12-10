#!/usr/bin/env python3
"""Clean the raw DOE school file into a charter-school-only CSV for the map.

Usage:  python3 scripts/clean_data.py

Reads (never modified):
  data/raw/NYC DOE School Data.csv            current DOE school list (no coordinates)
  data/raw/LCGMS_SchoolData_additional_geocoded_fields_added_.csv
                                              older list, used only for its coordinates
Writes:
  data/charter_schools_clean.csv              the cleaned data for the map
  data/school_coordinates.csv                 where each school's coordinates came from
  index.html                                  the cleaned data is embedded so the map opens by double-click

Coordinates for each school are found in this order:
  1. data/school_coordinates.csv, if the school's address hasn't changed since the last run
  2. the older LCGMS file, matched by address (any school at the same address)
  3. NYC GeoSearch (free city geocoder, no key) — only for addresses still missing
"""
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/NYC DOE School Data.csv"
OLD_RAW = ROOT / "data/raw/LCGMS_SchoolData_additional_geocoded_fields_added_.csv"
OUT = ROOT / "data/charter_schools_clean.csv"
COORDS = ROOT / "data/school_coordinates.csv"
MAP_HTML = ROOT / "index.html"
GEOSEARCH = "https://geosearch.planninglabs.nyc/v2/search"

OUT_COLUMNS = [
    "school_id", "school_name", "borough", "address",
    "grades", "grade_range", "school_level", "latitude", "longitude",
]
COORD_COLUMNS = ["school_id", "school_name", "address", "latitude", "longitude", "source", "matched_address"]

# The first letter of the DOE location code identifies the borough; "O" means outside NYC.
BOROUGH_BY_CODE = {"M": "Manhattan", "X": "Bronx", "K": "Brooklyn", "Q": "Queens", "R": "Staten Island"}

# Street-type abbreviations to spell out (only when they are the last word of the address).
STREET_TYPES = {"AVE": "Avenue", "ST": "Street", "BLVD": "Boulevard", "PL": "Place", "RD": "Road", "PKWY": "Parkway"}

# Name fixes that a generic rule can't handle.
NAME_FIXES = {"The Uft Charter School": "The UFT Charter School"}

# Schools whose DOE code letter names a different borough than their actual building.
# Bed-Stuy 2's address, ZIP, tax lot and neighborhood in the DOE file all place it in Queens Village.
BOROUGH_FIXES = {"84K125": "Queens"}


def fix_roman_numerals(name):
    """Some names spell roman numerals with a lowercase L ("ll", "lV"); turn those into I's."""
    return " ".join(w.replace("l", "I") if re.fullmatch(r"[lIVX]+", w) and "l" in w else w for w in name.split(" "))

PK, SE = -1, 99  # sort keys for Pre-K and Special Education


def clean_spaces(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def clean_address(street, borough, zip_code):
    words = clean_spaces(street).upper().split(" ")
    if words[-1] in STREET_TYPES:
        words[-1] = STREET_TYPES[words[-1]].upper()
    # Title-case words, but keep ordinals like "28th" lowercase after the digits.
    words = [w.lower() if w[0].isdigit() else w.capitalize() for w in words]
    return f"{' '.join(words)}, {borough}, NY {zip_code.strip()}".strip()


def address_key(street):
    """Loose form of a street address for matching across files ("W 124TH ST" == "WEST 124 STREET")."""
    abbr = {"AVE": "AVENUE", "ST": "STREET", "BLVD": "BOULEVARD", "PL": "PLACE", "RD": "ROAD",
            "PKWY": "PARKWAY", "E": "EAST", "W": "WEST", "N": "NORTH", "S": "SOUTH"}
    words = re.sub(r"[.,]", " ", street.upper().replace("\xa0", " ")).split()
    words = [re.sub(r"^(\d+)(ST|ND|RD|TH)$", r"\1", w) for w in words]
    return " ".join(abbr.get(w, w) if i > 0 else w for i, w in enumerate(words))


def parse_grades(s):
    grades = set()
    for token in s.split(","):
        t = token.strip().upper()
        if not t:
            continue
        if t == "PK":
            grades.add(PK)
        elif t in ("K", "0K"):
            grades.add(0)
        elif t == "SE":
            grades.add(SE)
        elif t.isdigit():
            grades.add(int(t))
        else:
            raise ValueError(f"Unknown grade code {t!r}")
    return sorted(grades)


def grade_label(g):
    return {PK: "Pre-K", 0: "K", SE: "Special Ed"}.get(g, str(g))


def grade_range(grades):
    regular = [g for g in grades if g != SE]
    if not regular:
        return ""
    lo, hi = regular[0], regular[-1]
    return grade_label(lo) if lo == hi else f"{grade_label(lo)}–{grade_label(hi)}"


def school_level(grades):
    """Simplified level, derived from the grades so it always agrees with them."""
    regular = [g for g in grades if g != SE]
    if not regular:
        return ""
    lo, hi = regular[0], regular[-1]
    if lo >= 9:
        return "High School"
    if lo >= 5:  # starts at a middle-school grade
        return "Middle School" if hi <= 8 else "Middle & High School"
    if hi <= 6:
        return "Elementary School"
    return "Elementary & Middle School" if hi <= 8 else "Elementary through High School"


def load_old_coordinates():
    """Address key -> (lat, lon) from the older geocoded LCGMS file (all schools, not just charters)."""
    coords = {}
    with open(OLD_RAW, encoding="cp1252", newline="") as f:
        for r in csv.DictReader(f):
            if r["Latitude"].strip():
                coords.setdefault(address_key(r["Primary Address"]), (r["Latitude"].strip(), r["Longitude"].strip()))
    return coords


def load_previous_lookups():
    """school_id -> row from the last run's data/school_coordinates.csv."""
    if not COORDS.exists():
        return {}
    with open(COORDS, encoding="utf-8", newline="") as f:
        return {r["school_id"]: r for r in csv.DictReader(f)}


def geosearch_query(text):
    url = GEOSEARCH + "?" + urllib.parse.urlencode({"text": text, "size": 10})
    with urllib.request.urlopen(url, timeout=30) as resp:
        features = json.load(resp)["features"]
    time.sleep(0.2)  # be polite to the city's server
    return features


def geosearch(address, borough):
    """Look up one address with NYC GeoSearch. Returns (lat, lon, matched_label, problem)."""
    house_number = address.split(" ")[0].upper()

    def exact(features):
        # The top result isn't always the right building, so look for the same house number and borough.
        return next((f for f in features
                     if f["properties"].get("label", "").split(" ")[0] == house_number
                     and f["properties"].get("borough") == borough), None)

    features = geosearch_query(address)
    f = exact(features)
    if not f:
        # A wrong ZIP in the source data can pull results to the wrong block; retry with street + borough only.
        street = address.split(",")[0]
        f = exact(geosearch_query(f"{street}, {borough}"))
    if not f and not features:
        return "", "", "", "no match found"
    f = f or features[0]
    lon, lat = f["geometry"]["coordinates"]
    props = f["properties"]
    label = props.get("label", "")
    problem = ""
    if props.get("borough") != borough:
        problem = f"matched in {props.get('borough')}, expected {borough}"
    elif label.split(" ")[0] != address.split(" ")[0].upper():
        problem = "house number differs from match"
    return f"{lat:.6f}", f"{lon:.6f}", label, problem


def embed_in_map(schools):
    """Replace the data block in index.html with the cleaned schools."""
    html = MAP_HTML.read_text(encoding="utf-8")
    start, end = "/* SCHOOL_DATA_START */", "/* SCHOOL_DATA_END */"
    before, rest = html.split(start, 1)
    _, after = rest.split(end, 1)
    rows = ",\n".join("      " + json.dumps(s, ensure_ascii=False).replace("</", "<\\/") for s in schools)
    block = f"{start}\n    const SCHOOLS = [\n{rows}\n    ];\n    {end}"
    MAP_HTML.write_text(before + block + after, encoding="utf-8")


def main():
    with open(RAW, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    old_coords = load_old_coordinates()
    previous = load_previous_lookups()

    removed = Counter()
    notes = []
    kept, coord_rows = [], []
    for r in rows:
        if r["Managed By Name"].strip() != "Charter":
            removed["not a charter school"] += 1
            continue
        borough = BOROUGH_BY_CODE.get(r["Location Code"].strip()[:1])
        if not borough:
            removed[f"outside NYC ({clean_spaces(r['City']).title()})"] += 1
            continue

        name = fix_roman_numerals(clean_spaces(r["Location Name"]))
        name = NAME_FIXES.get(name, name)
        school_id = r["ATS System Code"].strip() or r["Location Code"].strip()
        if school_id in BOROUGH_FIXES:
            notes.append(f"{name}: borough set to {BOROUGH_FIXES[school_id]} (code letter says {borough})")
            borough = BOROUGH_FIXES[school_id]
        address = clean_address(r["Primary Address"], borough, r["Zip"])

        grades_raw = r["Grades"]
        if not grades_raw.strip():
            grades_raw = r["Grades Final"]
            notes.append(f"{name}: no Grades listed, used Grades Final ({grades_raw})")
        grades = parse_grades(grades_raw)

        prev = previous.get(school_id)
        if prev and prev["address"] == address and prev["latitude"]:
            lat, lon, source, matched = prev["latitude"], prev["longitude"], prev["source"], prev["matched_address"]
        elif address_key(r["Primary Address"]) in old_coords:
            (lat, lon), source, matched = old_coords[address_key(r["Primary Address"])], "older LCGMS file", ""
        else:
            lat, lon, matched, problem = geosearch(address, borough)
            source = "NYC GeoSearch"
            if problem:
                notes.append(f"{name}: CHECK COORDINATES — {problem} ({address} -> {matched or 'nothing'})")
        if not lat:
            notes.append(f"{name}: no coordinates — will not appear on the map")

        kept.append({
            "school_id": school_id,
            "school_name": name,
            "borough": borough,
            "address": address,
            "grades": ", ".join(grade_label(g) for g in grades),
            "grade_range": grade_range(grades),
            "school_level": school_level(grades),
            "latitude": lat,
            "longitude": lon,
        })
        coord_rows.append({"school_id": school_id, "school_name": name, "address": address,
                           "latitude": lat, "longitude": lon, "source": source, "matched_address": matched})

    kept.sort(key=lambda s: s["school_name"].lower())
    coord_rows.sort(key=lambda s: s["school_name"].lower())
    for path, columns, data in ((OUT, OUT_COLUMNS, kept), (COORDS, COORD_COLUMNS, coord_rows)):
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(data)
    embed_in_map(kept)

    print(f"Schools read:  {len(rows)}")
    print(f"Schools kept:  {len(kept)}")
    print("Rows removed:")
    for reason, n in sorted(removed.items(), key=lambda x: -x[1]):
        print(f"  {n:5}  {reason}")
    print("\nCoordinates from:", dict(Counter(c["source"] for c in coord_rows).most_common()))
    print("By borough:      ", dict(Counter(s["borough"] for s in kept).most_common()))
    print("By school level: ", dict(Counter(s["school_level"] for s in kept).most_common()))
    if notes:
        print("\nNotes:")
        for n in notes:
            print("  -", n)
    print(f"\nWrote {OUT.relative_to(ROOT)} and {COORDS.relative_to(ROOT)}, and updated the data in {MAP_HTML.name}")


if __name__ == "__main__":
    main()
