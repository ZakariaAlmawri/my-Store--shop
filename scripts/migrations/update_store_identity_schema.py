import sqlite3
import os

DB_PATH = "store_v2.db"

def add_columns():
    if not os.path.exists(DB_PATH):
        print(f"Error: Database file not found at {DB_PATH}")
        return

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        columns_to_add = [
            ("primary_color", "VARCHAR(7) DEFAULT '#4f46e5'"),
            ("secondary_color", "VARCHAR(7) DEFAULT '#f8fafc'"),
            ("logo_ar_url", "VARCHAR(500)"),
            ("logo_en_url", "VARCHAR(500)"),
            ("favicon_url", "VARCHAR(500)"),
            ("cover_image_url", "VARCHAR(500)"),
            ("copyright_text_ar", "VARCHAR(500)"),
            ("copyright_text_en", "VARCHAR(500)"),
            ("browser_title", "VARCHAR(255)"),
            ("social_instagram", "VARCHAR(500)"),
            ("social_facebook", "VARCHAR(500)"),
            ("social_twitter", "VARCHAR(500)"),
            ("social_tiktok", "VARCHAR(500)"),
            ("social_snapchat", "VARCHAR(500)"),
            ("social_maroof", "VARCHAR(500)"),
            ("social_website", "VARCHAR(500)")
        ]

        # Get existing columns
        # cursor.execute("PRAGMA table_info(store_settings)")
        # existing_cols = {row[1] for row in cursor.fetchall()}
        
        # Safe add
        for col_name, col_type in columns_to_add:
            try:
                print(f"Adding column {col_name}...")
                cursor.execute(f"ALTER TABLE store_settings ADD COLUMN {col_name} {col_type}")
            except sqlite3.OperationalError as e:
                if "duplicate column" in str(e):
                    print(f"Column {col_name} already exists.")
                else:
                    print(f"Error adding {col_name}: {e}")

        conn.commit()
        print("Schema update completed successfully.")

    except Exception as e:
        print(f"Critial Error: {e}")
    finally:
        if conn: conn.close()

if __name__ == "__main__":
    add_columns()
