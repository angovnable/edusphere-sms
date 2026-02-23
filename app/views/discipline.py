from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('discipline', __name__, url_prefix='/discipline')

@bp.route('/')
@login_required
def index():
    db = get_db()
    incidents = db.execute("""
        SELECT d.*, s.full_name, s.admission_no, c.name as class_name, u.full_name as reporter
        FROM discipline d
        JOIN students s ON d.student_id=s.id
        LEFT JOIN classes c ON s.class_id=c.id
        LEFT JOIN users u ON d.recorded_by=u.id
        ORDER BY d.incident_date DESC
    """).fetchall()
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('discipline/index.html', incidents=incidents, students=students)

@bp.route('/add', methods=['POST'])
@login_required
def add():
    db = get_db()
    f = request.form
    db.execute("""
        INSERT INTO discipline(student_id,recorded_by,incident_date,incident_type,description,action_taken)
        VALUES(?,?,?,?,?,?)
    """, (f['student_id'], session.get('user_id'), f['date'], f['type'],
          f.get('description'), f.get('action_taken')))
    db.commit()
    db.close()
    flash('Incident recorded.', 'success')
    return redirect(url_for('discipline.index'))
