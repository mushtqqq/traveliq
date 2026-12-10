
from database import SessionLocal
from models import Enquiry
from datetime import datetime, timedelta, timezone

db = SessionLocal()

customers = [
    ("Aarav Sharma", "Goa", 4, 45000, "Confirmed"),
    ("Priya Verma", "Kashmir", 2, 65000, "Quoted"),
    ("Rohan Gupta", "Manali", 6, 72000, "New Lead"),
    ("Ananya Singh", "Dubai", 2, 120000, "Confirmed"),
    ("Vikram Mehta", "Kerala", 4, 58000, "Contacted"),
    ("Neha Kapoor", "Bali", 2, 95000, "Confirmed"),
    ("Aditya Joshi", "Rajasthan", 5, 55000, "New Lead"),
    ("Ishita Rao", "Thailand", 3, 85000, "Quoted"),
    ("Karan Malhotra", "Singapore", 4, 150000, "Confirmed"),
    ("Sneha Patel", "Andaman", 2, 48000, "Contacted"),
    ("Rahul Jain", "Darjeeling", 3, 35000, "New Lead"),
    ("Meera Shah", "Maldives", 2, 180000, "Confirmed"),
    ("Arjun Nair", "Sikkim", 4, 62000, "Quoted"),
    ("Riya Das", "Ladakh", 5, 78000, "Cancelled"),
    ("Kabir Sethi", "Vietnam", 2, 90000, "New Lead"),
]

now = datetime.now(timezone.utc)
added = 0

for i, customer in enumerate(customers):
    name, destination, travellers, budget, status = customer
    email = f"demo{i+1}@example.com"

    if db.query(Enquiry).filter_by(email=email).first():
        continue

    enquiry = Enquiry(
        name=name,
        email=email,
        phone=f"90000000{i:02d}",
        destination=destination,
        travellers=travellers,
        budget=budget,
        status=status,
        travel_date=(now + timedelta(days=20+i)).strftime("%Y-%m-%d"),
        created_at=now - timedelta(days=i),
        follow_up_at=now + timedelta(hours=24)
    )

    db.add(enquiry)
    added += 1

db.commit()
db.close()

print(f"Successfully added {added} demo customers!")
