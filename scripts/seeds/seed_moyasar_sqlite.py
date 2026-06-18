import sqlite3
import json
import datetime

def seed():
    conn = sqlite3.connect("store_v2.db")
    cursor = conn.cursor()
    
    # Check if moyasar exists
    cursor.execute("SELECT id FROM payment_gateways WHERE slug = 'moyasar'")
    row = cursor.fetchone()
    
    config = json.dumps({
        "publishable_key": "pk_test_vcFUhjZQxPU5zP8YqQdFqXZ3F1F1Qk6QvB5A2xZ1",
        "secret_key": "sk_test_mockkey"
    })
    
    if row:
        print("Updating existing Moyasar gateway...")
        cursor.execute(
            "UPDATE payment_gateways SET config = ?, is_active = 1 WHERE slug = 'moyasar'",
            (config,)
        )
    else:
        print("Inserting Moyasar gateway...")
        now = datetime.datetime.now().isoformat()
        cursor.execute(
            '''INSERT INTO payment_gateways (name, slug, is_active, type, config, icon_url, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            ('Moyasar', 'moyasar', 1, 'SANDBOX', config, '/static/images/payment/moyasar.png', now, now)
        )
        
    conn.commit()
    conn.close()
    print("Moyasar seeded successfully via sqlite3!")

if __name__ == '__main__':
    seed()
