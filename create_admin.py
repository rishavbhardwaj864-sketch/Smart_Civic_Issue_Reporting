"""Secure CLI utility to create an initial Administrator account."""

import argparse
import getpass
import re
import sys

from app import create_app
from database.db import db
from database.models import User

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def prompt_admin_details() -> tuple[str, str, str]:
    """Interactively collect and validate admin account details."""
    print("\n=== Smart Civic Issue Reporting - Admin Setup ===\n")
    while True:
        name = input("Admin Full Name: ").strip()
        if len(name) >= 2:
            break
        print("Error: Name must be at least 2 characters.")

    while True:
        email = input("Admin Email Address: ").strip().lower()
        if EMAIL_REGEX.match(email):
            break
        print("Error: Please enter a valid email address.")

    while True:
        password = getpass.getpass("Admin Password (min 8 characters): ")
        if len(password) < 8:
            print("Error: Password must be at least 8 characters.")
            continue
        confirm = getpass.getpass("Confirm Password: ")
        if password != confirm:
            print("Error: Passwords do not match. Please try again.")
            continue
        break

    return name, email, password


def create_admin_account(name: str, email: str, password: str) -> int:
    """Create or promote an admin user safely inside the Flask application context."""
    email = email.strip().lower()
    if not name or len(name.strip()) < 2:
        print("Error: Name must be at least 2 characters.", file=sys.stderr)
        return 1
    if not EMAIL_REGEX.match(email):
        print("Error: Invalid email format.", file=sys.stderr)
        return 1
    if len(password) < 8:
        print("Error: Password must be at least 8 characters.", file=sys.stderr)
        return 1

    app = create_app()
    with app.app_context():
        db.create_all()
        existing = User.query.filter_by(email=email).first()
        if existing:
            if existing.role == "admin":
                print(f"An administrator account already exists for {email}.")
                return 0
            print(
                f"Error: A citizen account already exists with email {email}. "
                "Please use a dedicated administrator email address.",
                file=sys.stderr,
            )
            return 1

        admin = User(name=name.strip(), email=email, role="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        print(f"\nSuccess: Administrator account created for {admin.name} <{admin.email}>.")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create an administrator account for Smart Civic Issue Reporting."
    )
    parser.add_argument("--name", help="Administrator full name")
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument(
        "--password",
        help="Administrator password (omit to enter securely via hidden prompt)",
    )
    args = parser.parse_args()

    if args.name and args.email:
        password = args.password or getpass.getpass("Admin Password (min 8 characters): ")
        return create_admin_account(args.name, args.email, password)

    name, email, password = prompt_admin_details()
    return create_admin_account(name, email, password)


if __name__ == "__main__":
    raise SystemExit(main())
