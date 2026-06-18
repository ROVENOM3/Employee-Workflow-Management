"""
data/seed_data.py — Sample Data Generator
Generates a realistic CSV of ~100,000 employee workflow/task records using Faker.
Run: python data/seed_data.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

try:
    from faker import Faker
except ImportError:
    print("Install Faker first: pip install Faker")
    raise

fake = Faker('en_US')
random.seed(42)
Faker.seed(42)

# ── Config ─────────────────────────────────────────────────────────
OUTPUT_FILE = Path(__file__).parent / "employee_workflow_100k.csv"
NUM_EMPLOYEES = 1000
TASKS_PER_EMP_MIN = 50
TASKS_PER_EMP_MAX = 150   # ~100k total tasks

DEPARTMENTS = [
    "Engineering", "Human Resources", "Finance",
    "Marketing", "Operations", "Sales",
    "Customer Support", "Legal", "Product", "Design"
]

DESIGNATIONS = {
    "Engineering":       ["Software Engineer", "Senior Engineer", "Tech Lead", "DevOps Engineer", "QA Engineer"],
    "Human Resources":   ["HR Executive", "Recruiter", "HR Manager", "Payroll Specialist"],
    "Finance":           ["Financial Analyst", "Accountant", "CFO", "Budget Manager"],
    "Marketing":         ["Marketing Executive", "Content Writer", "SEO Specialist", "Brand Manager"],
    "Operations":        ["Operations Manager", "Business Analyst", "Process Coordinator"],
    "Sales":             ["Sales Executive", "Account Manager", "Business Dev Manager"],
    "Customer Support":  ["Support Agent", "Customer Success Manager", "Help Desk Technician"],
    "Legal":             ["Legal Counsel", "Compliance Officer", "Contract Specialist"],
    "Product":           ["Product Manager", "Product Owner", "UX Researcher"],
    "Design":            ["UI Designer", "Graphic Designer", "Design Lead"],
}

TASK_TEMPLATES = [
    "Review {obj} documentation",
    "Implement {obj} feature",
    "Fix bug in {obj} module",
    "Update {obj} configuration",
    "Test {obj} integration",
    "Deploy {obj} to staging",
    "Write report on {obj}",
    "Onboard new {obj} member",
    "Audit {obj} records",
    "Optimize {obj} performance",
    "Create {obj} presentation",
    "Schedule {obj} meeting",
    "Analyze {obj} data",
    "Research {obj} solutions",
    "Refactor {obj} codebase",
]

TASK_OBJECTS = [
    "Q4", "quarterly", "client", "server", "database",
    "API", "user", "payment", "billing", "HR",
    "marketing", "product", "engineering", "legal", "finance",
    "AWS", "Azure", "Docker", "Kubernetes", "CI/CD",
]

PRIORITIES  = ["Low", "Medium", "High"]
PRIORITY_W  = [0.25, 0.50, 0.25]

STATUSES   = ["Pending", "In Progress", "Completed", "Delayed"]
STATUS_W   = [0.20, 0.25, 0.40, 0.15]


def random_date(start_year=2022, end_year=2025):
    start = date(start_year, 1, 1)
    end   = date(end_year, 12, 31)
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def generate():
    print(f"Generating {NUM_EMPLOYEES} employees…")

    # Pre-generate employees
    employees = []
    emails_seen = set()
    for i in range(NUM_EMPLOYEES):
        dept = random.choice(DEPARTMENTS)
        desig = random.choice(DESIGNATIONS[dept])
        while True:
            email = fake.email()
            if email not in emails_seen:
                emails_seen.add(email)
                break
        employees.append({
            "emp_name":    fake.name(),
            "emp_email":   email,
            "department":  dept,
            "designation": desig,
            "joining_date": random_date(2018, 2023).strftime("%Y-%m-%d"),
            "phone":       fake.numerify("##########"),
        })

    print(f"Writing CSV to {OUTPUT_FILE}…")
    total_rows = 0

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "emp_name", "emp_email", "department", "designation",
            "joining_date", "phone",
            "task_name", "description", "priority", "status",
            "assigned_date", "deadline",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for emp in employees:
            num_tasks = random.randint(TASKS_PER_EMP_MIN, TASKS_PER_EMP_MAX)
            for _ in range(num_tasks):
                assigned = random_date(2023, 2025)
                deadline = assigned + timedelta(days=random.randint(3, 60))
                status   = random.choices(STATUSES, STATUS_W)[0]

                # Auto-mark as delayed if deadline passed and not completed
                if deadline < date.today() and status not in ("Completed",):
                    if random.random() < 0.3:
                        status = "Delayed"

                task_name = random.choice(TASK_TEMPLATES).format(
                    obj=random.choice(TASK_OBJECTS)
                ).capitalize()

                writer.writerow({
                    **emp,
                    "task_name":    task_name,
                    "description":  fake.sentence(nb_words=random.randint(6, 15)),
                    "priority":     random.choices(PRIORITIES, PRIORITY_W)[0],
                    "status":       status,
                    "assigned_date": assigned.strftime("%Y-%m-%d"),
                    "deadline":     deadline.strftime("%Y-%m-%d"),
                })
                total_rows += 1

            if (employees.index(emp) + 1) % 100 == 0:
                print(f"  {employees.index(emp) + 1}/{NUM_EMPLOYEES} employees processed…")

    print(f"\n✅ Done! {total_rows:,} task rows written to {OUTPUT_FILE}")
    print(f"   Use the Reports page in the app to import this file.")


if __name__ == "__main__":
    generate()
