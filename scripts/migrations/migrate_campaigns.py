"""
Migration script to add new columns to campaigns table
"""
import sqlite3

def migrate():
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()
    
    # Check if campaigns table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='campaigns'")
    table_exists = cursor.fetchone()
    print(f'Table exists: {table_exists}')
    
    if table_exists:
        # Get current columns
        cursor.execute('PRAGMA table_info(campaigns)')
        columns = [col[1] for col in cursor.fetchall()]
        print(f'Current columns: {columns}')
        
        # Add missing columns
        try:
            if 'channel' not in columns:
                cursor.execute('ALTER TABLE campaigns ADD COLUMN channel VARCHAR(20) DEFAULT "sms"')
                print('Added channel column')
        except Exception as e:
            print(f'Error adding channel: {e}')
            
        try:
            if 'subject' not in columns:
                cursor.execute('ALTER TABLE campaigns ADD COLUMN subject VARCHAR(255)')
                print('Added subject column')
        except Exception as e:
            print(f'Error adding subject: {e}')
            
        try:
            if 'sent_count' not in columns:
                cursor.execute('ALTER TABLE campaigns ADD COLUMN sent_count INTEGER DEFAULT 0')
                print('Added sent_count column')
        except Exception as e:
            print(f'Error adding sent_count: {e}')
        
        conn.commit()
        
        # Verify
        cursor.execute('PRAGMA table_info(campaigns)')
        columns = [col[1] for col in cursor.fetchall()]
        print(f'Updated columns: {columns}')
    else:
        print('Table does not exist - creating it now')
        cursor.execute('''
            CREATE TABLE campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(255) NOT NULL,
                channel VARCHAR(20) DEFAULT 'sms',
                subject VARCHAR(255),
                message TEXT NOT NULL,
                scheduled_at DATETIME,
                status VARCHAR(20) DEFAULT 'draft',
                sent_count INTEGER DEFAULT 0,
                group_id INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME,
                FOREIGN KEY (group_id) REFERENCES customer_groups(id)
            )
        ''')
        conn.commit()
        print('Created campaigns table')
    
    conn.close()
    print('Migration completed successfully!')

if __name__ == '__main__':
    migrate()
