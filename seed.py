"""Seed script to populate the database with sample users and contacts."""

import random
from datetime import date, timedelta

from faker import Faker

from src.connection import Session
from src.models import Contact, User, UserRole
from src.auth.password import hash_password

fake = Faker()


def generate_birthday() -> date:
    """Generate a random birthday between 18 and 80 years ago.

    :return: Random birthday date.
    :rtype: date
    """
    today = date.today()
    years_ago = random.randint(18, 80)
    days_offset = random.randint(0, 365)
    birthday = today - timedelta(days=years_ago * 365 + days_offset)
    return birthday


def generate_upcoming_birthday() -> date:
    """Generate a birthday within the next 7 days (for testing birthday feature).

    :return: Birthday date within next 7 days.
    :rtype: date
    """
    today = date.today()
    days_ahead = random.randint(1, 7)
    upcoming_date = today + timedelta(days=days_ahead)
    # Use a random birth year
    birth_year = random.randint(1950, 2005)
    return date(birth_year, upcoming_date.month, upcoming_date.day)


def generate_phone() -> str:
    """Generate a phone number in various formats.

    :return: Random phone number.
    :rtype: str
    """
    formats = [
        lambda: fake.phone_number(),
        lambda: f"+1-{random.randint(200, 999)}-{random.randint(200, 999)}-{random.randint(1000, 9999)}",
        lambda: f"+380{random.randint(10, 99)}{random.randint(1000000, 9999999)}",
        lambda: f"({random.randint(200, 999)}) {random.randint(200, 999)}-{random.randint(1000, 9999)}",
    ]
    return random.choice(formats)()


def generate_additional_data() -> str:
    """Generate additional data like notes, company, or address.

    :return: Random additional contact data.
    :rtype: str
    """
    data_types = [
        lambda: f"Company: {fake.company()}, Position: {fake.job()}",
        lambda: f"Address: {fake.address().replace(chr(10), ', ')}",
        lambda: f"Notes: {fake.sentence(nb_words=10)}",
        lambda: f"LinkedIn: linkedin.com/in/{fake.user_name()}, GitHub: github.com/{fake.user_name()}",
        lambda: f"Preferred contact time: {random.choice(['Morning', 'Afternoon', 'Evening'])}, Timezone: {fake.timezone()}",
    ]
    return random.choice(data_types)()


def create_test_users() -> list[User]:
    """Create test users with known credentials for testing.

    :return: List of test users.
    :rtype: list[User]
    """
    test_users = [
        {
            "email": "admin@example.com",
            "password": "admin123",
            "is_verified": True,
            "role": UserRole.ADMIN,
        },
        {
            "email": "john.doe@example.com",
            "password": "password123",
            "is_verified": True,
            "role": UserRole.USER,
        },
        {
            "email": "jane.smith@example.com",
            "password": "password123",
            "is_verified": True,
            "role": UserRole.USER,
        },
        {
            "email": "test@example.com",
            "password": "testpassword",
            "is_verified": False,  # Unverified user for testing
            "role": UserRole.USER,
        },
    ]

    users = []
    for user_data in test_users:
        user = User(
            email=user_data["email"],
            hashed_password=hash_password(user_data["password"]),
            is_verified=user_data["is_verified"],
            role=user_data["role"],
        )
        users.append(user)

    return users


def create_random_users(count: int = 5) -> list[User]:
    """Create random users with generated credentials.

    :param count: Number of random users to create.
    :return: List of random users.
    :rtype: list[User]
    """
    users = []
    used_emails = set()

    for _ in range(count):
        email = fake.unique.email()
        while email in used_emails:
            email = fake.unique.email()

        user = User(
            email=email,
            hashed_password=hash_password("password123"),  # Default password for all
            is_verified=random.choice([True, True, True, False]),  # 75% verified
        )
        users.append(user)
        used_emails.add(email)

    return users


