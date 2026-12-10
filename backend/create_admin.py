
from getpass import getpass

from database import SessionLocal
from models import User
from auth import hash_password


db = SessionLocal()

try:
    print("\n=== TravelIQ Admin Setup ===\n")

    name = input("Full name: ").strip()
    email = input("Email: ").strip().lower()

    if not name or "@" not in email:
        print("Enter a valid name and email.")
        raise SystemExit(1)

    existing = db.query(User).filter(
        User.email == email
    ).first()

    if existing:
        print("This email is already registered.")
        raise SystemExit(1)

    password = getpass("Password: ")
    confirm = getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match.")
        raise SystemExit(1)

    if len(password) < 12:
        print("Use at least 12 characters.")
        raise SystemExit(1)

    admin = User(
        full_name=name,
        email=email,
        hashed_password=hash_password(password),
        role="admin",
        is_active=True
    )

    db.add(admin)
    db.commit()

    print("\nAdmin account created successfully!")
    print("Email:", email)
    print("Role: Administrator")

finally:
    db.close()
