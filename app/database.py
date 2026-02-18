"""Database layer - supports both SQLite (dev) and MySQL (production)."""
import os
import re
import sqlite3
import hashlib

DATABASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sms.db')
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db():
    if DATABASE_URL:
        import pymysql
        import pymysql.cursors
        m = re.match(r'mysql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', DATABASE_URL)
        user, password, host, port, db = m.groups()
        conn = pymysql.connect(
            host=host, port=int(port), user=user,
            password=password, database=db,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False, charset='utf8mb4'
        )
        return MySQLWrapper(conn)
    else:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn


class MySQLWrapper:
    """Wraps a PyMySQL connection to behave like SQLite for our code."""
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        sql = sql.replace('?', '%s')
        sql = sql.replace("datetime('now')", "NOW()")
        sql = sql.replace("date('now')", "CURDATE()")
        sql = sql.replace('INSERT OR REPLACE', 'REPLACE')
        sql = sql.replace('INSERT OR IGNORE', 'INSERT IGNORE')
        cursor = self._conn.cursor()
        cursor.execute(sql, params)
        return CursorWrapper(cursor)

    def executemany(self, sql, params_list):
        sql = sql.replace('?', '%s')
        sql = sql.replace("datetime('now')", "NOW()")
        sql = sql.replace('INSERT OR REPLACE', 'REPLACE')
        sql = sql.replace('INSERT OR IGNORE', 'INSERT IGNORE')
        cursor = self._conn.cursor()
        cursor.executemany(sql, params_list)
        return CursorWrapper(cursor)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class CursorWrapper:
    """Wraps a PyMySQL cursor to behave like SQLite cursor."""
    def __init__(self, cursor):
        self._cursor = cursor

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def __iter__(self):
        return iter(self._cursor.fetchall())


