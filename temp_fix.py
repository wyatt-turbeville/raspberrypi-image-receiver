from pathlib import Path
import datetime, re, sqlite3
from exif import Image

db_path = 'turf_plot.db'

def insert_row(img_datetime, file_path, file_name, camera_id, plot_id):
    try:
        with sqlite3.connect(db_path) as conn:
        
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO image (datetime, path, name, camera_id, plot_id) VALUES (?, ?, ?, ?, ?)
                """,
                (img_datetime, file_path, file_name, camera_id, plot_id,)
            )

            conn.commit()

            print("Image row inserted successfully.")
    
    except sqlite3.OperationalError as e:
            print("Failed to insert image row: ", e)

def check_row(img_datetime, file_path, file_name, camera_id, plot_id):
    try:
        with sqlite3.connect(db_path) as conn:
        
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT 1
                FROM image
                WHERE datetime = ?
                    AND path = ?
                    AND name = ?
                    AND camera_id = ?
                    AND plot_id = ?;
                """,
                (img_datetime, file_path, file_name, camera_id, plot_id,)
            )

            row = cursor.fetchone()
            return row is not None
        
    except sqlite3.OperationalError as e:
        print("Failed to select image row: ", e)
        return False

# Finds all .jpg files
directory = Path("/home/user/Pictures")
files = list(directory.rglob("*.jpg"))
total_count = 0

for img in files:

    file_path = str(img)
    file_name = str(img.name)

    with open(img, "rb") as image_file:
        meta_image = Image(image_file)
        if meta_image.has_exif and hasattr(meta_image, "datetime_original"):
            img_datetime = datetime.datetime.strptime(
                meta_image.datetime_original, "%Y:%m:%d %H:%M:%S"
            )
    
    match = re.match(r"^device(\d+)_plot(\d+)", file_name)
    if match:
        camera_id = int(match.group(1))
        plot_id = int(match.group(2))
    else:
        continue

    statement = check_row(img_datetime, file_path, file_name, camera_id, plot_id)
    if statement is not True:
        insert_row(img_datetime, file_path, file_name, camera_id, plot_id)
        total_count += 1

print("Total count of images recovered to database:", total_count)