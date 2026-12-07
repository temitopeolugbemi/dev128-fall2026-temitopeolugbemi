"""
DATABASE_OPERATIONS.PY - Business Logic Layer
=============================================
This file handles ALL database operations.
It knows NOTHING about the GUI - no tkinter imports!

Think of this as the "WHAT" - what data operations can we perform?
The GUI will be the "HOW" - how do we show this to the user?

Person record layout (used by every function in this file):
    (id, first_name, last_name, email, street_address, city, state,
     zipcode, job_title, notes)

Business Rule: Every field is REQUIRED except notes.
"""

import re
import sqlite3

# Database filename - stored at module level for easy access
DATABASE_NAME = 'people.db'

# Every data column in the people table (everything except the id), in the
# order used by add_person() and update_person().
PERSON_COLUMNS = (
    'first_name', 'last_name', 'email', 'street_address',
    'city', 'state', 'zipcode', 'job_title', 'notes',
)

# Simple format checks used by validate_person_data()
EMAIL_PATTERN = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
ZIPCODE_PATTERN = re.compile(r'^\d{5}(-\d{4})?$')

# Example people for testing - Theme: superheroes and their secret identities.
# Each tuple follows PERSON_COLUMNS order.
SAMPLE_PEOPLE = [
    ('Tony', 'Stark', 'tony.stark@starkindustries.com',
     '10880 Malibu Point', 'Malibu', 'CA', '90265',
     'Chief Executive Officer',
     'Iron Man. Genius, billionaire, philanthropist.'),
    ('Peter', 'Parker', 'peter.parker@dailybugle.com',
     '20 Ingram Street', 'Forest Hills', 'NY', '11375',
     'Freelance Photographer',
     'Spider-Man. Often late, always has a good excuse.'),
    ('Clark', 'Kent', 'clark.kent@dailyplanet.com',
     '344 Clinton Street, Apt 3B', 'Metropolis', 'IL', '62960',
     'Investigative Reporter',
     'Superman. Never seen in the same room as his alter ego.'),
    ('Bruce', 'Wayne', 'bruce.wayne@wayneenterprises.com',
     '1007 Mountain Drive', 'Gotham City', 'NJ', '07001',
     'Chairman of the Board',
     'Batman. Prefers night meetings.'),
    ('Diana', 'Prince', 'diana.prince@smithsonian.org',
     '1000 Jefferson Drive SW', 'Washington', 'DC', '20560',
     'Museum Curator',
     'Wonder Woman. Expert in ancient artifacts.'),
    ('Steve', 'Rogers', 'steve.rogers@avengers.org',
     '569 Leaman Place', 'Brooklyn', 'NY', '11201',
     'Team Captain',
     ''),  # No notes - shows that notes is the only optional field
]


def create_database():
    """
    Initialize the database and create the people table if it doesn't exist.

    This should be called when the application starts.
    It's safe to call multiple times.

    Table columns:
        id              - unique number assigned automatically
        first_name      - required
        last_name       - required
        email           - required
        street_address  - required
        city            - required
        state           - required
        zipcode         - required
        job_title       - required
        notes           - optional (the ONLY optional field)

    Upgrades: If an older people table is found (one created before the
    address and job title columns existed), it is rebuilt with the new schema
    and any existing rows are kept. Fields the old table did not have are
    stored as empty text until the person is edited.

    Sample data: When the table is brand new, or was just upgraded and is
    empty, the example people in SAMPLE_PEOPLE are added for testing.
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    # Look at the table as it exists right now (empty list = no table yet)
    cursor.execute('PRAGMA table_info(people)')
    existing_columns = [row[1] for row in cursor.fetchall()]

    table_is_new = not existing_columns
    table_is_outdated = (not table_is_new and
                         any(column not in existing_columns
                             for column in PERSON_COLUMNS))

    if table_is_outdated:
        # Set the old table aside so the new one can take its name
        cursor.execute('ALTER TABLE people RENAME TO people_old')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT NOT NULL,
            street_address TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            zipcode TEXT NOT NULL,
            job_title TEXT NOT NULL,
            notes TEXT
        )
    ''')

    if table_is_outdated:
        # Copy each old row across. Columns the old table had are copied
        # (blank instead of NULL); columns it lacked start as empty text.
        copy_values = ', '.join(
            f"COALESCE({column}, '')" if column in existing_columns else "''"
            for column in PERSON_COLUMNS)
        cursor.execute(f'''
            INSERT INTO people (id, {', '.join(PERSON_COLUMNS)})
            SELECT id, {copy_values} FROM people_old
        ''')
        cursor.execute('DROP TABLE people_old')

    conn.commit()

    # Only fill in the examples for a new or just-upgraded table, so people
    # the user deletes later do not come back the next time the app starts.
    cursor.execute('SELECT COUNT(*) FROM people')
    table_is_empty = cursor.fetchone()[0] == 0
    conn.close()

    if (table_is_new or table_is_outdated) and table_is_empty:
        for sample_person in SAMPLE_PEOPLE:
            add_person(*sample_person)


def add_person(first_name, last_name, email, street_address, city, state,
               zipcode, job_title, notes):
    """
    Add a new person to the database.

    Parameters:
        first_name (str): Person's first name (required)
        last_name (str): Person's last name (required)
        email (str): Person's email address (required)
        street_address (str): Street address (required)
        city (str): City (required)
        state (str): State abbreviation, e.g. 'WA' (required)
        zipcode (str): Zip code, kept as text so leading zeros survive (required)
        job_title (str): Person's job title (required)
        notes (str): Additional notes about the person (optional)

    Returns:
        int: The ID of the newly created person

    Business Rule: Every field except notes is required. The caller checks
                   this first with validate_person_data().
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO people (first_name, last_name, email, street_address,
                            city, state, zipcode, job_title, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (first_name, last_name, email, street_address,
          city, state, zipcode, job_title, notes))

    # Get the ID of the person we just created
    person_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return person_id


