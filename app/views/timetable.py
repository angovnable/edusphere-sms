from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('timetable', __name__, url_prefix='/timetable')

DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday']
PERIODS = list(range(1,9))

@bp.route('/')
@login_required
def index():
    db = get_db()
    class_id = request.args.get('class_id','')
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    grid = {}
    subjects = db.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    staff = db.execute("SELECT * FROM staff WHERE is_active=1 ORDER BY full_name").fetchall()
    terms = db.execute("SELECT t.*,ay.year FROM terms t JOIN academic_years ay ON t.year_id=ay.id ORDER BY t.id DESC").fetchall()
    if class_id:
        slots = db.execute("""
            SELECT tt.*,s.name as subject_name,st.full_name as teacher_name
            FROM timetable tt
            JOIN subjects s ON tt.subject_id=s.id
            JOIN staff st ON tt.staff_id=st.id
            WHERE tt.class_id=?
        """, (class_id,)).fetchall()
        for slot in slots:
            grid[(slot['day'], slot['period'])] = slot
    db.close()
    return render_template('timetable/index.html',
        classes=classes, class_id=class_id, grid=grid,
        days=DAYS, periods=PERIODS, subjects=subjects, staff=staff, terms=terms)

@bp.route('/slot/add', methods=['POST'])
@login_required
def add_slot():
    db = get_db()
    f = request.form
    # Check for conflicts
    conflict = db.execute("""
        SELECT id FROM timetable WHERE class_id=? AND day=? AND period=?
    """, (f['class_id'], f['day'], int(f['period']))).fetchone()
    if conflict:
        db.execute("""
            UPDATE timetable SET subject_id=?,staff_id=?,room=? WHERE id=?
        """, (f['subject_id'], f['staff_id'], f.get('room',''), conflict['id']))
    else:
        db.execute("""
            INSERT INTO timetable(class_id,subject_id,staff_id,day,period,room,term_id)
            VALUES(?,?,?,?,?,?,?)
        """, (f['class_id'], f['subject_id'], f['staff_id'],
              f['day'], int(f['period']), f.get('room',''), f.get('term_id') or None))
    db.commit()
    db.close()
    flash('Timetable slot saved.', 'success')
    return redirect(url_for('timetable.index', class_id=f['class_id']))
