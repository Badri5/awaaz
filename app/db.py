"""SQLite storage and demo data for Awaaz."""
import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager

from .locations import CITY_TO_STATE

DB_PATH = os.environ.get("AWAAZ_DB", os.path.join(os.path.dirname(__file__), "..", "data", "awaaz.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS centres (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,              -- old_age_home | disability_care | childrens_home
    city TEXT NOT NULL,
    address TEXT NOT NULL,
    manager TEXT NOT NULL,
    phone TEXT NOT NULL,
    registration_no TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS residents (
    id INTEGER PRIMARY KEY,
    centre_id INTEGER NOT NULL REFERENCES centres(id),
    name TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'te'
);
CREATE TABLE IF NOT EXISTS volunteers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    college TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY,
    centre_id INTEGER NOT NULL REFERENCES centres(id),
    resident_id INTEGER REFERENCES residents(id),
    suggested_by INTEGER REFERENCES volunteers(id),
    kind TEXT NOT NULL,              -- event | need
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    day TEXT,
    time TEXT,
    people INTEGER,
    urgency TEXT NOT NULL DEFAULT 'low',
    language TEXT NOT NULL DEFAULT 'en',
    original_text TEXT NOT NULL,
    volunteer_limit INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',   -- pending | approved | rejected | completed
    feedback TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS participations (
    id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES requests(id),
    volunteer_id INTEGER NOT NULL REFERENCES volunteers(id),
    status TEXT NOT NULL,            -- confirmed | waitlist | checked_in
    hours REAL NOT NULL DEFAULT 0,
    UNIQUE(request_id, volunteer_id)
);
CREATE TABLE IF NOT EXISTS points (
    id INTEGER PRIMARY KEY,
    volunteer_id INTEGER NOT NULL REFERENCES volunteers(id),
    amount INTEGER NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY,
    resident_id INTEGER NOT NULL REFERENCES residents(id),
    message TEXT NOT NULL,
    seen INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS inbox (
    id INTEGER PRIMARY KEY,
    centre_id INTEGER REFERENCES centres(id),        -- for a care centre's staff
    volunteer_id INTEGER REFERENCES volunteers(id),  -- or for one volunteer
    kind TEXT NOT NULL,                              -- new_request, emergency, joined, checked_in, rated, ...
    params TEXT NOT NULL DEFAULT '{}',               -- JSON; the page words it in the reader's language
    read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TRIGGER IF NOT EXISTS notification_time AFTER INSERT ON notifications WHEN NEW.created_at IS NULL
BEGIN UPDATE notifications SET created_at = datetime('now') WHERE id = NEW.id; END;
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY,
    role TEXT NOT NULL,              -- centre | volunteer
    phone TEXT NOT NULL UNIQUE,      -- digits only
    pin_hash TEXT NOT NULL,
    centre_id INTEGER REFERENCES centres(id),
    volunteer_id INTEGER REFERENCES volunteers(id)
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    role TEXT NOT NULL,              -- centre | volunteer | resident (a phone set up by centre staff)
    resident_id INTEGER REFERENCES residents(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

# Columns added after the first release; added to existing databases on start.
MIGRATIONS = {"requests": [("rating", "INTEGER")],  # 3 = good, 2 = okay, 1 = not good
              "notifications": [("created_at", "TEXT"), ("read", "INTEGER NOT NULL DEFAULT 0")],
              "centres": [("state", "TEXT"), ("city_id", "TEXT")],
              "volunteers": [("phone", "TEXT"), ("city_id", "TEXT"), ("ngo", "TEXT")]}
DEMO_PIN = "1234"

CENTRES = [
    # name, kind, city, city_id, address, manager, phone, registration no., verified
    ("Sneha Old Age Home (demo)", "old_age_home", "Vijayawada", "vijayawada", "Patamata, Vijayawada", "K. Saraswathi", "+91 90000 00001", "AP-SW-OAH-0142", 1),
    ("Asha Disability Care Centre (demo)", "disability_care", "Vijayawada", "vijayawada", "Benz Circle, Vijayawada", "M. Prakash", "+91 90000 00002", "AP-DW-DCC-0087", 1),
    ("Chiguru Children's Home (demo)", "childrens_home", "Vijayawada", "vijayawada", "Gunadala, Vijayawada", "R. Mary", "+91 90000 00003", "AP-JJ-CCI-0311", 1),
    ("Annapurna Elders' Home (demo)", "old_age_home", "Guntur", "guntur", "Brodipet, Guntur", "P. Kamala", "+91 90000 00004", "AP-SW-OAH-0219", 1),
    ("Sagar Seniors Home (demo)", "old_age_home", "Visakhapatnam", "visakhapatnam", "MVP Colony, Visakhapatnam", "S. Ramana", "+91 90000 00005", "AP-SW-OAH-0377", 1),
    ("Navjeevan Care Home (demo)", "disability_care", "Hyderabad", "hyderabad", "Ameerpet, Hyderabad", "A. Farooq", "+91 90000 00006", "TS-DW-DCC-0154", 1),
]
RESIDENTS = [(1, "Lakshmamma", "te"), (1, "Venkata Rao", "te"), (1, "Sharada", "hi"),
             (2, "Suresh", "te"), (2, "Anitha", "en"), (3, "Centre staff (for children)", "te"),
             (4, "Subbamma", "te"), (5, "Appa Rao", "te"), (6, "Rehana", "hi"),
             # added later; older databases get them on the next start
             (2, "Ramesh", "te"), (4, "Nageswara Rao", "te"), (4, "Kamala", "te"), (5, "Satyavathi", "te"),
             (5, "Joseph", "en"), (6, "Mohammed Ali", "hi"), (6, "Lalitha", "te")]
VOLUNTEERS = [  # name, college, verified, phone, city_id
    ("Ravi", "Demo Engineering College", 1, "9100000001", "vijayawada"),
    ("Priya", "Demo Degree College", 1, "9100000002", "vijayawada"),
    ("Imran", "Demo Engineering College", 1, "9100000003", "vijayawada"),
    ("Keerthi", "Demo Arts College", 1, "9100000004", "guntur"),
    ("Arjun", "Demo Polytechnic", 0, "9100000005", "hyderabad"),
    ("Karthik", "KL University", 1, "9100000006", "vijayawada"),
    ("Divya", "Acharya Nagarjuna University", 1, "9100000007", "guntur"),
    ("Sravani", "Andhra University", 1, "9100000008", "visakhapatnam"),
    ("Harsha", "Osmania University", 1, "9100000009", "hyderabad")]
DEMO_NGOS = {"Ravi": "NSS (National Service Scheme)", "Priya": "Not applicable", "Imran": "Rotaract",
             "Keerthi": "NSS (National Service Scheme)", "Arjun": "Not applicable", "Karthik": "Youth for Seva",
             "Divya": "NCC", "Sravani": "HelpAge India", "Harsha": "Not applicable"}
REQUESTS = [
    # centre, resident, kind, category, title, day, time, people, urgency, lang, text, limit, status
    (1, 2, "event", "games", "Play carrom", "Sunday", "5 pm", 2, "low", "te",
     "Sunday evening carrom aadadaniki evaraina vastara?", 3, "approved"),
    (1, 1, "event", "music", "Sing old Telugu songs together", "Saturday", "4 pm", 4, "low", "te",
     "Saturday paatalu paadukundaam, evaraina randi", 5, "approved"),
    (1, None, "need", "clothing", "Winter blankets for ten residents", None, None, 10, "medium", "en",
     "We need winter blankets for ten residents", 2, "approved"),
    (2, 5, "event", "reading", "Read the newspaper aloud", "Daily", "10 am", 1, "low", "en",
     "Can someone read the newspaper to me in the mornings?", 1, "pending"),
    (3, 6, "event", "workshop", "Drawing workshop for children", "Sunday", "11 am", 4, "low", "en",
     "Drawing class for the kids on Sunday morning", 4, "pending"),
    (4, 7, "event", "storytelling", "Tell Ramayana stories", "Saturday", "6 pm", 3, "low", "te",
     "Saturday saayantram Ramayanam kathalu cheppukundaam", 4, "approved"),
    (5, 8, "event", "conversation", "Evening walk and a chat", "Daily", "5 pm", 1, "low", "te",
     "Saayantram evaraina naatho nadavadaniki vastara?", 2, "approved"),
    (6, 9, "need", "books", "Large-print Hindi books", None, None, None, "low", "hi",
     "मुझे बड़े अक्षरों वाली हिंदी किताबें चाहिए", 2, "approved"),
]


@contextmanager
def connect():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def digits(phone):
    """Phone numbers are compared by their last ten digits, so "+91 90000 00001" and "9000000001" match."""
    return "".join(ch for ch in str(phone or "") if ch.isdigit())[-10:]


def hash_pin(pin, salt=None):
    salt = salt or secrets.token_hex(8)
    return f"{salt}${hashlib.pbkdf2_hmac('sha256', str(pin).encode(), salt.encode(), 100_000).hex()}"


def check_pin(pin, stored):
    salt = stored.split("$", 1)[0]
    return secrets.compare_digest(hash_pin(pin, salt), stored)


def _migrate(conn):
    for table, cols in MIGRATIONS.items():
        have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, kind in cols:
            if name not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
    for c in conn.execute("SELECT id, city FROM centres WHERE city_id IS NULL").fetchall():
        conn.execute("UPDATE centres SET city_id = ? WHERE id = ?", (c["city"].strip().lower(), c["id"]))
    conn.execute("UPDATE volunteers SET city_id = 'vijayawada' WHERE city_id IS NULL")
    for city, state in CITY_TO_STATE.items():
        conn.execute("UPDATE centres SET state = ? WHERE city_id = ? AND state IS NULL", (state, city))


def _seed(conn):
    """Load demo data. Safe to run on an older database: only adds what is missing."""
    for c in CENTRES:
        if not conn.execute("SELECT 1 FROM centres WHERE name = ?", (c[0],)).fetchone():
            conn.execute("INSERT INTO centres (name, kind, city, city_id, address, manager, phone, registration_no,"
                         " verified) VALUES (?,?,?,?,?,?,?,?,?)", c)
    first_start = not conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0]
    for centre_id, name, lang in RESIDENTS:  # residents by name, so newer demo residents reach older databases too
        if not conn.execute("SELECT 1 FROM residents WHERE centre_id = ? AND name = ?", (centre_id, name)).fetchone():
            conn.execute("INSERT INTO residents (centre_id, name, language) VALUES (?,?,?)", (centre_id, name, lang))
    for v in VOLUNTEERS:
        if not conn.execute("SELECT 1 FROM volunteers WHERE name = ?", (v[0],)).fetchone():
            conn.execute("INSERT INTO volunteers (name, college, verified, phone, city_id) VALUES (?,?,?,?,?)", v)
    if first_start:
        conn.executemany("INSERT INTO requests (centre_id, resident_id, kind, category, title, day, time, people,"
                         " urgency, language, original_text, volunteer_limit, status)"
                         " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", REQUESTS)
        # One volunteer already joined the carrom evening, so the feed shows spots filling up.
        conn.execute("INSERT INTO participations (request_id, volunteer_id, status) VALUES (1, 2, 'confirmed')")
    for name, ngo in DEMO_NGOS.items():  # which organisation each demo volunteer comes through
        conn.execute("UPDATE volunteers SET ngo = ? WHERE name = ? AND ngo IS NULL", (ngo, name))
    for name, *_rest, phone, city in VOLUNTEERS:  # older databases: give demo volunteers their phone
        conn.execute("UPDATE volunteers SET phone = ?, city_id = ? WHERE name = ? AND phone IS NULL", (phone, city, name))
    for c in conn.execute("SELECT id, phone FROM centres").fetchall():
        conn.execute("INSERT OR IGNORE INTO accounts (role, phone, pin_hash, centre_id) VALUES ('centre',?,?,?)",
                     (digits(c["phone"]), hash_pin(DEMO_PIN), c["id"]))
    for v in conn.execute("SELECT id, phone FROM volunteers WHERE phone IS NOT NULL").fetchall():
        conn.execute("INSERT OR IGNORE INTO accounts (role, phone, pin_hash, volunteer_id) VALUES ('volunteer',?,?,?)",
                     (digits(v["phone"]), hash_pin(DEMO_PIN), v["id"]))


def init_db():
    """Create tables, upgrade older databases, and load demo data."""
    with connect() as conn:
        # Older databases: add new columns before the schema's trigger refers to them.
        conn.executescript(SCHEMA.split("CREATE TRIGGER")[0])
        _migrate(conn)
        conn.executescript(SCHEMA)
        _seed(conn)
        _migrate(conn)  # fill state for newly added centres


def rows(cursor):
    return [dict(r) for r in cursor.fetchall()]
