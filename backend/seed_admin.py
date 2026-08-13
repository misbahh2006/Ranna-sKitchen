"""
Seed the three Members or admin accounts: Hani Zeel Misbah
Run this Once
"""

from app.database import SessionLocal
from app.models import User, UserRole
from app.utils import hash_password

admins = [
    {"username": "hani", "name": "Hani", "email": "hani@123.app", "password": "Hani@2005"},
    {"username": "zeel", "name": "Zeel", "email": "zeel@123.app", "password": "Zeel@2006"},
    {"username": "misbah", "name": "Misbah", "email": "misbah@123.app", "password": "Misbah@2006"},
]

db = SessionLocal()

for a in admins:
    exists = db.query(User).filter(User.name == a["username"]).first()
    if exists:
        print(f"  ⏭️  {a['name']} ({a['username']}) already exists, skipping")
        continue

    user = User(
        name=a["username"],
        email=a["email"],
        role=UserRole.ADMIN,
        password_hash=hash_password(a["password"]),
    )
    db.add(user)
    db.commit()
    print(f"  ✅ {a['name']:7s} | username: {a['username']:10s}")

db.close()
print("Done.")
