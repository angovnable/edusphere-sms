import sqlite3
import os
import re

DATABASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sms.db')
DATABASE_URL = os.environ.get('DATABASE_URL')
USING_MYSQL = DATABASE_URL is not None

def get_db():
    if not USING_MYSQL:
        # Local development — use SQLite
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    # Production — use MySQL
    import pymysql
    import pymysql.cursors
    m = re.match(r'mysql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', DATABASE_URL)
    user, password, host, port, db = m.groups()
    conn = pymysql.connect(
        host=host,
        port=int(port),
        user=user,
        password=password,
        database=db,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        charset='utf8mb4'
    )
    return conn
def init_db():
    conn = get_db()
    c = conn.cursor()

    # ── ROLES & USERS ────────────────────────────────────────────────
    c.executescript("""
    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role_id INTEGER NOT NULL,
        is_active INTEGER DEFAULT 1,
        last_login TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(role_id) REFERENCES roles(id)
    );

    -- ── ACADEMIC STRUCTURE ──────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS academic_years (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year TEXT UNIQUE NOT NULL,
        is_current INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS terms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        year_id INTEGER NOT NULL,
        start_date TEXT,
        end_date TEXT,
        is_current INTEGER DEFAULT 0,
        FOREIGN KEY(year_id) REFERENCES academic_years(id)
    );

    CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        level INTEGER NOT NULL,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS streams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        class_id INTEGER NOT NULL,
        capacity INTEGER DEFAULT 45,
        FOREIGN KEY(class_id) REFERENCES classes(id)
    );

    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        head_id INTEGER
    );

    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        department_id INTEGER,
        FOREIGN KEY(department_id) REFERENCES departments(id)
    );

    -- ── STAFF ───────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS staff (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        staff_no TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        department_id INTEGER,
        role TEXT DEFAULT 'Teacher',
        gender TEXT,
        dob TEXT,
        hire_date TEXT,
        national_id TEXT,
        qualification TEXT,
        photo TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(department_id) REFERENCES departments(id)
    );

    -- ── STUDENTS ────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admission_no TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        gender TEXT NOT NULL,
        dob TEXT,
        class_id INTEGER,
        stream_id INTEGER,
        nemis_no TEXT,
        photo TEXT,
        medical_notes TEXT,
        address TEXT,
        is_active INTEGER DEFAULT 1,
        admission_date TEXT DEFAULT (date('now')),
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(stream_id) REFERENCES streams(id)
    );

    CREATE TABLE IF NOT EXISTS parents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        full_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT,
        national_id TEXT,
        occupation TEXT,
        relationship TEXT DEFAULT 'Parent',
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS student_parents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        parent_id INTEGER NOT NULL,
        is_primary INTEGER DEFAULT 0,
        UNIQUE(student_id, parent_id),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(parent_id) REFERENCES parents(id)
    );

    -- ── ATTENDANCE ─────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        class_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'P',  -- P/A/L
        remarks TEXT,
        recorded_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        UNIQUE(student_id, date),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(recorded_by) REFERENCES users(id)
    );

    -- ── EXAMS ──────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL,
        class_id INTEGER,
        term_id INTEGER,
        date TEXT,
        max_marks INTEGER DEFAULT 100,
        created_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(term_id) REFERENCES terms(id),
        FOREIGN KEY(created_by) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS exam_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        marks REAL,
        grade TEXT,
        remarks TEXT,
        entered_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        UNIQUE(exam_id, student_id, subject_id),
        FOREIGN KEY(exam_id) REFERENCES exams(id),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id),
        FOREIGN KEY(entered_by) REFERENCES users(id)
    );

    -- ── CBC ────────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS cbc_learning_areas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT,
        class_id INTEGER,
        FOREIGN KEY(class_id) REFERENCES classes(id)
    );

    CREATE TABLE IF NOT EXISTS cbc_strands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        la_id INTEGER NOT NULL,
        FOREIGN KEY(la_id) REFERENCES cbc_learning_areas(id)
    );

    CREATE TABLE IF NOT EXISTS cbc_assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        strand_id INTEGER NOT NULL,
        term_id INTEGER NOT NULL,
        level TEXT NOT NULL,  -- EE/ME/AE/BE
        remarks TEXT,
        entered_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        UNIQUE(student_id, strand_id, term_id),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(strand_id) REFERENCES cbc_strands(id),
        FOREIGN KEY(term_id) REFERENCES terms(id)
    );

    -- ── TIMETABLE ─────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER NOT NULL,
        stream_id INTEGER,
        subject_id INTEGER NOT NULL,
        staff_id INTEGER NOT NULL,
        day TEXT NOT NULL,
        period INTEGER NOT NULL,
        room TEXT,
        term_id INTEGER,
        UNIQUE(class_id, day, period, term_id),
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id),
        FOREIGN KEY(staff_id) REFERENCES staff(id),
        FOREIGN KEY(term_id) REFERENCES terms(id)
    );

    -- ── FEES ───────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS fee_structures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        class_id INTEGER,
        term_id INTEGER,
        academic_year_id INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(term_id) REFERENCES terms(id)
    );

    CREATE TABLE IF NOT EXISTS fee_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        structure_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        amount REAL NOT NULL,
        FOREIGN KEY(structure_id) REFERENCES fee_structures(id)
    );

    CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        term_id INTEGER,
        total_amount REAL NOT NULL,
        paid_amount REAL DEFAULT 0,
        status TEXT DEFAULT 'unpaid',  -- unpaid/partial/paid
        due_date TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(term_id) REFERENCES terms(id)
    );

    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        method TEXT NOT NULL,  -- cash/mpesa/bank
        reference TEXT,
        mpesa_code TEXT,
        received_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(invoice_id) REFERENCES invoices(id),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(received_by) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT,
        amount REAL NOT NULL,
        date TEXT NOT NULL,
        approved_by INTEGER,
        description TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(approved_by) REFERENCES users(id)
    );

    -- ── INVENTORY ─────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS inventory_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT,
        quantity INTEGER DEFAULT 0,
        condition TEXT DEFAULT 'Good',
        location TEXT,
        purchase_date TEXT,
        value REAL,
        notes TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );

    -- ── LIBRARY ───────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS library_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT,
        isbn TEXT UNIQUE,
        category TEXT,
        copies INTEGER DEFAULT 1,
        available INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS book_borrowings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        borrow_date TEXT DEFAULT (date('now')),
        due_date TEXT NOT NULL,
        return_date TEXT,
        fine REAL DEFAULT 0,
        status TEXT DEFAULT 'borrowed',  -- borrowed/returned/overdue
        FOREIGN KEY(book_id) REFERENCES library_books(id),
        FOREIGN KEY(student_id) REFERENCES students(id)
    );

    -- ── DISCIPLINE ────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS incidents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        reported_by INTEGER NOT NULL,
        date TEXT NOT NULL,
        type TEXT NOT NULL,
        severity TEXT DEFAULT 'Minor',
        description TEXT,
        action_taken TEXT,
        parent_notified INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(reported_by) REFERENCES users(id)
    );

    -- ── COMMUNICATIONS ────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        target TEXT DEFAULT 'all',
        created_by INTEGER,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(created_by) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS sms_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'sent',
        created_at TEXT DEFAULT (datetime('now'))
    );

    -- ── AUDIT ─────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT NOT NULL,
        table_name TEXT,
        record_id INTEGER,
        ip_address TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    conn.commit()
    conn.close()

def seed_db():
    """Seed initial data."""
    import hashlib, secrets
    conn = get_db()
    c = conn.cursor()

    # Roles
    roles = [
        ('master_admin', 'Full system access'),
        ('admin', 'School administrator'),
        ('teacher', 'Classroom teacher'),
        ('bursar', 'Finance officer'),
        ('parent', 'Parent/Guardian'),
        ('librarian', 'Library staff'),
    ]
    for r in roles:
        c.execute("INSERT OR IGNORE INTO roles(name,description) VALUES(?,?)", r)

    # Default master admin
    pwd = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users(username,email,password_hash,full_name,role_id) VALUES(?,?,?,?,1)",
              ('admin', 'admin@school.ac.ke', pwd, 'System Administrator'))

    # Academic year and terms
    c.execute("INSERT OR IGNORE INTO academic_years(year,is_current) VALUES('2025',1)")
    year_id = c.execute("SELECT id FROM academic_years WHERE year='2025'").fetchone()[0]
    for t in [('Term 1','2025-01-06','2025-04-04'),('Term 2','2025-05-05','2025-08-08'),('Term 3','2025-09-08','2025-11-28')]:
        c.execute("INSERT OR IGNORE INTO terms(name,year_id,start_date,end_date,is_current) VALUES(?,?,?,?,?)",
                  (t[0], year_id, t[1], t[2], 1 if t[0]=='Term 1' else 0))

    # Classes (CBC: PP1-PP2, Grade 1-9)
    classes = [('PP1',0),('PP2',0),('Grade 1',1),('Grade 2',2),('Grade 3',3),
               ('Grade 4',4),('Grade 5',5),('Grade 6',6),('Grade 7',7),('Grade 8',8),('Grade 9',9)]
    for cls in classes:
        c.execute("INSERT OR IGNORE INTO classes(name,level) VALUES(?,?)", cls)

    # Streams per class
    for cls_row in c.execute("SELECT id FROM classes").fetchall():
        for s in ['A','B']:
            c.execute("INSERT OR IGNORE INTO streams(name,class_id,capacity) VALUES(?,?,45)", (s, cls_row[0]))

    # Departments
    for d in ['Sciences','Humanities','Languages','Mathematics','Arts & PE','Administration']:
        c.execute("INSERT OR IGNORE INTO departments(name) VALUES(?)", (d,))

    # Subjects
    subjects = [
        ('Mathematics','MATH',1), ('English','ENG',3), ('Kiswahili','KIS',3),
        ('Science & Technology','SCI',1), ('Social Studies','SST',2),
        ('Creative Arts','CRE',5), ('Physical Education','PE',5),
        ('Religious Education','RE',2), ('Agriculture','AGR',1),
        ('Home Science','HS',2), ('Integrated Science','ISCI',1),
    ]
    for s in subjects:
        dept = c.execute("SELECT id FROM departments WHERE id=?", (s[2],)).fetchone()
        c.execute("INSERT OR IGNORE INTO subjects(name,code,department_id) VALUES(?,?,?)", (s[0], s[1], s[2]))

    # Sample students
    sample_students = [
        ('ADM001','Alice Wanjiku Kamau','F','2015-03-12',3,1),
        ('ADM002','Brian Otieno Odhiambo','M','2014-07-22',3,2),
        ('ADM003','Cynthia Nyambura Mwangi','F','2015-01-05',3,1),
        ('ADM004','David Kipchoge Ruto','M','2014-11-30',4,1),
        ('ADM005','Esther Auma Onyango','F','2013-09-15',4,2),
        ('ADM006','Felix Mutua Kioko','M','2013-05-20',5,1),
        ('ADM007','Grace Wangari Njoroge','F','2012-08-14',5,2),
        ('ADM008','Hassan Abdi Mohamed','M','2012-03-08',6,1),
        ('ADM009','Irene Chebet Koech','F','2011-12-25',6,2),
        ('ADM010','James Mwenda Muriithi','M','2011-06-19',7,1),
    ]
    for s in sample_students:
        c.execute("INSERT OR IGNORE INTO students(admission_no,full_name,gender,dob,class_id,stream_id) VALUES(?,?,?,?,?,?)", s)

    # Sample staff
    c.execute("INSERT OR IGNORE INTO staff(staff_no,full_name,email,phone,department_id,role) VALUES(?,?,?,?,?,?)",
              ('TCH001','Mary Adhiambo Omollo','mary@school.ac.ke','0712345678',3,'Teacher'))
    c.execute("INSERT OR IGNORE INTO staff(staff_no,full_name,email,phone,department_id,role) VALUES(?,?,?,?,?,?)",
              ('TCH002','John Kamande Mwangi','john@school.ac.ke','0723456789',1,'Teacher'))

    # Fee structure for Grade 3
    cls3 = c.execute("SELECT id FROM classes WHERE name='Grade 3'").fetchone()
    term1 = c.execute("SELECT id FROM terms WHERE name='Term 1'").fetchone()
    if cls3 and term1:
        c.execute("INSERT OR IGNORE INTO fee_structures(name,class_id,term_id) VALUES(?,?,?)",
                  ('Grade 3 Term 1 2025', cls3[0], term1[0]))
        fs_id = c.execute("SELECT id FROM fee_structures WHERE class_id=? AND term_id=?", (cls3[0],term1[0])).fetchone()
        if fs_id:
            for item in [('Tuition Fee',8500),('Activity Fee',500),('Lunch Fee',3000),('Transport',2000)]:
                c.execute("INSERT OR IGNORE INTO fee_items(structure_id,name,amount) VALUES(?,?,?)", (fs_id[0],item[0],item[1]))

    # Sample invoices and payments
    for i, s in enumerate(c.execute("SELECT id FROM students LIMIT 10").fetchall()):
        total = 14000
        c.execute("INSERT OR IGNORE INTO invoices(student_id,term_id,total_amount,paid_amount,status) VALUES(?,?,?,?,?)",
                  (s[0], 1, total, [14000,8000,14000,0,14000,5000,14000,3000,14000,14000][i],
                   ['paid','partial','paid','unpaid','paid','partial','paid','partial','paid','paid'][i]))

    # Sample attendance
    import datetime as dt
    for day_offset in range(10):
        date = (dt.date(2025,1,6) + dt.timedelta(days=day_offset)).isoformat()
        for student in c.execute("SELECT id,class_id FROM students LIMIT 10").fetchall():
            import random
            status = random.choices(['P','P','P','P','A','L'], k=1)[0]
            c.execute("INSERT OR IGNORE INTO attendance(student_id,class_id,date,status) VALUES(?,?,?,?)",
                      (student[0], student[1], date, status))

    # Sample exams
    c.execute("INSERT OR IGNORE INTO exams(name,type,class_id,term_id,date,max_marks) VALUES(?,?,?,?,?,?)",
              ('End Term 1 2025','End of Term',3,1,'2025-04-01',100))
    exam = c.execute("SELECT id FROM exams WHERE name='End Term 1 2025'").fetchone()
    if exam:
        for student in c.execute("SELECT id FROM students WHERE class_id=3").fetchall():
            for subj in c.execute("SELECT id FROM subjects LIMIT 6").fetchall():
                import random
                marks = random.randint(35, 98)
                grade = 'A' if marks>=80 else 'B' if marks>=65 else 'C' if marks>=50 else 'D' if marks>=40 else 'E'
                c.execute("INSERT OR IGNORE INTO exam_results(exam_id,student_id,subject_id,marks,grade) VALUES(?,?,?,?,?)",
                          (exam[0], student[0], subj[0], marks, grade))

    # Sample inventory
    inventory = [
        ('Textbooks - Mathematics Grade 3','Books',120,'Good','Library Block'),
        ('Plastic Chairs','Furniture',200,'Good','Stores'),
        ('Computers','Electronics',15,'Good','Computer Lab'),
        ('Projectors','Electronics',3,'Good','Admin Block'),
        ('Football','Sports',5,'Good','Sports Store'),
    ]
    for item in inventory:
        c.execute("INSERT OR IGNORE INTO inventory_items(name,category,quantity,condition,location) VALUES(?,?,?,?,?)", item)

    # Sample library books
    books = [
        ('Things Fall Apart','Chinua Achebe','978-0385474542','Fiction',5,3),
        ('A Grain of Wheat','Ngugi wa Thiongo','978-0143039792','Fiction',3,2),
        ('Mathematics Grade 6','KLB Publishers','978-9966100400','Textbook',10,8),
        ('English Grammar in Use','Raymond Murphy','978-1108457651','Reference',4,4),
        ('Junior Science','Oxford University Press','978-0195745016','Textbook',8,6),
    ]
    for b in books:
        c.execute("INSERT OR IGNORE INTO library_books(title,author,isbn,category,copies,available) VALUES(?,?,?,?,?,?)", b)

    # Announcements
    c.execute("INSERT OR IGNORE INTO announcements(title,content,target,created_by) VALUES(?,?,?,1)",
              ('Term 1 2025 Fee Payment Deadline',
               'All parents are reminded that Term 1 fees should be paid by 20th January 2025. M-Pesa payments to Paybill 123456, Account: Admission Number.',
               'parents'))
    c.execute("INSERT OR IGNORE INTO announcements(title,content,target,created_by) VALUES(?,?,?,1)",
              ('Sports Day - 15th February 2025',
               'The annual sports day will be held on 15th February 2025. All students must come in full sports attire.',
               'all'))

    # Discipline incidents
    for s in c.execute("SELECT id FROM students LIMIT 3").fetchall():
        c.execute("INSERT OR IGNORE INTO incidents(student_id,reported_by,date,type,severity,description,action_taken) VALUES(?,?,?,?,?,?,?)",
                  (s[0], 1, '2025-01-15', 'Misconduct', 'Minor', 'Late to school', 'Warning issued'))

    conn.commit()
    conn.close()