def create_contacts_for_user(user: User, count: int, include_upcoming_birthdays: bool = False) -> list[Contact]:
    """Create a list of random contacts for a specific user.

    :param user: User to create contacts for.
    :param count: Number of contacts to create.
    :param include_upcoming_birthdays: Whether to include contacts with upcoming birthdays.
    :return: List of created contacts.
    :rtype: list[Contact]
    """
    contacts = []
    used_emails = set()

    # Create some contacts with upcoming birthdays if requested
    upcoming_birthday_count = min(3, count) if include_upcoming_birthdays else 0

    for i in range(count):
        email = fake.unique.email()
        while email in used_emails:
            email = fake.unique.email()

        # First few contacts get upcoming birthdays
        if i < upcoming_birthday_count:
            birthday = generate_upcoming_birthday()
        else:
            birthday = generate_birthday()

        contact = Contact(
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            email=email,
            phone=generate_phone(),
            birthday=birthday,
            additional_data=generate_additional_data(),
            user_id=user.id,
        )
        contacts.append(contact)
        used_emails.add(email)

    return contacts


def seed_database(contacts_per_user: int = 10, create_extra_users: int = 5):
    """
    Seed the database with sample users and contacts.

    :param contacts_per_user: Number of contacts to create for each user
    :param create_extra_users: Number of random users to create (in addition to test users)
    """
    session = Session()
    try:
        # Check if database already has data
        existing_users = session.query(User).count()
        existing_contacts = session.query(Contact).count()

        if existing_users > 0 or existing_contacts > 0:
            print(f"Database already has {existing_users} users and {existing_contacts} contacts.")
            response = input("Do you want to add more data? (y/n): ")
            if response.lower() != "y":
                print("Seeding cancelled.")
                return

        # Create test users with known credentials
        print("Creating test users...")
        test_users = create_test_users()
        session.add_all(test_users)
        session.commit()
        print(f"✓ Created {len(test_users)} test users")

        # Create additional random users
        if create_extra_users > 0:
            print(f"Creating {create_extra_users} random users...")
            random_users = create_random_users(create_extra_users)
            session.add_all(random_users)
            session.commit()
            print(f"✓ Created {len(random_users)} random users")

        # Get all users
        all_users = session.query(User).all()

        # Create contacts for each user
        total_contacts_created = 0
        print(f"\nCreating {contacts_per_user} contacts for each user...")

        for idx, user in enumerate(all_users):
            # First user gets some contacts with upcoming birthdays
            include_birthdays = (idx == 0)
            contacts = create_contacts_for_user(user, contacts_per_user, include_birthdays)
            session.add_all(contacts)
            total_contacts_created += len(contacts)

        session.commit()

        # Print summary
        total_users = session.query(User).count()
        total_contacts = session.query(Contact).count()

        print(f"\n{'='*60}")
        print(f"✓ Successfully seeded database!")
        print(f"{'='*60}")
        print(f"Total users: {total_users}")
        print(f"Total contacts: {total_contacts}")
        print(f"\nTest admin user:")
        print(f"  - admin@example.com / admin123 (ADMIN)")
        print(f"\nTest users (verified):")
        print(f"  - john.doe@example.com / password123")
        print(f"  - jane.smith@example.com / password123")
        print(f"\nTest user (unverified):")
        print(f"  - test@example.com / testpassword")
        print(f"\nAll users have their own set of {contacts_per_user} contacts.")
        print(f"The first user (john.doe@example.com) has contacts with upcoming birthdays.")
        print(f"{'='*60}")

    except Exception as e:
        session.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    import sys

    # Parse command line arguments
    contacts_per_user = 10
    extra_users = 5

    if len(sys.argv) > 1:
        contacts_per_user = int(sys.argv[1])

    if len(sys.argv) > 2:
        extra_users = int(sys.argv[2])

    if contacts_per_user < 1 or contacts_per_user > 100:
        print("Error: contacts_per_user must be between 1 and 100")
        sys.exit(1)

    if extra_users < 0 or extra_users > 50:
        print("Error: extra_users must be between 0 and 50")
        sys.exit(1)

    print(f"Seeding database with:")
    print(f"  - 4 test users (1 admin + 3 regular) + {extra_users} random users")
    print(f"  - {contacts_per_user} contacts per user")
    print()

    seed_database(contacts_per_user=contacts_per_user, create_extra_users=extra_users)