def get_all_people():
    """
    Retrieve all people from the database, sorted by last name then first name.

    Returns:
        list of tuples: Each tuple contains
            (id, first_name, last_name, email, job_title, city, state)
        Example: [(1, 'Tony', 'Stark', 'tony.stark@starkindustries.com',
                   'Chief Executive Officer', 'Malibu', 'CA')]

    Note: We don't return street address, zipcode, or notes here because the
          list view doesn't need them. This keeps the data transfer efficient.
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT id, first_name, last_name, email, job_title, city, state
        FROM people
        ORDER BY last_name, first_name
    ''')

    people = cursor.fetchall()
    conn.close()

    return people


def get_person_by_id(person_id):
    """
    Retrieve a single person's complete information by their ID.

    Parameters:
        person_id (int): The unique ID of the person to retrieve

    Returns:
        tuple or None: (id, first_name, last_name, email, street_address,
                        city, state, zipcode, job_title, notes) if found,
                       None if not found

    This includes ALL fields including notes, used for detailed views and editing.
    The columns are named in the query so the order of the tuple never changes.
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT id, first_name, last_name, email, street_address,
               city, state, zipcode, job_title, notes
        FROM people
        WHERE id = ?
    ''', (person_id,))
    person = cursor.fetchone()

    conn.close()

    return person


def update_person(person_id, first_name, last_name, email, street_address,
                  city, state, zipcode, job_title, notes):
    """
    Update an existing person's information.

    Parameters:
        person_id (int): The ID of the person to update
        first_name (str): New first name (required)
        last_name (str): New last name (required)
        email (str): New email address (required)
        street_address (str): New street address (required)
        city (str): New city (required)
        state (str): New state abbreviation (required)
        zipcode (str): New zip code (required)
        job_title (str): New job title (required)
        notes (str): New notes (optional)

    Returns:
        bool: True if the update was successful, False if person not found

    Business Rule: All fields are updated - this is a complete replacement,
                   not a partial update. The caller checks the values first
                   with validate_person_data().
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        UPDATE people
        SET first_name=?, last_name=?, email=?, street_address=?,
            city=?, state=?, zipcode=?, job_title=?, notes=?
        WHERE id=?
    ''', (first_name, last_name, email, street_address,
          city, state, zipcode, job_title, notes, person_id))

    # Check if any row was actually updated
    rows_affected = cursor.rowcount

    conn.commit()
    conn.close()

    return rows_affected > 0


def delete_person(person_id):
    """
    Delete a person from the database.

    Parameters:
        person_id (int): The ID of the person to delete

    Returns:
        bool: True if the person was deleted, False if person not found

    Warning: This is permanent! The GUI should confirm before calling this.
    """
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('DELETE FROM people WHERE id = ?', (person_id,))

    # Check if any row was actually deleted
    rows_affected = cursor.rowcount

    conn.commit()
    conn.close()

    return rows_affected > 0


def validate_person_data(first_name, last_name, email, street_address, city,
                         state, zipcode, job_title):
    """
    Validate that every required field is present and well formed.

    Parameters:
        first_name (str): First name to validate
        last_name (str): Last name to validate
        email (str): Email address to validate
        street_address (str): Street address to validate
        city (str): City to validate
        state (str): State to validate
        zipcode (str): Zip code to validate
        job_title (str): Job title to validate

    Returns:
        tuple: (is_valid, error_message)
               is_valid is True if data is valid, False otherwise
               error_message is empty string if valid, error description if invalid

    Business Rules:
        - First name, last name, email, street address, city, state, zipcode,
          and job title are all required and cannot be empty/whitespace
        - Email must look like an email address (name@example.com)
        - Zipcode must be 5 digits, or ZIP+4 (12345 or 12345-6789)
        - Notes is the only optional field, so it is not passed in here

    Fields are checked in the order they appear on the form, and the first
    problem found is the one reported.
    """
    required_fields = [
        ('First name', first_name),
        ('Last name', last_name),
        ('Email', email),
        ('Street address', street_address),
        ('City', city),
        ('State', state),
        ('Zipcode', zipcode),
        ('Job title', job_title),
    ]

    # Strip whitespace and check if empty
    for field_label, value in required_fields:
        if not value or not value.strip():
            return False, f"{field_label} is required"

    if not EMAIL_PATTERN.match(email.strip()):
        return False, "Email must be a valid address, like name@example.com"

    if not ZIPCODE_PATTERN.match(zipcode.strip()):
        return False, "Zipcode must be 5 digits (12345) or ZIP+4 (12345-6789)"

    # All validation passed
    return True, ""
