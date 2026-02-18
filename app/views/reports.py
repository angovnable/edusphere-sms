from flask import Blueprint, render_template, request
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('reports', __name__, url_prefix='/reports')

@bp.route('/')
@login_required
def index():
    db = get_db()
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    terms = db.execute("SELECT t.*,ay.year FROM terms t JOIN academic_years ay ON t.year_id=ay.id ORDER BY t.id DESC").fetchall()
    exams = db.execute("SELECT e.*,c.name as class_name FROM exams e LEFT JOIN classes c ON e.class_id=c.id ORDER BY e.date DESC").fetchall()
    db.close()
    return render_template('reports/index.html', classes=classes, terms=terms, exams=exams)

@bp.route('/report-card')
@login_required
def report_card():
    db = get_db()
    student_id = request.args.get('student_id')
    exam_id = request.args.get('exam_id')
    student = None; results = []; exam = None
    if student_id:
        student = db.execute("""
            SELECT s.*,c.name as class_name,st.name as stream_name
            FROM students s LEFT JOIN classes c ON s.class_id=c.id LEFT JOIN streams st ON s.stream_id=st.id
            WHERE s.id=?
        """, (student_id,)).fetchone()
    if exam_id and student_id:
        exam = db.execute("SELECT e.*,c.name as class_name FROM exams e LEFT JOIN classes c ON e.class_id=c.id WHERE e.id=?", (exam_id,)).fetchone()
        results = db.execute("""
            SELECT er.*,s.name as subject FROM exam_results er JOIN subjects s ON er.subject_id=s.id
            WHERE er.exam_id=? AND er.student_id=? ORDER BY s.name
        """, (exam_id, student_id)).fetchall()
        # Rank
        total = sum(r['marks'] for r in results if r['marks'])
        count = len([r for r in results if r['marks']])
        avg = total / count if count else 0
    else:
        total = avg = 0
    db.close()
    return render_template('reports/report_card.html',
        student=student, results=results, exam=exam, total=total, avg=avg)

@bp.route('/fee-statement')
@login_required
def fee_statement():
    db = get_db()
    student_id = request.args.get('student_id')
    student = None; invoices = []; payments = []
    if student_id:
        student = db.execute("SELECT s.*,c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.id=?", (student_id,)).fetchone()
        invoices = db.execute("SELECT i.*,t.name as term_name FROM invoices i LEFT JOIN terms t ON i.term_id=t.id WHERE i.student_id=? ORDER BY i.created_at DESC", (student_id,)).fetchall()
        payments = db.execute("SELECT * FROM payments WHERE student_id=? ORDER BY created_at DESC", (student_id,)).fetchall()
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('reports/fee_statement.html', student=student, invoices=invoices, payments=payments, students=students)

@bp.route('/attendance-summary')
@login_required
def attendance_summary():
    db = get_db()
    class_id = request.args.get('class_id','')
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    data = []
    if class_id:
        data = db.execute("""
            SELECT s.full_name, s.admission_no,
              COUNT(a.id) as total,
              SUM(CASE WHEN a.status='P' THEN 1 ELSE 0 END) as present,
              SUM(CASE WHEN a.status='A' THEN 1 ELSE 0 END) as absent,
              SUM(CASE WHEN a.status='L' THEN 1 ELSE 0 END) as late,
              ROUND(100.0*SUM(CASE WHEN a.status='P' THEN 1 ELSE 0 END)/MAX(COUNT(a.id),1),1) as rate
            FROM students s
            LEFT JOIN attendance a ON a.student_id=s.id
            WHERE s.class_id=? AND s.is_active=1
            GROUP BY s.id ORDER BY rate ASC
        """, (class_id,)).fetchall()
    db.close()
    return render_template('reports/attendance_summary.html', classes=classes, class_id=class_id, data=data)
