-- ============================================================
-- Employee Workflow & Productivity Intelligence System
-- Database Schema — MySQL 8.0+
-- ============================================================

CREATE DATABASE IF NOT EXISTS employee_workflow_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE employee_workflow_db;

-- ------------------------------------------------------------
-- 1. Departments
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    department_id   INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------
-- 2. Users (Authentication)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(80)  NOT NULL UNIQUE,
    email         VARCHAR(200) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role          ENUM('admin','manager','employee') NOT NULL DEFAULT 'employee',
    full_name     VARCHAR(150),
    is_active     TINYINT(1) NOT NULL DEFAULT 1,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------
-- 3. Employees
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS employees (
    emp_id        INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(150) NOT NULL,
    email         VARCHAR(200) NOT NULL UNIQUE,
    department_id INT,
    designation   VARCHAR(150),
    joining_date  DATE,
    phone         VARCHAR(20),
    user_id       INT,

    CONSTRAINT fk_emp_dept
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON DELETE SET NULL ON UPDATE CASCADE,

    CONSTRAINT fk_emp_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE SET NULL ON UPDATE CASCADE,

    INDEX ix_emp_department (department_id),
    INDEX ix_emp_email      (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------
-- 4. Tasks
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tasks (
    task_id       INT AUTO_INCREMENT PRIMARY KEY,
    emp_id        INT,
    task_name     VARCHAR(200) NOT NULL,
    description   TEXT,
    priority      ENUM('Low','Medium','High') NOT NULL DEFAULT 'Medium',
    status        ENUM('Pending','In Progress','Completed','Delayed') NOT NULL DEFAULT 'Pending',
    assigned_date DATE,
    deadline      DATE,
    created_by    INT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_task_emp
        FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        ON DELETE SET NULL ON UPDATE CASCADE,

    CONSTRAINT fk_task_creator
        FOREIGN KEY (created_by) REFERENCES users(user_id)
        ON DELETE SET NULL ON UPDATE CASCADE,

    INDEX ix_task_emp_id   (emp_id),
    INDEX ix_task_status   (status),
    INDEX ix_task_deadline (deadline),
    INDEX ix_task_priority (priority)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------
-- 5. Task History (Audit Trail)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS task_history (
    history_id  INT AUTO_INCREMENT PRIMARY KEY,
    task_id     INT NOT NULL,
    old_status  VARCHAR(50),
    new_status  VARCHAR(50) NOT NULL,
    changed_by  VARCHAR(100),
    note        VARCHAR(500),
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_history_task
        FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        ON DELETE CASCADE ON UPDATE CASCADE,

    INDEX ix_history_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- Sample seed data for quick testing
-- ============================================================

-- Default departments
INSERT IGNORE INTO departments (department_name) VALUES
    ('Engineering'), ('Human Resources'), ('Finance'),
    ('Marketing'), ('Operations'), ('Sales'),
    ('Customer Support'), ('Legal'), ('Product'), ('Design');

-- Default admin user (password: Admin@123)
INSERT IGNORE INTO users (username, email, password_hash, role, full_name) VALUES
(
    'admin',
    'admin@company.com',
    'scrypt:32768:8:1$placeholder$hash',  -- Will be set by Flask on first run
    'admin',
    'System Administrator'
);
