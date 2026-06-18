import sqlite3
import time

migrations = [
    # shipping_zones
    ("shipping_zones", "name_ar",            "VARCHAR(100) DEFAULT ''"),
    ("shipping_zones", "name_en",            "VARCHAR(100) DEFAULT ''"),
    ("shipping_zones", "zone_type",          "VARCHAR(20) DEFAULT 'region'"),
    ("shipping_zones", "country_code",       "VARCHAR(5)"),
    ("shipping_zones", "cities",             "TEXT"),  
    ("shipping_zones", "sort_order",         "INTEGER DEFAULT 0"),
    ("shipping_zones", "status",             "BOOLEAN DEFAULT 1"),
    ("shipping_zones", "delivery_days_min",  "INTEGER DEFAULT 1"),
    ("shipping_zones", "delivery_days_max",  "INTEGER DEFAULT 5"),
    ("shipping_zones", "notes",              "TEXT"),
    ("shipping_zones", "deleted_at",         "DATETIME"),
    # shipping_rates
    ("shipping_rates", "method_id",          "INTEGER REFERENCES shipping_methods(id)"),
]

def run():
    print("Starting manual migration...")
    # 30-second timeout to wait for any uvicorn locks
    conn = sqlite3.connect('store_v2.db', timeout=30.0)
    conn.isolation_level = None # auto-commit mode
    cur = conn.cursor()
    
    for table, column, col_def in migrations:
        try:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")
            print(f"✅ Added {table}.{column}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e).lower():
                print(f"ℹ️ Column {table}.{column} already exists")
            else:
                print(f"❌ Error on {table}.{column}: {e}")
        except Exception as e:
            print(f"❌ Error on {table}.{column}: {e}")
            
    conn.close()
    print("Migration complete.")

if __name__ == '__main__':
    run()
