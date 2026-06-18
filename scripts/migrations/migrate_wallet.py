"""
One-time migration script.
Adds the 'cost' column to the 'campaigns' table
and creates new wallet/transaction/message_logs tables if they don't exist.

Run: python migrate_wallet.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "store_v2.db")


def migrate():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 1. Add 'cost' column to campaigns if missing
        cursor.execute("PRAGMA table_info(campaigns)")
        columns = [info[1] for info in cursor.fetchall()]

        if "cost" not in columns:
            print("Adding 'cost' column to campaigns...")
            cursor.execute("ALTER TABLE campaigns ADD COLUMN cost REAL DEFAULT 0.0")
            print("  ✓ cost column added")
        else:
            print("  ✓ cost column already exists")

        # 2. Create messaging_wallets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messaging_wallets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sms_balance INTEGER DEFAULT 0,
                whatsapp_balance INTEGER DEFAULT 0,
                sms_provider VARCHAR(50),
                sms_provider_config JSON,
                whatsapp_provider VARCHAR(50),
                whatsapp_provider_config JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("  ✓ messaging_wallets table ready")

        # 3. Create wallet_transactions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wallet_id INTEGER NOT NULL REFERENCES messaging_wallets(id),
                transaction_type VARCHAR(20) NOT NULL,
                channel VARCHAR(20) NOT NULL,
                amount INTEGER NOT NULL,
                cost_sar REAL DEFAULT 0.0,
                description VARCHAR(500),
                reference_id VARCHAR(100),
                balance_after INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("  ✓ wallet_transactions table ready")

        # 4. Create message_logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id INTEGER NOT NULL REFERENCES campaigns(id),
                recipient_phone VARCHAR(20) NOT NULL,
                channel VARCHAR(20) NOT NULL,
                status VARCHAR(20) DEFAULT 'pending',
                provider_message_id VARCHAR(100),
                error_message VARCHAR(500),
                sent_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("  ✓ message_logs table ready")

        conn.commit()
        print("\n✅ Migration completed successfully!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        conn.rollback()
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
