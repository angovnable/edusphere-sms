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
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    grid = {}
    subjects = db.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    staff = db.execute("SELECT * FROM staff WHERE is_active=1 ORDER BY full_name").fetchall()
    if class_id:
        slots = db.execute("""
            SELECT tt.*,s.name as subject_name,st.full_name as teacher_name
            FROM timetable tt
            JOIN subjects s ON tt.subject_id=s.id
            JOIN staff st ON tt.staff_id=st.id
            WHERE tt.class_id=?
        """, (class_id,)).fetchall()
        for slot in slots:
            day = slot['day_of_week'] if isinstance(slot, dict) else slot[4]
            period_key = slot.get('start_time', '') if isinstance(slot, dict) else ''
            grid[(day, period_key)] = slot
    db.close()
    return render_template('timetable/index.html',
        classes=classes, class_id=class_id, grid=grid,
        days=DAYS, periods=PERIODS, subjects=subjects, staff=staff, terms=[])

@bp.route('/slot/add', methods=['POST'])
@login_required
def add_slot():
    db = get_db()
    f = request.form
    db.execute("""
        INSERT INTO timetable(class_id,subject_id,staff_id,day_of_week,start_time,end_time,room)
        VALUES(?,?,?,?,?,?,?)
    """, (f['class_id'], f['subject_id'], f['staff_id'],
          f['day'], f.get('start_time',''), f.get('end_time',''), f.get('room','')))
    db.commit()
    db.close()
    flash('Timetable slot saved.', 'success')
    return redirect(url_for('timetable.index', class_id=f['class_id']))
