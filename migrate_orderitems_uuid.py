"""
Safe SQLite Migration Script for OrderItem.variant_id
Fixes SQLite/PostgreSQL type mismatch by converting INTEGER to VARCHAR(36)
Executes a table rebuild since SQLite ALTER COLUMN TYPE is unsupported.
"""
import asyncio
import sqlite3

DB_PATH = "store_v2.db"

def migrate_order_items():
    print(f"Starting SQLite migration for {DB_PATH} ...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Start Transaction
        cursor.execute("BEGIN TRANSACTION;")

        print("1/4 Creating order_items_temp with VARCHAR(36)...")
        cursor.execute("""
            CREATE TABLE order_items_temp (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL REFERENCES orders(id),
                variant_id VARCHAR(36) NOT NULL REFERENCES product_variants(id),
                quantity INTEGER NOT NULL,
                unit_price FLOAT NOT NULL
            );
        """)

        print("2/4 Copying data to order_items_temp...")
        cursor.execute("""
            INSERT INTO order_items_temp (id, order_id, variant_id, quantity, unit_price)
            SELECT id, order_id, CAST(variant_id AS VARCHAR(36)), quantity, unit_price
            FROM order_items;
        """)

        print("3/4 Dropping old order_items table...")
        cursor.execute("DROP TABLE order_items;")

        print("4/4 Renaming order_items_temp to order_items...")
        cursor.execute("ALTER TABLE order_items_temp RENAME TO order_items;")

        cursor.execute("COMMIT;")
        print("Migration successful! `variant_id` is now VARCHAR(36).")

    except Exception as e:
        cursor.execute("ROLLBACK;")
        print(f"Migration failed! Rolled back changes. Error: {e}")

    finally:
        conn.close()

if __name__ == "__main__":
    migrate_order_items()
