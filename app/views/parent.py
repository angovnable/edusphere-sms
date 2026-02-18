from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('parent', __name__, url_prefix='/parent')

@bp.route('/')
@login_required
def index():
    db = get_db()
    # For demo, show all students with their data
    students = db.execute("""
        SELECT s.*, c.name as class_name, st.name as stream_name
        FROM students s LEFT JOIN classes c ON s.class_id=c.id LEFT JOIN streams st ON s.stream_id=st.id
        WHERE s.is_active=1 LIMIT 5
    """).fetchall()
    db.close()
    return render_template('parent/index.html', students=students)

@bp.route('/child/<int:id>')
@login_required
def child(id):
    db = get_db()
    student = db.execute("""
        SELECT s.*, c.name as class_name, st.name as stream_name
        FROM students s LEFT JOIN classes c ON s.class_id=c.id LEFT JOIN streams st ON s.stream_id=st.id
        WHERE s.id=?
    """, (id,)).fetchone()
    results = db.execute("""
        SELECT er.*, sub.name as subject, e.name as exam_name, e.date as exam_date
        FROM exam_results er JOIN subjects sub ON er.subject_id=sub.id JOIN exams e ON er.exam_id=e.id
        WHERE er.student_id=? ORDER BY e.date DESC LIMIT 20
    """, (id,)).fetchall()
    invoice = db.execute("SELECT * FROM invoices WHERE student_id=? ORDER BY created_at DESC LIMIT 1", (id,)).fetchone()
    payments = db.execute("""
        SELECT p.* FROM payments p WHERE p.student_id=? ORDER BY p.created_at DESC LIMIT 10
    """, (id,)).fetchall()
    attendance = db.execute("""
        SELECT date,status FROM attendance WHERE student_id=? ORDER BY date DESC LIMIT 30
    """, (id,)).fetchall()
    announcements = db.execute("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 5").fetchall()
    db.close()
    return render_template('parent/child.html',
        student=student, results=results, invoice=invoice,
        payments=payments, attendance=attendance, announcements=announcements)
