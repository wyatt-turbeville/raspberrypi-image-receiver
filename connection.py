import sqlite3, time, os

db_path = 'turf_plot.db'

sql_table_statements = [ 
    """CREATE TABLE IF NOT EXISTS camera (
        camera_id INTEGER PRIMARY KEY, 
        camera_angle INT NOT NULL
    );""",

    """CREATE TABLE IF NOT EXISTS image (
        image_id INTEGER PRIMARY KEY, 
        datetime DATETIME NOT NULL,
        path TEXT NOT NULL,
        name TEXT NOT NULL,
        camera_id INT NOT NULL,
        plot_id INT NOT NULL,
        FOREIGN KEY (camera_id) REFERENCES camera (camera_id)
    );""",

    """CREATE TABLE IF NOT EXISTS analysis (
        analysis_id INT PRIMARY KEY,
        type TEXT NOT NULL,
        result REAL NOT NULL,
        image_id INT NOT NULL,
        FOREIGN KEY (image_id) REFERENCES image (image_id) ON DELETE CASCADE,
        UNIQUE (analysis_id, image_id)
    );"""
]

sql_row_statements = [
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (-1, 90)""", # control row
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (1, 10)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (2, 20)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (3, 30)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (4, 40)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (5, 50)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (6, 60)""",
    """INSERT OR IGNORE INTO camera (camera_id, camera_angle) VALUES (7, 70)"""
]

def initTables():
    try:
        with sqlite3.connect(db_path) as conn:

            cursor = conn.cursor()

            for statement in sql_table_statements:
                cursor.execute(statement)

            conn.commit()

            print("Tables created successfully.")

    except sqlite3.OperationalError as e:
        print("Failed to create tables: ", e)

def initRows():
    try:
        with sqlite3.connect(db_path) as conn:

            cursor = conn.cursor()

            for statement in sql_row_statements:
                cursor.execute(statement)

            conn.commit()

            print("Rows created successfully.")

    except sqlite3.OperationalError as e:
        print("Failed to create rows: ", e)

def insertPictureData(plot_id, camera_id, datetime, path, name):
    last_error = None
    max_retries = 5

    for attempt in range(max_retries + 1):
        try:
            with sqlite3.connect(db_path, timeout=30.0, isolation_level=None) as conn:

                conn.execute("PRAGMA busy_timeout = 30000;")
                conn.execute("PRAGMA journal_mode = WAL;")
                conn.execute("PRAGMA synchronous = NORMAL;")
                conn.execute("PRAGMA foreign_keys = ON;")
                cursor = conn.cursor()

                cursor.execute(
                    """
                    INSERT INTO image (datetime, path, name, camera_id, plot_id) VALUES (?, ?, ?, ?, ?)
                    """,
                    (datetime, path, name, camera_id, plot_id,)
                )

                conn.commit()
                print("Image row inserted successfully.")
                return

        except sqlite3.OperationalError as e:
            last_error = e
            msg = str(e).lower()
            is_transient_lock = "locked" in msg or "busy" in msg
            if is_transient_lock and attempt < max_retries:
                time.sleep(0.05 * (2 ** attempt))
                continue
            print("Failed to insert image row:", e)
            raise

    if last_error is not None:
        raise last_error
    
def insertAnalysisData(type, result, image_id):
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA busy_timeout = 30000;")
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO analysis (type, result, image_id) VALUES (?, ?, ?)
                """,
                (type, result, image_id)
            )

            conn.commit()

            print("Analysis row inserted successfully.")

    except sqlite3.OperationalError as e:
        print("Failed to insert analysis row: ", e)

def countCameras():
    try:
        with sqlite3.connect(db_path) as conn:
        
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT camera_id FROM camera
                """
            )

            camera_ids = [row[0] for row in cursor.fetchall()]
            print("Select camera_id successful.")
            return camera_ids

    except sqlite3.OperationalError as e:
        print("Failed to select camera_id from camera table: ", e)

def footerDisplay():
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT COUNT(*) FROM camera
                """
            )
            camera_count = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT COUNT(*) FROM image
                """
            )
            image_count = cursor.fetchone()[0]

            count_list = {
                "camera_count": camera_count,
                "image_count": image_count
            }

            print("Select count successful.")
            return count_list
            
    except sqlite3.OperationalError as e:
        print("Failed to select count from camera table: ", e)

def folderList(camera_id):
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT image_id, name FROM image WHERE camera_id = ?
                """,
                (camera_id,)
            )

            images = cursor.fetchall()

            print("Select image_id, name successful.")
            return images

    except sqlite3.OperationalError as e:
        print("Failed to select image_id, name from image table: ", e)

def dbImagePath(image_id):
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT path FROM image WHERE image_id = ?
                """,
                (image_id,)
            )

            imagePath = cursor.fetchone()[0]

            print("Select path successful.")
            return imagePath

    except sqlite3.OperationalError as e:
        print("Failed to select path from image table: ", e)

def tenPull():
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT p.image_id, p.path
                FROM image p
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM analysis c
                    WHERE c.image_id = p.image_id
                ) LIMIT 10;
                """
            )

            images = cursor.fetchall()

            print("Select 10 successful.")
            return images

    except sqlite3.OperationalError as e:
        print("Failed to select 10 from image table: ", e)

def get_control_dates(control_id=-1):
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA busy_timeout = 30000;")
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT DISTINCT datetime
                FROM image 
                WHERE camera_id = ?
                """,
                (control_id,)
            )

            dates = [row[0].split()[0] for row in cursor.fetchall()]

            print("Select Distinct datetime successful.")
            return dates

    except sqlite3.OperationalError as e:
        print("Failed to select Distinct datetime from image table: ", e)
        return None

def get_control_pictures(date, control_id=-1):
    try:
        with sqlite3.connect(db_path) as conn:

            conn.execute("PRAGMA busy_timeout = 30000;")
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT name
                FROM image 
                WHERE camera_id = ?
                    AND datetime LIKE ?
                """,
                (control_id, f"%{date}%",)
            )

            pictures = [os.path.splitext(row[0])[0] for row in cursor.fetchall()]

            print("Select Distinct datetime successful.")
            return pictures

    except sqlite3.OperationalError as e:
        print("Failed to select Distinct datetime from image table: ", e)
        return None

def specificSearch(selected_plots, selected_tests, s_date, e_date):
    try:
        with sqlite3.connect(db_path) as conn:

            plot_placeholders = ", ".join("?" for _ in selected_plots)
            test_placeholders = ", ".join("?" for _ in selected_tests)

            conn.execute("PRAGMA foreign_keys = ON;")
            cursor = conn.cursor()

            cursor.execute(
                f"""
                SELECT c.camera_id, c.camera_angle, i.plot_id, i.datetime, a.type, a.result
                FROM image AS i
                INNER JOIN camera AS c
                    ON i.camera_id = c.camera_id
                INNER JOIN analysis AS a
                    ON i.image_id = a.image_id
                WHERE c.camera_id IN ({plot_placeholders})
                    AND a.type IN ({test_placeholders})
                    AND i.datetime BETWEEN ? AND ?;
                """,
                (*selected_plots, *selected_tests, s_date, e_date,)
            )

            images = cursor.fetchall()

            print("Select specified successful.")
            return images

    except sqlite3.OperationalError as e:
        print("Failed to select from table using specified inputs: ", e)