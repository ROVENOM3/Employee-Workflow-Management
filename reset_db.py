"""
Utility script to drop all existing tables and recreate fresh schema.
Run: python reset_db.py
"""
from dotenv import load_dotenv
import os
import pymysql

load_dotenv(override=True)

conn = pymysql.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT", 3306)),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "employee_workflow_db"),
    charset="utf8mb4"
)
cur = conn.cursor()

# Disable FK checks
cur.execute("SET FOREIGN_KEY_CHECKS = 0")

# Drop views
cur.execute("SHOW FULL TABLES WHERE Table_type = 'VIEW'")
views = [r[0] for r in cur.fetchall()]
for v in views:
    cur.execute(f"DROP VIEW IF EXISTS `{v}`")
    print(f"Dropped view: {v}")

# Drop tables
cur.execute("SHOW TABLES")
tables = [r[0] for r in cur.fetchall()]
for t in tables:
    cur.execute(f"DROP TABLE IF EXISTS `{t}`")
    print(f"Dropped table: {t}")

cur.execute("SET FOREIGN_KEY_CHECKS = 1")
conn.commit()
conn.close()
print("\nAll old tables dropped. Now run: python app.py")
