# Employee Workflow & Productivity Intelligence System

A full-stack, production-grade web application built with **Python Flask** + **MySQL** for managing employee workflows, task assignments, and productivity analytics.

---

## 🚀 Features

| Feature | Details |
|---|---|
| **Role-Based Auth** | Admin, Manager, Employee with separate permissions |
| **Dashboard** | KPI cards, 3 interactive Chart.js charts with live counters |
| **Employee Management** | Add, Edit, Delete, Search, Profile View |
| **Task Management** | CRUD, Priority/Status filtering, progress bars |
| **Workflow Tracking** | Full audit trail timeline for every task |
| **Analytics** | Top performers, dept performance, delayed task monitoring |
| **Workload Balancer** | Suggests least-loaded employee for new tasks |
| **CSV Import** | Bulk import 100k+ rows from CSV |
| **CSV Export** | Employee, Task, Department, Delayed Task reports |
| **Dark/Light Mode** | localStorage-persisted theme toggle |

---

## 🛠 Tech Stack

- **Backend**: Python 3.10+ · Flask 3 · Flask-SQLAlchemy · Flask-Login
- **Database**: MySQL 8.0+ via PyMySQL driver
- **Frontend**: Bootstrap 5.3 · Chart.js 4 · Bootstrap Icons
- **Fonts**: Google Fonts — Inter
- **Auth**: Werkzeug password hashing (scrypt)

---

## ⚙️ Setup Instructions

### Prerequisites
- Python 3.10+
- MySQL 8.0+
- Git

---

### Step 1 — Clone & Enter Project

```bash
git clone https://github.com/YOUR_USERNAME/employee-workflow-system.git
cd employee-workflow-system
```

---

### Step 2 — Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 — Configure Environment

```bash
# Copy template
copy .env.example .env       # Windows
cp .env.example .env         # Linux/macOS

# Edit .env and fill in your MySQL credentials:
# DB_PASSWORD=your_mysql_password
# SECRET_KEY=some_long_random_string
```

---

### Step 5 — Create MySQL Database

```sql
-- In MySQL CLI or Workbench:
CREATE DATABASE employee_workflow_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Or run the full schema:

```bash
mysql -u root -p employee_workflow_db < database/schema.sql
```

---

### Step 6 — Run the Application

```bash
python app.py
```

Flask will auto-create all tables and seed default users on first run.

Open your browser: **http://localhost:5000**

---

## 🔐 Default Credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123` |
| Manager | `manager1` | `Manager@123` |
| Employee | `employee1` | `Employee@123` |

> You can also click the quick-fill buttons on the login page.

---

## 📊 Generate Sample Data (100k rows)

```bash
# Generate the CSV file (~100,000 task records)
python data/seed_data.py

# Then import via the app:
# Reports → Import CSV → Select employee_workflow_100k.csv
```

---

## 📁 Project Structure

```
employee-workflow-system/
│
├── app.py                    # Flask app factory + entry point
├── config.py                 # Environment-based config
├── requirements.txt
├── .env.example
│
├── models/
│   ├── __init__.py           # SQLAlchemy instance
│   ├── department.py
│   ├── employee.py
│   ├── user.py               # Auth model (roles: admin/manager/employee)
│   ├── task.py
│   └── task_history.py       # Audit trail
│
├── routes/
│   ├── auth.py               # Login / Logout
│   ├── dashboard_routes.py   # KPI + chart API endpoints
│   ├── employee_routes.py    # Employee CRUD
│   ├── task_routes.py        # Task CRUD + workflow update
│   └── analytics_routes.py   # Reports + CSV export/import
│
├── services/
│   ├── analytics.py          # Productivity queries
│   ├── workload.py           # Workload balancer
│   ├── csv_import.py         # Chunked CSV bulk insert
│   └── reports.py            # CSV export generators
│
├── templates/
│   ├── base.html             # Sidebar layout, theme toggle
│   ├── login.html            # Glassmorphism login page
│   ├── dashboard.html        # KPI + charts
│   ├── employees.html        # Employee table + modals
│   ├── employee_detail.html  # Employee profile page
│   ├── tasks.html            # Task table + filters
│   ├── workflow.html         # Task lifecycle timeline
│   ├── analytics.html        # Productivity reports
│   └── reports.html          # CSV import/export
│
├── static/
│   ├── css/style.css         # Custom CSS (dark mode, glassmorphism)
│   ├── js/main.js            # Theme, sidebar, toast notifications
│   └── js/charts.js          # Chart.js loaders
│
├── database/
│   └── schema.sql            # MySQL DDL with indexes + FKs
│
└── data/
    ├── seed_data.py          # Generates 100k row CSV (uses Faker)
    └── employee_workflow_100k.csv   # (generated)
```

---

## 🗄️ Database Schema

```
departments    (department_id PK, department_name)
users          (user_id PK, username, email, password_hash, role, full_name, is_active)
employees      (emp_id PK, name, email, department_id FK, designation, joining_date, phone, user_id FK)
tasks          (task_id PK, emp_id FK, task_name, description, priority, status, assigned_date, deadline, created_by FK)
task_history   (history_id PK, task_id FK, old_status, new_status, changed_by, note, updated_at)
```

---

## 📤 CSV Export Endpoints

| Report | Endpoint |
|---|---|
| Employee Report | `/analytics/export/employees` |
| Task Report | `/analytics/export/tasks` |
| Department Productivity | `/analytics/export/departments` |
| Delayed Tasks | `/analytics/export/delayed` |

---

## 🧩 Role Access Matrix

| Feature | Admin | Manager | Employee |
|---|---|---|---|
| Dashboard | ✅ | ✅ | ✅ |
| Manage Employees | ✅ | ✅ | ❌ |
| Create/Edit Tasks | ✅ | ✅ | ❌ |
| Update Own Task Status | ✅ | ✅ | ✅ |
| View Analytics | ✅ | ✅ | ❌ |
| Export Reports | ✅ | ✅ | ❌ |
| Import CSV | ✅ | ✅ | ❌ |

---

## 📸 Screenshots

> Run the app and log in to see the live dashboard, charts, and all features.

---

## 🤝 Contribution

This project is submitted as a professional internship deliverable. For questions or improvements, open a pull request.

---

*Built with ❤️ using Flask, SQLAlchemy, Bootstrap 5, and Chart.js*