def init_db():
    """Create all tables if they don't exist."""
    db = get_db()

    tables = [
        """CREATE TABLE IF NOT EXISTS roles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) UNIQUE NOT NULL
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )""",

        """CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100),
            role_id INT,
            is_active TINYINT DEFAULT 1,
            last_login DATETIME,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT,
            role_id INTEGER,
            is_active INTEGER DEFAULT 1,
            last_login TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS classes (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            grade_level VARCHAR(20),
            stream VARCHAR(20),
            academic_year VARCHAR(10),
            class_teacher_id INT
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade_level TEXT,
            stream TEXT,
            academic_year TEXT,
            class_teacher_id INTEGER
        )""",

        """CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            admission_no VARCHAR(20) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            date_of_birth DATE,
            gender VARCHAR(10),
            class_id INT,
            parent_name VARCHAR(100),
            parent_phone VARCHAR(20),
            parent_email VARCHAR(100),
            address TEXT,
            admission_date DATE,
            is_active TINYINT DEFAULT 1,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admission_no TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            date_of_birth TEXT,
            gender TEXT,
            class_id INTEGER,
            parent_name TEXT,
            parent_phone TEXT,
            parent_email TEXT,
            address TEXT,
            admission_date TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS staff (
            id INT AUTO_INCREMENT PRIMARY KEY,
            staff_no VARCHAR(20) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100),
            phone VARCHAR(20),
            role VARCHAR(50),
            department VARCHAR(50),
            date_joined DATE,
            is_active TINYINT DEFAULT 1
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_no TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            role TEXT,
            department TEXT,
            date_joined TEXT,
            is_active INTEGER DEFAULT 1
        )""",

        """CREATE TABLE IF NOT EXISTS subjects (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            code VARCHAR(20) UNIQUE,
            category VARCHAR(50)
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT UNIQUE,
            category TEXT
        )""",

        """CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            class_id INT,
            date DATE NOT NULL,
            status VARCHAR(20) DEFAULT 'present',
            notes TEXT,
            recorded_by INT,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            class_id INTEGER,
            date TEXT NOT NULL,
            status TEXT DEFAULT 'present',
            notes TEXT,
            recorded_by INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS exams (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            exam_type VARCHAR(50),
            term VARCHAR(20),
            academic_year VARCHAR(10),
            start_date DATE,
            end_date DATE,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            exam_type TEXT,
            term TEXT,
            academic_year TEXT,
            start_date TEXT,
            end_date TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS exam_results (
            id INT AUTO_INCREMENT PRIMARY KEY,
            exam_id INT,
            student_id INT,
            subject_id INT,
            marks DECIMAL(5,2),
            grade VARCHAR(5),
            remarks TEXT,
            recorded_by INT,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS exam_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER,
            student_id INTEGER,
            subject_id INTEGER,
            marks REAL,
            grade TEXT,
            remarks TEXT,
            recorded_by INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS fee_structures (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            term VARCHAR(20),
            academic_year VARCHAR(10),
            class_id INT,
            description TEXT
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS fee_structures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount REAL NOT NULL,
            term TEXT,
            academic_year TEXT,
            class_id INTEGER,
            description TEXT
        )""",

        """CREATE TABLE IF NOT EXISTS fee_payments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            fee_structure_id INT,
            amount_paid DECIMAL(10,2),
            payment_date DATETIME DEFAULT NOW(),
            payment_method VARCHAR(50),
            transaction_ref VARCHAR(100),
            received_by INT,
            notes TEXT
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS fee_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            fee_structure_id INTEGER,
            amount_paid REAL,
            payment_date TEXT DEFAULT (datetime('now')),
            payment_method TEXT,
            transaction_ref TEXT,
            received_by INTEGER,
            notes TEXT
        )""",

        """CREATE TABLE IF NOT EXISTS timetable (
            id INT AUTO_INCREMENT PRIMARY KEY,
            class_id INT,
            subject_id INT,
            staff_id INT,
            day_of_week VARCHAR(20),
            start_time TIME,
            end_time TIME,
            room VARCHAR(50)
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER,
            subject_id INTEGER,
            staff_id INTEGER,
            day_of_week TEXT,
            start_time TEXT,
            end_time TEXT,
            room TEXT
        )""",

        """CREATE TABLE IF NOT EXISTS announcements (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            message TEXT NOT NULL,
            target_audience VARCHAR(50),
            created_by INT,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            target_audience TEXT,
            created_by INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS inventory (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            category VARCHAR(50),
            quantity INT DEFAULT 0,
            unit VARCHAR(20),
            unit_cost DECIMAL(10,2),
            reorder_level INT DEFAULT 5,
            location VARCHAR(100),
            last_updated DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            quantity INTEGER DEFAULT 0,
            unit TEXT,
            unit_cost REAL,
            reorder_level INTEGER DEFAULT 5,
            location TEXT,
            last_updated TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS library_books (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            author VARCHAR(100),
            isbn VARCHAR(20),
            category VARCHAR(50),
            copies_total INT DEFAULT 1,
            copies_available INT DEFAULT 1,
            added_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS library_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            isbn TEXT,
            category TEXT,
            copies_total INTEGER DEFAULT 1,
            copies_available INTEGER DEFAULT 1,
            added_at TEXT DEFAULT (datetime('now'))
        )""",

        """CREATE TABLE IF NOT EXISTS discipline (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            incident_date DATE,
            incident_type VARCHAR(50),
            description TEXT,
            action_taken TEXT,
            recorded_by INT,
            created_at DATETIME DEFAULT NOW()
        )""" if DATABASE_URL else """CREATE TABLE IF NOT EXISTS discipline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            incident_date TEXT,
            incident_type TEXT,
            description TEXT,
            action_taken TEXT,
            recorded_by INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""",
    ]

    for table_sql in tables:
        db.execute(table_sql)
    db.commit()
    db.close()


def seed_db():
    """Seed initial admin data."""
    db = get_db()

    # Insert roles
    for role in ['master_admin', 'admin', 'teacher', 'bursar', 'parent', 'librarian']:
        db.execute("INSERT OR IGNORE INTO roles (name) VALUES (?)", (role,))

    # Check if admin exists
    admin = db.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not admin:
        pwd_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        db.execute("""INSERT INTO users (username, password_hash, full_name, email, role_id)
                      VALUES (?, ?, ?, ?, ?)""",
                   ('admin', pwd_hash, 'System Administrator', 'admin@angovnable.com', 1))

    db.commit()
    db.close()