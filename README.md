# NYC Charter Schools Map

An interactive map of every charter school in New York City, built to help parents see which charter schools exist, where they are, and what grades they serve.

**View the map: https://alexagill.github.io/charter-schools-map-nyc/**

## Using the map

- **See a school's details.** Click (or tap) a dot to open a panel with the school's name, borough, address, and grades served. On a computer, hovering over a dot shows the school's name.
- **Schools that share a building.** A dot with a number (2 or 3) marks a building with more than one school. The panel lists each one; tap a name to expand its details.
- **Search and filter.** Use the filter icon at the top right to:
  - search by school name (for example, "Success Academy"),
  - filter by borough,
  - filter by grades: Pre-K, Elementary (K–5), Middle (6–8), and High (9–12). A school shows up under a grade band if it serves any grade in that band.

  Filters work together: checking Brooklyn and Middle shows Brooklyn schools that serve grades 6–8. The header shows how many schools match, with a link to clear the filters.
- **About the data.** The ⓘ icon shows the data source and map credits.

The map is a single page with the data built in, so it also works by downloading `index.html` and opening it in a browser. An internet connection is still needed for the background map.

## About the data

**Source:** NYC Department of Education [Location Code Generation and Management System (LCGMS)](https://infohub.nyced.org/in-our-schools/operations/lcgms) school data, downloaded in December 2026. The DOE updates this data once a year, so some details may have changed since it was published.

The map includes the **288 charter schools** in the five boroughs.

**Coordinates.** The current DOE file doesn't include map coordinates, so they were filled in by address:
- 181 schools reuse coordinates from an older DOE file (kept in `data/raw/`), matched by street address.
- 107 schools were looked up with [NYC GeoSearch](https://geosearch.planninglabs.nyc/), the city's free address search.

`data/school_coordinates.csv` records where each school's coordinates came from.

**Decisions worth knowing about:**
- **School level comes from the grades served.** The DOE's own school-type labels often disagreed with the grades listed (for example, "Elementary" for a school serving K–8), so each school's level (Elementary School, Middle School, Elementary & Middle School, and so on) is worked out from its grades instead. That way the level and grade range in the panel always agree.
- **Success Academy Charter School – Bed-Stuy 2 is shown in Queens.** Its name refers to Bedford-Stuyvesant, a Brooklyn neighborhood, and its DOE school code is a Brooklyn code. But its current address in the DOE data is 92-53 Springfield Boulevard in Queens Village, Queens, and the ZIP code, tax lot, and neighborhood fields all agree. The map shows the school where its building is.
- **Special education isn't shown yet.** The DOE grade lists include an "SE" code for some schools. Its exact meaning needs to be confirmed, and showing it on only some schools could wrongly suggest the others don't serve students with disabilities (all NYC public schools must). It's kept in the cleaned data but left off the map for now.
- **Some names were tidied up.** For example, extra spaces were removed, and roman numerals typed with a lowercase L ("lV") were fixed to "IV".

## Ideas for future versions

- **More school details in the panel**, such as principal name, enrollment, and contact information.
- **Nearest public transportation**, such as the closest subway lines and stations.
- **Special education information**, once the meaning of the DOE's "SE" code is confirmed with families and the wording is settled.

## Updating the data

The cleaning script uses only Python 3's standard library; nothing to install.

1. Save the new DOE school file in `data/raw/`. Never edit the files in that folder. They're the untouched originals.
2. If the file name has changed, update `RAW` near the top of `scripts/clean_data.py`.
3. Run:
   ```
   python3 scripts/clean_data.py
   ```
4. Read the summary it prints:
   - schools read and kept, and rows removed (and why),
   - counts by borough and school level,
   - **notes**, including any address that NYC GeoSearch couldn't match exactly ("CHECK COORDINATES"). Look those up and fix them before publishing.
5. Push to GitHub. The site republishes automatically in about a minute.

The script updates three files in one step: the cleaned CSV, the coordinates file, and the data built into `index.html`. It only looks up addresses that are new or have changed since the last run; everything else is reused from `data/school_coordinates.csv`.

## Project files

| Path | What it is |
|---|---|
| `index.html` | The map: one self-contained page with the school data built in |
| `scripts/clean_data.py` | Cleans the raw DOE file, fills in coordinates, and updates the map's data |
| `data/charter_schools_clean.csv` | The cleaned list of 288 charter schools |
| `data/school_coordinates.csv` | Each school's coordinates and where they came from |
| `data/raw/` | The original DOE files, unchanged |
| `.github/workflows/pages.yml` | Publishes the map to GitHub Pages on every push |

## Credits

- School data: NYC Department of Education, [LCGMS](https://infohub.nyced.org/in-our-schools/operations/lcgms)
- Map tiles: © Esri, HERE, Garmin, © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, and the GIS user community
- Address lookups: [NYC GeoSearch](https://geosearch.planninglabs.nyc/) (NYC Department of City Planning)
- Map library: [Leaflet](https://leafletjs.com)
- Typeface: [Fraunces](https://fonts.google.com/specimen/Fraunces)
