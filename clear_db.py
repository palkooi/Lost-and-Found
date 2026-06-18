import sqlite3

conn = sqlite3.connect("database/database.db")
cursor = conn.cursor()

cursor.execute("DELETE FROM lost_items")
cursor.execute("DELETE FROM found_items")

conn.commit()
conn.close()

print("Database cleared successfully")