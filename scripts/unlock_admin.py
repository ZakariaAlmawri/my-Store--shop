
import sqlite3
import sys

try:
    from passlib.context import CryptContext
except ImportError:
    print("Please run this with the virtual environment python")
    sys.exit(1)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed_password = pwd_context.hash("admin123")

c = sqlite3.connect('store_v2.db')
c.execute("UPDATE users SET password_hash=?, failed_login_attempts=0, locked_until=NULL WHERE username='admin'", (hashed_password,))
c.commit()
c.close()
print("Admin unlocked and password reset to admin123")
