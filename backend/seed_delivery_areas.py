"""
Seed script — delivery_areas table
Run:  venv/bin/python seed_delivery_areas.py
Idempotent: already-existing areas (by name) ko skip karega, update nahi karega.
"""
from app.database import SessionLocal
from app.models import DeliveryArea


AREAS = [
    {
        "name": "Satellite",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pincode": "380015",
        "serviceable": True,
        "delivery_charge": 40.0,
        "estimated_delivery_time": 45,
    },
    {
        "name": "Maninagar",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pincode": "380008",
        "serviceable": True,
        "delivery_charge": 30.0,
        "estimated_delivery_time": 30,
    },
    {
        "name": "Vastrapur",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pincode": "380015",
        "serviceable": True,
        "delivery_charge": 35.0,
        "estimated_delivery_time": 40,
    },
    {
        "name": "Navrangpura",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pincode": "380009",
        "serviceable": True,
        "delivery_charge": 35.0,
        "estimated_delivery_time": 40,
    },
    {
        "name": "Gota",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pincode": "382481",
        "serviceable": False,
        "delivery_charge": 50.0,
        "estimated_delivery_time": 60,
    },
]


def seed():
    db = SessionLocal()
    try:
        added = 0
        skipped = 0
        for data in AREAS:
            existing = db.query(DeliveryArea).filter(DeliveryArea.name == data["name"]).first()
            if existing:
                skipped += 1
                continue
            db.add(DeliveryArea(**data))
            added += 1
        db.commit()
        total = db.query(DeliveryArea).count()
        print(f"Added: {added}, Skipped (already exist): {skipped}")
        print(f"Total delivery_areas: {total}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
