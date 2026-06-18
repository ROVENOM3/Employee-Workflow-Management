"""
data/bulk_import_csv.py
=======================
Fast bulk importer for the employee_workflow_100k.csv format.

CSV Columns:
  task_id, emp_id, employee_name, department, designation,
  task_name, priority, status, assigned_date, deadline_days

Run: python data/bulk_import_csv.py
"""
import os
import sys
import csv
import time
from datetime import date, timedelta, datetime
from pathlib import Path
from dotenv import load_dotenv
import pymysql
import pymysql.cursors

load_dotenv(override=True)

# ── Config ──────────────────────────────────────────────────────────
CSV_PATH = Path(__file__).parent.parent / "employee_workflow_100k.csv"
CHUNK_SIZE = 5000  # rows per INSERT batch

DB_CFG = dict(
    host     = os.environ.get("DB_HOST", "localhost"),
    port     = int(os.environ.get("DB_PORT", 3306)),
    user     = os.environ.get("DB_USER", "root"),
    password = os.environ.get("DB_PASSWORD", ""),
    database = os.environ.get("DB_NAME", "employee_workflow_db"),
    charset  = "utf8mb4",
    autocommit = False,
)

VALID_PRIORITIES = {"Low", "Medium", "High"}
VALID_STATUSES   = {"Pending", "In Progress", "Completed", "Delayed"}

def connect():
    return pymysql.connect(**DB_CFG)


def parse_date(s):
    try:
        return datetime.strptime(s.strip(), "%Y-%m-%d").date()
    except Exception:
        return date.today()


def progress(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def bulk_insert_ignore(conn, table, columns, rows):
    """INSERT IGNORE rows in one batch."""
    if not rows:
        return 0
    placeholders = ", ".join(["%s"] * len(columns))
    col_list = ", ".join(f"`{c}`" for c in columns)
    sql = f"INSERT IGNORE INTO `{table}` ({col_list}) VALUES ({placeholders})"
    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    return cur.rowcount


def run():
    if not CSV_PATH.exists():
        print(f"ERROR: CSV not found at {CSV_PATH}")
        sys.exit(1)

    t_start = time.time()
    progress(f"Opening {CSV_PATH.name}  ({CSV_PATH.stat().st_size / 1_048_576:.1f} MB)")

    conn = connect()
    progress("MySQL connected.")

    # ── Step 1: Read CSV and collect unique data ──────────────────
    departments = {}      # name -> dept_id (filled after insert)
    employees   = {}      # emp_id -> row dict
    tasks       = []      # list of dicts

    progress("Scanning CSV…")
    dept_names  = set()
    row_count   = 0

    with open(CSV_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            dept = row["department"].strip() or "General"
            dept_names.add(dept)

            emp_id = int(row["emp_id"])
            if emp_id not in employees:
                employees[emp_id] = {
                    "emp_id":      emp_id,
                    "name":        row["employee_name"].strip(),
                    "email":       f"emp{emp_id}@company.com",
                    "department":  dept,
                    "designation": row["designation"].strip() or "Staff",
                }

            adate    = parse_date(row["assigned_date"])
            try:
                ddays = int(row["deadline_days"])
            except Exception:
                ddays = 7
            deadline = adate + timedelta(days=max(1, ddays))
            priority = row["priority"].strip().capitalize()
            if priority not in VALID_PRIORITIES:
                priority = "Medium"
            status = row["status"].strip()
            # Normalize status
            if status not in VALID_STATUSES:
                status = "Pending"

            tasks.append({
                "emp_id":        emp_id,
                "task_name":     row["task_name"].strip() or f"Task_{row_count}",
                "description":   f"{row['task_name'].strip()} assigned to {row['employee_name'].strip()}",
                "priority":      priority,
                "status":        status,
                "assigned_date": adate,
                "deadline":      deadline,
            })

            if row_count % 20000 == 0:
                progress(f"  Scanned {row_count:,} rows…")

    progress(f"CSV scan done: {row_count:,} task rows, "
             f"{len(employees):,} unique employees, {len(dept_names)} departments.")

    # ── Step 2: Insert Departments ────────────────────────────────
    progress("Inserting departments…")
    with conn.cursor() as cur:
        for name in dept_names:
            cur.execute(
                "INSERT IGNORE INTO departments (department_name) VALUES (%s)", (name,)
            )
        conn.commit()
        # Fetch dept_id map
        cur.execute("SELECT department_id, department_name FROM departments")
        for did, dname in cur.fetchall():
            departments[dname] = did
    progress(f"  {len(departments)} departments ready.")

    # ── Step 3: Insert Employees in chunks ───────────────────────
    progress(f"Inserting {len(employees):,} employees…")
    emp_rows = []
    for emp in employees.values():
        dept_id = departments.get(emp["department"])
        emp_rows.append((
            emp["emp_id"],
            emp["name"],
            emp["email"],
            dept_id,
            emp["designation"],
        ))

    inserted_emps = 0
    for i in range(0, len(emp_rows), CHUNK_SIZE):
        chunk = emp_rows[i:i + CHUNK_SIZE]
        n = bulk_insert_ignore(conn, "employees",
            ["emp_id", "name", "email", "department_id", "designation"],
            chunk)
        conn.commit()
        inserted_emps += len(chunk)
        progress(f"  Employees: {inserted_emps:,} / {len(emp_rows):,}")
    progress(f"  Employee import done.")

    # ── Step 4: Verify employee IDs exist in DB ──────────────────
    progress("Fetching valid employee IDs from DB…")
    with conn.cursor() as cur:
        cur.execute("SELECT emp_id FROM employees")
        valid_emp_ids = {r[0] for r in cur.fetchall()}
    progress(f"  {len(valid_emp_ids):,} employees confirmed in DB.")

    # ── Step 5: Insert Tasks in chunks ───────────────────────────
    progress(f"Inserting {len(tasks):,} tasks…")
    task_rows_batch = []
    inserted_tasks  = 0
    skipped_tasks   = 0

    for t in tasks:
        if t["emp_id"] not in valid_emp_ids:
            skipped_tasks += 1
            continue
        task_rows_batch.append((
            t["emp_id"],
            t["task_name"],
            t["description"],
            t["priority"],
            t["status"],
            t["assigned_date"].strftime("%Y-%m-%d"),
            t["deadline"].strftime("%Y-%m-%d"),
        ))
        if len(task_rows_batch) >= CHUNK_SIZE:
            bulk_insert_ignore(conn, "tasks",
                ["emp_id", "task_name", "description", "priority",
                 "status", "assigned_date", "deadline"],
                task_rows_batch)
            conn.commit()
            inserted_tasks += len(task_rows_batch)
            task_rows_batch = []
            progress(f"  Tasks: {inserted_tasks:,} / {len(tasks):,}")

    # Flush remainder
    if task_rows_batch:
        bulk_insert_ignore(conn, "tasks",
            ["emp_id", "task_name", "description", "priority",
             "status", "assigned_date", "deadline"],
            task_rows_batch)
        conn.commit()
        inserted_tasks += len(task_rows_batch)

    conn.close()

    elapsed = time.time() - t_start
    progress("=" * 55)
    progress(f"DONE in {elapsed:.1f}s")
    progress(f"  Departments inserted : {len(departments)}")
    progress(f"  Employees inserted   : {len(employees):,}")
    progress(f"  Tasks inserted       : {inserted_tasks:,}")
    progress(f"  Tasks skipped        : {skipped_tasks:,}")
    progress("  Refresh http://127.0.0.1:5000/dashboard to see stats!")
    progress("=" * 55)


if __name__ == "__main__":
    run()
