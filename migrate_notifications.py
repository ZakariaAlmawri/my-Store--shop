import sqlite3

def run_migration():
    conn = sqlite3.connect('store_v2.db')
    c = conn.cursor()

    print("Creating tables...")
    c.execute('''CREATE TABLE IF NOT EXISTS logistics_notification_templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trigger_event VARCHAR(50) UNIQUE NOT NULL,
        event_label VARCHAR(100) DEFAULT '',
        sms_enabled BOOLEAN DEFAULT 0,
        sms_template TEXT,
        email_enabled BOOLEAN DEFAULT 0,
        email_subject VARCHAR(200),
        email_body TEXT,
        whatsapp_enabled BOOLEAN DEFAULT 0,
        whatsapp_template TEXT,
        push_enabled BOOLEAN DEFAULT 0,
        send_delay_minutes INTEGER DEFAULT 0,
        is_active BOOLEAN DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS logistics_notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shipment_id INTEGER REFERENCES shipments(id),
        template_id INTEGER REFERENCES logistics_notification_templates(id),
        event VARCHAR(50) NOT NULL,
        channel VARCHAR(20) NOT NULL,
        recipient VARCHAR(200) NOT NULL,
        status VARCHAR(20) DEFAULT 'sent',
        message_content TEXT,
        error_message TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    print("Seeding templates...")
    templates = [
        ('picked_up', 'تم استلامه من شركة الشحن', 1, 'عزيزي {{customer_name}}، تم استلام شحنتك رقم {{tracking_number}} من شركة {{company_name}}. يمكنك تتبع طلبك من خلال الرابط.', 1, 'تحديث شحنتك - تم الاستلام من شركة الشحن', '<p>عزيزي {{customer_name}}،</p><p>تم استلام طلبك رقم {{order_number}} من قبل شركة {{company_name}}.</p><p>رقم التتبع: {{tracking_number}}</p>'),
        ('out_for_delivery', 'خرجت الشحنة للتوصيل', 1, 'مرحباً {{customer_name}}، شحنتك رقم {{tracking_number}} خرجت للتوصيل اليوم. يرجى التواجد في العنوان المحدد.', 1, 'شحنتك في الطريق إليك!', '<p>عزيزي {{customer_name}}،</p><p>شحنتك رقم {{tracking_number}} خرجت للتوصيل. الموعد المتوقع: {{estimated_date}}</p>'),
        ('delivered', 'تم التوصيل بنجاح', 1, 'تم توصيل شحنتك رقم {{tracking_number}} بنجاح. شكراً لتسوقك معنا!', 1, 'تم توصيل طلبك بنجاح ✅', '<p>عزيزي {{customer_name}}،</p><p>نسعد بإبلاغك أن طلبك رقم {{order_number}} تم توصيله بنجاح.</p><p>شكراً لثقتك بنا!</p>'),
        ('delivery_attempt', 'محاولة توصيل فاشلة', 1, 'عزيزي {{customer_name}}، لم نتمكن من توصيل شحنتك رقم {{tracking_number}} (محاولة رقم {{delivery_attempts}}). سنحاول مجدداً.', 0, '', ''),
        ('returned', 'تم إعادة الشحنة', 1, 'تم إعادة شحنتك رقم {{tracking_number}} إلى المستودع. للمزيد من المعلومات تواصل معنا.', 1, 'تم إعادة شحنتك', '<p>عزيزي {{customer_name}}،</p><p>نأسف لإبلاغك أن شحنتك رقم {{tracking_number}} تم إعادتها. يرجى التواصل معنا.</p>'),
    ]
    for t in templates:
        try:
            c.execute('INSERT INTO logistics_notification_templates (trigger_event, event_label, sms_enabled, sms_template, email_enabled, email_subject, email_body) VALUES (?, ?, ?, ?, ?, ?, ?)', t)
        except sqlite3.IntegrityError:
            pass  # Already exists

    conn.commit()
    conn.close()
    print("Migration complete!")

if __name__ == '__main__':
    run_migration()
