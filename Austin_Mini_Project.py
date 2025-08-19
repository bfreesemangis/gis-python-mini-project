# Algorithm:
# Import modules (arcpy, csv, os).
# Set workspace to Austin.gdb and create a results folder ("Austin_Results") if the folder does not already exist, allow overwriting.
# Create a CSV file within the results folder (will be used in Part 2).
# Create a new geodatabase "Austannum.gdb" inside the results folder:
#   - If "Austannum.gdb" already exists, delete it.
#   - Copy all contents from Austin.gdb into Austannum.gdb.
#   - Switch workspace to Austannum.gdb.
# Rename all datasets, feature classes, and tables that contain "Austin" to "Austannum".
# For all text fields inside datasets, feature classes, or tables:
#   - If the field is too short for "Austannum", create a bigger field, copy the data, replace the text, delete old field, and rename new one.
#   - If field is not too short, replace "Austin" with "Austannum" directly.
# Create variables for feature classes ("streets" and "schools")
# Create a list (track_streets) to track changed streets.
# Select all streets within 250 meters of schools.
# Create and open CSV file with headers ("StreetName", "OldSpeed", "NewSpeed").
# For the selected streets:
#   - Reduce speed by 10.
#   - Update geodatabase with change.
#   - Write street name, old speed, and new speed to CSV.
#   - Track changed streets in list so they are not updated twice.
# Clear street selection.
# For all other streets:
#   - If speed is less than or equal to 40, reduce by 5.
#   - If speed is greater than 40, reduce by 10.
# Save all updated street names and close CSV.

# Code:

# import arcpy, csv, and os
import arcpy
import csv
import os

# inputs
austin = "D:/workspace/data/Austin_Data/Austin.gdb"
austin_results = "D:/workspace/data/Austin_Data/Austin_Results"
austin_streets = "D:/workspace/data/Austin_Data/Austin_Results/Austin_Streets.csv"

# set workspace to Austin.gdb
arcpy.env.workspace = austin
arcpy.env.overwriteOutput = True

# print if output folder has been created or not
if not os.path.exists(austin_results):
    os.mkdir(austin_results)
    print(f"Folder 'Austin_Results' was created at {austin_results}")
else:
    print(f"Folder already exists at {austin_results}")


# Part 1
# new geodatabase and path using CreateFileGDB tool, delete if already exists
gdb_path = os.path.join(austin_results, "Austannum.gdb")
if arcpy.Exists(gdb_path):
    arcpy.Delete_management(gdb_path)

austannum = arcpy.management.CreateFileGDB(austin_results, "Austannum.gdb")[0]

# copy all content to new gdb
arcpy.Copy_management(arcpy.env.workspace, austannum)
arcpy.env.workspace = austannum
print(arcpy.env.workspace)

# rename functions to replace all forms of "Austin"
def replace_austin(text):
    return text.replace("Austin", "Austannum").replace("austin", "Austannum").replace("AUSTIN", "Austannum")

def rename_item(name):
    return replace_austin(name) if "austin" in name.lower() else name

# rename all feature datasets, feature classes, and tables containing name "Austin"
for ds in arcpy.ListDatasets() or []:
    if "austin" in ds.lower():
        arcpy.Rename_management(ds, rename_item(ds))

for fc in arcpy.ListFeatureClasses() or []:
    if "austin" in fc.lower():
        arcpy.Rename_management(fc, rename_item(fc))

for table in arcpy.ListTables() or []:
    if "austin" in table.lower():
        arcpy.Rename_management(table, rename_item(table))

# store all feature classes and tables
all_items = []
for ds in arcpy.ListDatasets() or [""]:
    if ds:
        all_items += arcpy.ListFeatureClasses(feature_dataset=ds)
    else:
        all_items += arcpy.ListFeatureClasses()
all_items += arcpy.ListTables() or []


# loop all feature classes and tables
# look for text fields in every column
# if text field is too short to hold "Austannum", create a bigger field
# copy and replace "Austin" with "Austannum"
# delete the old field and rename the new field the old field name
for item in all_items:
    if not arcpy.Exists(item):
        continue
    try:
        for field in arcpy.ListFields(item):
            if field.type == "String":
                if field.length < 9:
                    temp_field = field.name + "_new"
                    arcpy.AddField_management(item, temp_field, "TEXT", field_length=10)
                    with arcpy.da.UpdateCursor(item, [field.name, temp_field]) as cursor:
                        for row in cursor:
                            if row[0]:
                                row[1] = replace_austin(row[0])
                                cursor.updateRow(row)
                    arcpy.DeleteField_management(item, [field.name])
                    arcpy.AlterField_management(item, temp_field, new_field_name=field.name)
                else:
                    with arcpy.da.UpdateCursor(item, [field.name]) as cursor:
                        for row in cursor:
                            if row[0]:
                                row[0] = replace_austin(row[0])
                                cursor.updateRow(row)

# due to large data and formatting, skip items that cause errors
    except Exception as e:
        print(f"Skipping {item} due to error: {e}")

print(f"{austin} replaced with {austannum}")

# Part 2
# variables for feature classes
streets = "streets"
schools = "schools"

# create list to store processed streets
track_streets = []

# create a temporary feature layer and select streets near schools
streets_layer = "streets_layer"
arcpy.MakeFeatureLayer_management(streets, streets_layer)
arcpy.SelectLayerByLocation_management(streets_layer, "WITHIN_A_DISTANCE", schools, "250 Meters")

# open csv to write
with open(austin_streets, "w", newline="") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["StreetName", "OldSpeed", "NewSpeed"])

# loop the selected streets within 250 meters of schools
# get street name and get current speed
# reduce speed by 10, update speed change in data, save change, and write to csv
    with arcpy.da.UpdateCursor(streets_layer, ["STREET_NAM", "SPEED_LIMI"]) as u_cursor:
        for row in u_cursor:
            street_name = row[0]
            old_speed = row[1]
            if street_name and street_name not in track_streets:
                track_streets.append(street_name)
                new_speed = old_speed - 10
                row[1] = new_speed
                u_cursor.updateRow(row)
                writer.writerow([street_name, old_speed, new_speed])
print(f"{streets} within 250 meters of {schools} updated")

# clear selection
arcpy.SelectLayerByAttribute_management(streets_layer, "CLEAR_SELECTION")

# loop all streets
# get street name and current speed
# if speed was less than or equal to 40, reduce by 5; if not (greater than 40), reduce by 10, and save change
with arcpy.da.UpdateCursor(streets_layer, ["STREET_NAM", "SPEED_LIMI"]) as u_cursor:
    for row in u_cursor:
        street_name = row[0]
        old_speed = row[1]
        if street_name not in track_streets and old_speed:
            if old_speed <= 40:
                row[1] = old_speed - 5
            else:
                row[1] = old_speed - 10
            u_cursor.updateRow(row)
print(f"All other {streets} updated")