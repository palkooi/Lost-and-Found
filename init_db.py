import sqlite3

conn = sqlite3.connect("database/database.db")
cursor = conn.cursor()

# lost items
cursor.execute("""
CREATE TABLE IF NOT EXISTS lost_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    item_name TEXT,
    description TEXT,
    location TEXT,
    date TEXT,
    image_path TEXT
)
""")

# found items
cursor.execute("""
CREATE TABLE IF NOT EXISTS found_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    item_name TEXT,
    description TEXT,
    location TEXT,
    date TEXT,
    image_path TEXT
)
""")

# claims table
cursor.execute("""
CREATE TABLE IF NOT EXISTS claims(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lost_item_id INTEGER,
    found_item_id INTEGER,
    user_id INTEGER,
    similarity_score REAL,
    fraud_flag INTEGER,
    status TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS matches(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lost_item_id INTEGER,
    found_item_id INTEGER,
    text_score REAL,
    image_score REAL,
    final_score REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT,
    phone TEXT,
    role TEXT DEFAULT 'user'
)
""")

conn.commit()
conn.close()

print("Database tables created successfully")