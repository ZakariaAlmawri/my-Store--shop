"""
Migration script for Coupon System Enhancements.
Adds new columns to 'coupons' table and creates association tables.
Run: python migrate_coupons.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "store_v2.db")

def migrate():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 1. Add new columns to 'coupons' table
        new_columns = [
            ("description", "VARCHAR(255)"),
            ("max_discount_value", "FLOAT"),
            ("free_shipping", "BOOLEAN DEFAULT 0"),
            ("min_purchase_amount", "FLOAT DEFAULT 0"),
            ("usage_limit_per_user", "INTEGER"),
            ("applicable_to", "VARCHAR(20) DEFAULT 'all'"),
            ("exclude_discounted_products", "BOOLEAN DEFAULT 0"),
            ("sales_channels", "JSON DEFAULT '{}'")
        ]

        print("Checking/Adding columns to 'coupons' table...")
        # Get existing columns
        cursor.execute("PRAGMA table_info(coupons)")
        existing_cols = {row[1] for row in cursor.fetchall()}

        for col_name, col_type in new_columns:
            if col_name not in existing_cols:
                print(f"  + Adding column: {col_name}")
                cursor.execute(f"ALTER TABLE coupons ADD COLUMN {col_name} {col_type}")
            else:
                print(f"  - Column {col_name} already exists.")

        # 2. Create association tables
        print("Creating association tables...")
        
        # coupon_categories
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS coupon_categories (
            coupon_id INTEGER NOT NULL,
            category_id VARCHAR(36) NOT NULL,
            PRIMARY KEY (coupon_id, category_id),
            FOREIGN KEY (coupon_id) REFERENCES coupons(id) ON DELETE CASCADE
        )
        """)
        print("  ✓ coupon_categories table ready")

        # coupon_products
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS coupon_products (
            coupon_id INTEGER NOT NULL,
            product_id VARCHAR(36) NOT NULL,
            PRIMARY KEY (coupon_id, product_id),
            FOREIGN KEY (coupon_id) REFERENCES coupons(id) ON DELETE CASCADE
        )
        """)
        print("  ✓ coupon_products table ready")

        conn.commit()
        print("\n✅ Coupon migration completed successfully!")

    except Exception as e:
        conn.rollback()
        print(f"\n❌ Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        migrate()
    else:
        print(f"❌ Database file not found at {DB_PATH}")
