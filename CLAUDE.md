# About this project
We’re building a map of all charter schools in NYC to make it easy for parents to understand which charter schools exist, where they are, what grades they support and some other details. 

# Output
The output will be a map of NYC with all charter schools plotted, a hover state (on desktop only) that shows the name of the school, and a click state that opens a panel to display additional details including
School Name
Borough
Address
Grade levels available

Do not add other data to the map without asking first

The map will support light filtering by borough and grade levels available at the school, plus a search on school name (e.g. "Success Academy" shows only schools with that in their name).

## The Map
Use a free mapping tool like OpenStreetMap so that anyone can open the file from github and view the map. Logins, authentication, or API keys should not be required.

## Desktop Experience
Map supports hover states to display a school name and click to open a panel to the right of the map with key information. 
The panel can be closed with an X option. Alternatively, clicking on a new school just replaces the data in the already open panel.
A filter option is available at the top of the map to select and apply filters. Show the number of items that match as the user selects filters.

## Mobile Experience
Map supports click to display key info. That key info pulls up in a panel from the bottom of the page and can be closed with an x option.
A filter option is available at the top of the map to select and apply filters. This opens a full page filter menu that disappears when a user submits or cancels the filter options. Show the number of items that match as the user selects filters.

## Multiple Schools
Some schools might have multiple subschools at one coordinate. In these cases, show all of them in the panel with an open close option to display the details for each of the subschools


The output is a single index.html delivered through GitHub. No build step, data should be embedded in the file so it opens by double-click.


# Project Steps

We’ll build and test step by step. Finish each step, summarize what you did, and wait for my go-ahead before starting the next one.

## Step 1 Data Cleanup

### Part A: Inspect (read-only)
Look at the file and report back on the following. Do not clean, change, or
move any data until I respond.

- Whether every field we need is present: school name, address, borough,
  full grade list, grade summary, latitude and longitude. List any that are
  missing or often blank.
- Whether the file contains only charter schools, or has a field that
  identifies them
- Inconsistent data that needs normalizing (formatting, spelling,
  duplicates, coordinates outside NYC, etc.)
- All the unique values in the grade summary field, since they will become
  the grade filter options
- How many schools share the same coordinates

### Part B: Clean (after I approve)
- Propose the final list of columns and which source column each comes from.
  Wait for my approval before dropping anything.
- Do the renaming and trimming in a script saved in the repo, not by hand,
  so the process can be re-run.
- Have the script print a short summary: schools read, schools kept, and
  any rows removed and why.
- Write the result to the cleaned CSV, with only the fields we need.

### Raw data
Save the original source CSV, unchanged, in `data/raw/` in the repo so it is
available for future projects. Never edit it.

## Step 2 Build the Map

### Using the coordinates, build a map that plots all of the schools in the list.
### Support a hover state that shows the school name for desktop only. If there’s more than one school at the location, show all school names on hover and show each one in a collapsed view inside the panel.
### Flag any schools that you were unable to plot in the map.

## Step 3 Build the Panel

### Create the desktop and mobile panel experiences. 

Ensure that they open when a school is tapped in the map and that they close when someone selects an X within the panel

Ensure that data in the panel changes appropriately when a new school is clicked from the map.

### Data to display in the panel
School name: Bold, Largest font
Borough
School Address
Grades Served
If a field is missing show ‘Information not available’ in it’s place in the panel

## Step 4 Build the Filters

## #Add a filter option for desktop and mobile as described above. 
Applying the filters should update the map to only show schools that meet the selected criteria.
- School name search: case- and punctuation-insensitive, matches the words anywhere in the name.
- Borough: checkboxes for the five boroughs.
- Grades: grade-band checkboxes (Pre-K, Elementary K–5, Middle 6–8, High 9–12); a school matches a band if it serves any grade in it.
- Options within one filter combine with OR; different filters combine with AND.
- Desktop applies changes immediately and offers a "Zoom to results" button; mobile zooms to the results when the user taps "Show N schools".

# Completion State

This is complete when every school in the data appears on the map, the filters work together, the panel works on mobile, and the plan's fields all show up in the panel.

# Delivery

An html file that can be opened by anyone with access to the github project
a README 
The cleaned CSV must live in the repo
GitHub Pages should be turned on.

# Stretch
There may be a stretch step to find the nearest subway to the school, that will come from another data set that we’ll add at the end if we pursue this stretch goal.
