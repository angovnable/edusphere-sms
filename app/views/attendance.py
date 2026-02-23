from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required
import datetime

bp = Blueprint('attendance', __name__, url_prefix='/attendance')

@bp.route('/')
@login_required
def index():
    db = get_db()
    today = datetime.date.today().isoformat()
    date = request.args.get('date', today)
    class_id = request.args.get('class_id', '')
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    students = []
    records = {}
    if class_id:
        students = db.execute("SELECT * FROM students WHERE class_id=? AND is_active=1 ORDER BY full_name", (class_id,)).fetchall()
        recs = db.execute("SELECT * FROM attendance WHERE class_id=? AND date=?", (class_id, date)).fetchall()
        records = {(r['student_id'] if isinstance(r, dict) else r[1]): r for r in recs}
    summary = db.execute("""
        SELECT 
          SUM(CASE WHEN status='present' THEN 1 ELSE 0 END) as present,
          SUM(CASE WHEN status='absent' THEN 1 ELSE 0 END) as absent,
          SUM(CASE WHEN status='late' THEN 1 ELSE 0 END) as late,
          COUNT(*) as total
        FROM attendance WHERE date=?
    """, (date,)).fetchone()
    month_summary = []
    if class_id:
        month_summary = db.execute("""
            SELECT s.full_name, s.admission_no,
              SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) as present,
              SUM(CASE WHEN a.status='absent' THEN 1 ELSE 0 END) as absent,
              SUM(CASE WHEN a.status='late' THEN 1 ELSE 0 END) as late,
              COUNT(a.id) as total
            FROM students s
            LEFT JOIN attendance a ON a.student_id=s.id AND a.date LIKE ?
            WHERE s.class_id=? AND s.is_active=1
            GROUP BY s.id, s.full_name, s.admission_no ORDER BY s.full_name
        """, (date[:7]+'%', class_id)).fetchall()
    db.close()
    return render_template('attendance/index.html',
        classes=classes, students=students, records=records,
        date=date, class_id=class_id, summary=summary,
        month_summary=month_summary, today=today)

@bp.route('/submit', methods=['POST'])
@login_required
def submit():
    db = get_db()
    f = request.form
    class_id = f.get('class_id')
    date = f.get('date')
    student_ids = request.form.getlist('student_ids[]')
    statuses = {}
    for sid in student_ids:
        statuses[sid] = f.get(f'status_{sid}', 'present')
    for sid, status in statuses.items():
        db.execute("""
            INSERT INTO attendance(student_id,class_id,date,status,recorded_by)
            VALUES(?,?,?,?,?)
            ON DUPLICATE KEY UPDATE status=?, recorded_by=?
        """, (sid, class_id, date, status, session.get('user_id'), status, session.get('user_id')))
    db.commit()
    db.close()
    flash(f'Attendance recorded for {len(statuses)} students on {date}.', 'success')
    return redirect(url_for('attendance.index', class_id=class_id, date=date))
