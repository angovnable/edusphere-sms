from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('exams', __name__, url_prefix='/exams')

@bp.route('/')
@login_required
def index():
    db = get_db()
    exams = db.execute("""
        SELECT e.*, c.name as class_name, t.name as term_name,
               COUNT(er.id) as result_count
        FROM exams e
        LEFT JOIN classes c ON e.class_id=c.id
        LEFT JOIN terms t ON e.term_id=t.id
        LEFT JOIN exam_results er ON er.exam_id=e.id
        GROUP BY e.id ORDER BY e.date DESC
    """).fetchall()
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    terms = db.execute("SELECT t.*,ay.year FROM terms t JOIN academic_years ay ON t.year_id=ay.id").fetchall()
    db.close()
    return render_template('exams/index.html', exams=exams, classes=classes, terms=terms)

@bp.route('/add', methods=['POST'])
@login_required
def add():
    db = get_db()
    f = request.form
    db.execute("INSERT INTO exams(name,type,class_id,term_id,date,max_marks,created_by) VALUES(?,?,?,?,?,?,?)",
               (f['name'], f['type'], f.get('class_id') or None, f.get('term_id') or None,
                f.get('date'), int(f.get('max_marks', 100)), session.get('user_id')))
    db.commit()
    db.close()
    flash('Exam created.', 'success')
    return redirect(url_for('exams.index'))

@bp.route('/<int:id>')
@login_required
def view(id):
    db = get_db()
    exam = db.execute("""
        SELECT e.*, c.name as class_name, t.name as term_name
        FROM exams e LEFT JOIN classes c ON e.class_id=c.id LEFT JOIN terms t ON e.term_id=t.id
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
    students = db.execute("""
        SELECT * FROM students WHERE class_id=? AND is_active=1 ORDER BY full_name
    """, (exam['class_id'],) if exam and exam['class_id'] else (0,)).fetchall()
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
        exam = db.execute("SELECT max_marks FROM exams WHERE id=?", (exam_id,)).fetchone()
        max_m = exam['max_marks'] if exam else 100
        pct = marks / max_m * 100
        grade = 'A' if pct>=80 else 'B' if pct>=65 else 'C' if pct>=50 else 'D' if pct>=40 else 'E'
        db.execute("""
            INSERT OR REPLACE INTO exam_results(exam_id,student_id,subject_id,marks,grade,entered_by)
            VALUES(?,?,?,?,?,?)
        """, (exam_id, student_id, subject_id, marks, grade, session.get('user_id')))
        db.commit()
    db.close()
    return redirect(url_for('exams.view', id=exam_id))
