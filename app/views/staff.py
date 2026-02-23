from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('staff', __name__, url_prefix='/staff')

@bp.route('/')
@login_required
def index():
    db = get_db()
    q = request.args.get('q','')
    query = "SELECT * FROM staff WHERE is_active=1"
    params = []
    if q:
        query += " AND (full_name LIKE ? OR staff_no LIKE ? OR email LIKE ?)"
        params = [f'%{q}%']*3
    query += " ORDER BY full_name"
    staff = db.execute(query, params).fetchall()
    db.close()
    return render_template('staff/index.html', staff=staff, departments=[], q=q)

@bp.route('/add', methods=['GET','POST'])
@login_required
def add():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        last = db.execute("SELECT staff_no FROM staff ORDER BY id DESC LIMIT 1").fetchone()
        try:
            val = (last['staff_no'] if isinstance(last, dict) else last[0]) if last else 'TCH000'
            num = int(val.replace('TCH','')) + 1
        except:
            num = 1
        staff_no = f'TCH{num:03d}'
        db.execute("""
            INSERT INTO staff(staff_no,full_name,email,phone,role,date_joined)
            VALUES(?,?,?,?,?,?)
        """, (staff_no, f['full_name'], f.get('email'), f.get('phone'),
              f.get('role','Teacher'), f.get('date_joined')))
        db.commit()
        flash(f'Staff {f["full_name"]} added with number {staff_no}.', 'success')
        db.close()
        return redirect(url_for('staff.index'))
    db.close()
    return render_template('staff/add.html', departments=[])
