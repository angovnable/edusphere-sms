from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('exams', __name__, url_prefix='/exams')

@bp.route('/')
@login_required
def index():
    db = get_db()
    exams = db.execute("""
        SELECT e.*, c.name as class_name, COUNT(er.id) as result_count
        FROM exams e
        LEFT JOIN classes c ON e.class_id=c.id
        LEFT JOIN exam_results er ON er.exam_id=e.id
        GROUP BY e.id, e.name, e.exam_type, e.term, e.academic_year, e.start_date, e.end_date, e.created_at, c.name
        ORDER BY e.start_date DESC
    """).fetchall()
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    db.close()
    return render_template('exams/index.html', exams=exams, classes=classes, terms=[])

@bp.route('/add', methods=['POST'])
@login_required
def add():
    db = get_db()
    f = request.form
    db.execute("INSERT INTO exams(name,exam_type,class_id,term,academic_year,start_date,end_date) VALUES(?,?,?,?,?,?,?)",
               (f['name'], f.get('type'), f.get('class_id') or None, f.get('term'),
                f.get('academic_year'), f.get('start_date'), f.get('end_date')))
    db.commit()
    db.close()
    flash('Exam created.', 'success')
    return redirect(url_for('exams.index'))

@bp.route('/<int:id>')
@login_required
def view(id):
    db = get_db()
    exam = db.execute("""
        SELECT e.*, c.name as class_name
        FROM exams e LEFT JOIN classes c ON e.class_id=c.id
        WHERE e.id=?
    """, (id,)).fetchone()
    results = db.execute("""
        SELECT er.*, s.full_name, s.admission_no, sub.name as subject_name
        FROM exam_results er
        JOIN students s ON er.student_id=s.id
        JOIN subjects sub ON er.subject_id=sub.id
        WHERE er.exam_id=?
        ORDER BY s.full_name, sub.name
    """, (id,)).fetchall()
    subjects = db.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    class_id = (exam['class_id'] if isinstance(exam, dict) else exam[2]) if exam else None
    students = []
    if class_id:
        students = db.execute("SELECT * FROM students WHERE class_id=? AND is_active=1 ORDER BY full_name", (class_id,)).fetchall()
    db.close()
    return render_template('exams/view.html', exam=exam, results=results, subjects=subjects, students=students)

@bp.route('/<int:exam_id>/marks', methods=['POST'])
@login_required
def enter_marks(exam_id):
    db = get_db()
    student_id = request.form.get('student_id')
    subject_id = request.form.get('subject_id')
    marks = request.form.get('marks')
    if marks:
        marks = float(marks)
        grade = 'A' if marks>=80 else 'B' if marks>=65 else 'C' if marks>=50 else 'D' if marks>=40 else 'E'
        db.execute("""
            INSERT INTO exam_results(exam_id,student_id,subject_id,marks,grade,recorded_by)
            VALUES(?,?,?,?,?,?)
        """, (exam_id, student_id, subject_id, marks, grade, session.get('user_id')))
        db.commit()
    db.close()
    return redirect(url_for('exams.view', id=exam_id))
