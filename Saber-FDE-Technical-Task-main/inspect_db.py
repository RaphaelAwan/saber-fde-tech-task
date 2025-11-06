import sqlite3

conn = sqlite3.connect("database/client_data.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(customers);")
for row in cursor.fetchall():
    print(row)

conn.close()
