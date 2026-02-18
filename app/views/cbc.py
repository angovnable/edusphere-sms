from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('cbc', __name__, url_prefix='/cbc')

@bp.route('/')
@login_required
def index():
    db = get_db()
    classes = db.execute("SELECT * FROM classes WHERE level<=9 ORDER BY level").fetchall()
    class_id = request.args.get('class_id','')
    student_id = request.args.get('student_id','')
    term_id = request.args.get('term_id','')
    terms = db.execute("SELECT t.*,ay.year FROM terms t JOIN academic_years ay ON t.year_id=ay.id ORDER BY t.id DESC").fetchall()
    learning_areas = []
    students = []
    assessments = {}
    if class_id:
        learning_areas = db.execute("""
            SELECT la.*, GROUP_CONCAT(s.id||':'||s.name,'|') as strands_raw
            FROM cbc_learning_areas la
            LEFT JOIN cbc_strands s ON s.la_id=la.id
            WHERE la.class_id=?
            GROUP BY la.id
        """, (class_id,)).fetchall()
        students = db.execute("SELECT * FROM students WHERE class_id=? AND is_active=1 ORDER BY full_name", (class_id,)).fetchall()
        if student_id and term_id:
            asses = db.execute("SELECT * FROM cbc_assessments WHERE student_id=? AND term_id=?", (student_id, term_id)).fetchall()
            assessments = {a['strand_id']: a for a in asses}
    db.close()
    return render_template('cbc/index.html',
        classes=classes, class_id=class_id, student_id=student_id,
        term_id=term_id, terms=terms, learning_areas=learning_areas,
        students=students, assessments=assessments)

@bp.route('/assess', methods=['POST'])
@login_required
def assess():
    db = get_db()
    f = request.form
    student_id = f['student_id']
    term_id = f['term_id']
    strand_ids = request.form.getlist('strand_id[]')
    levels = request.form.getlist('level[]')
    remarks_list = request.form.getlist('remarks[]')
    for i, strand_id in enumerate(strand_ids):
        level = levels[i] if i < len(levels) else 'ME'
        remark = remarks_list[i] if i < len(remarks_list) else ''
        db.execute("""
            INSERT OR REPLACE INTO cbc_assessments(student_id,strand_id,term_id,level,remarks,entered_by)
            VALUES(?,?,?,?,?,?)
        """, (student_id, strand_id, term_id, level, remark, session.get('user_id')))
    db.commit()
    db.close()
    flash('CBC assessment saved.', 'success')
    return redirect(url_for('cbc.index',
        class_id=f.get('class_id'), student_id=student_id, term_id=term_id))
