from flask import Blueprint, render_template, request
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('reports', __name__, url_prefix='/reports')

@bp.route('/')
@login_required
def index():
    db = get_db()
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    exams = db.execute("SELECT e.*,c.name as class_name FROM exams e LEFT JOIN classes c ON e.class_id=c.id ORDER BY e.start_date DESC").fetchall()
    db.close()
    return render_template('reports/index.html', classes=classes, terms=[], exams=exams)

@bp.route('/report-card')
@login_required
def report_card():
    db = get_db()
    student_id = request.args.get('student_id')
    exam_id = request.args.get('exam_id')
    student = None; results = []; exam = None; total = 0; avg = 0
    if student_id:
        student = db.execute("""
            SELECT s.*,c.name as class_name
            FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.id=?
        """, (student_id,)).fetchone()
    if exam_id and student_id:
        exam = db.execute("SELECT e.*,c.name as class_name FROM exams e LEFT JOIN classes c ON e.class_id=c.id WHERE e.id=?", (exam_id,)).fetchone()
        results = db.execute("""
            SELECT er.*,s.name as subject FROM exam_results er JOIN subjects s ON er.subject_id=s.id
            WHERE er.exam_id=? AND er.student_id=? ORDER BY s.name
        """, (exam_id, student_id)).fetchall()
        marks = [r['marks'] if isinstance(r, dict) else r[4] for r in results if (r['marks'] if isinstance(r, dict) else r[4])]
        total = sum(marks)
        avg = total / len(marks) if marks else 0
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('reports/report_card.html', student=student, results=results, exam=exam, total=total, avg=avg, students=students)

@bp.route('/attendance-summary')
@login_required
def attendance_summary():
    db = get_db()
    class_id = request.args.get('class_id','')
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    data = []
    if class_id:
        data = db.execute("""
            SELECT s.full_name, s.admission_no,
              COUNT(a.id) as total,
              SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) as present,
              SUM(CASE WHEN a.status='absent' THEN 1 ELSE 0 END) as absent,
              SUM(CASE WHEN a.status='late' THEN 1 ELSE 0 END) as late
            FROM students s
            LEFT JOIN attendance a ON a.student_id=s.id
            WHERE s.class_id=? AND s.is_active=1
            GROUP BY s.id, s.full_name, s.admission_no ORDER BY s.full_name
        """, (class_id,)).fetchall()
    db.close()
    return render_template('reports/attendance_summary.html', classes=classes, class_id=class_id, data=data)

@bp.route('/fee-statement')
@login_required
def fee_statement():
    db = get_db()
    student_id = request.args.get('student_id')
    student = None; payments = []
    if student_id:
        student = db.execute("SELECT s.*,c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.id=?", (student_id,)).fetchone()
        payments = db.execute("""
            SELECT fp.*, fs.name as fee_name
            FROM fee_payments fp LEFT JOIN fee_structures fs ON fp.fee_structure_id=fs.id
            WHERE fp.student_id=? ORDER BY fp.payment_date DESC
        """, (student_id,)).fetchall()
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('reports/fee_statement.html', student=student, invoices=[], payments=payments, students=students)
