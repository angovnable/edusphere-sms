from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('discipline', __name__, url_prefix='/discipline')

@bp.route('/')
@login_required
def index():
    db = get_db()
    incidents = db.execute("""
        SELECT i.*, s.full_name, s.admission_no, c.name as class_name, u.full_name as reporter
        FROM incidents i
        JOIN students s ON i.student_id=s.id
        LEFT JOIN classes c ON s.class_id=c.id
        LEFT JOIN users u ON i.reported_by=u.id
        ORDER BY i.date DESC
    """).fetchall()
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    summary = db.execute("""
        SELECT severity, COUNT(*) as count FROM incidents GROUP BY severity
    """).fetchall()
    db.close()
    return render_template('discipline/index.html', incidents=incidents, students=students, summary=summary)

@bp.route('/add', methods=['POST'])
@login_required
def add():
    db = get_db()
    f = request.form
    db.execute("""
        INSERT INTO incidents(student_id,reported_by,date,type,severity,description,action_taken,parent_notified)
        VALUES(?,?,?,?,?,?,?,?)
    """, (f['student_id'], session.get('user_id'), f['date'], f['type'],
          f.get('severity','Minor'), f.get('description'), f.get('action_taken'),
          1 if f.get('parent_notified') else 0))
    db.commit()
    db.close()
    flash('Incident recorded.', 'success')
    return redirect(url_for('discipline.index'))
