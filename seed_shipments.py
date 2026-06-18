import asyncio
from datetime import datetime
import sqlite3
import random

def seed_shipments():
    print("Seeding testing data manually via SQL...")
    conn = sqlite3.connect("store_v2.db")
    cursor = conn.cursor()
    
    # Check if we have required entities
    cursor.execute("SELECT id FROM shipping_companies LIMIT 1")
    company = cursor.fetchone()
    if not company:
        print("No shipping company found. Please create one.")
        return
        
    cursor.execute("SELECT id FROM shipping_methods LIMIT 1")
    method = cursor.fetchone()
    
    cursor.execute("SELECT id FROM shipping_zones LIMIT 1")
    zone = cursor.fetchone()
    
    cursor.execute("SELECT id FROM orders LIMIT 1")
    order = cursor.fetchone()
    
    order_id = order[0] if order else None
    
    now = datetime.now().isoformat(' ')
    
    shipments_to_create = [
        {"tracking": "TRK-001-PEND", "status": "pending", "name": "أحمد عبدالله"},
        {"tracking": "TRK-002-WHSE", "status": "in_warehouse", "name": "محمد خالد"},
        {"tracking": "TRK-003-OUT", "status": "out_for_delivery", "name": "فهد عبدالرحمن"},
        {"tracking": "TRK-004-DLY", "status": "delayed", "name": "سالم الدوسري"},
        {"tracking": "TRK-005-DLVD", "status": "delivered", "name": "ناصر محمد"},
        {"tracking": "TRK-006-RET", "status": "returned", "name": "ياسر القحطاني"},
    ]
    
    count = 0
    for s in shipments_to_create:
        try:
            m_id = method[0] if method else 1
            z_id = zone[0] if zone else 1
            c_id = company[0] if company else 1
            o_id = order_id if order_id else 1
            
            cursor.execute("""
                INSERT INTO shipments 
                (tracking_number, status, recipient_name, recipient_phone, recipient_address, company_id, method_id, zone_id, order_id, weight, is_cod, cod_amount, estimated_delivery_date, shipping_cost, declared_value, delivery_attempts, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (s["tracking"], s["status"], s["name"], "05" + str(random.randint(10000000, 99999999)), '{"address_line_1": "Test Address"}',
                  c_id, m_id, z_id, o_id, 1.5, 0, 0.0, now, 25.0, 100.0, 0, now, now))
            
            shipment_id = cursor.lastrowid
            
            # History
            cursor.execute("""
                INSERT INTO shipment_status_history (shipment_id, status, note, created_at, updated_by)
                VALUES (?, ?, ?, ?, ?)
            """, (shipment_id, 'pending', 'تم إنشاء الشحنة', now, o_id))
            
            if s["status"] != 'pending':
                cursor.execute("""
                    INSERT INTO shipment_status_history (shipment_id, status, note, created_at, updated_by)
                    VALUES (?, ?, ?, ?, ?)
                """, (shipment_id, s["status"], 'تم تحديث الحالة', now, o_id))
                
            count += 1
        except Exception as e:
            print(f"Error inserting {s['tracking']}: {e}")
            pass
            
    conn.commit()
    conn.close()
    
    print(f"Successfully seeded {count} mock shipments.")

if __name__ == "__main__":
    seed_shipments()
