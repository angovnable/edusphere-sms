from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('staff', __name__, url_prefix='/staff')

@bp.route('/')
@login_required
def index():
    db = get_db()
    q = request.args.get('q','')
    query = "SELECT s.*,d.name as dept_name FROM staff s LEFT JOIN departments d ON s.department_id=d.id WHERE s.is_active=1"
    params = []
    if q:
        query += " AND (s.full_name LIKE ? OR s.staff_no LIKE ? OR s.email LIKE ?)"
        params = [f'%{q}%']*3
    query += " ORDER BY s.full_name"
    staff = db.execute(query, params).fetchall()
    departments = db.execute("SELECT * FROM departments").fetchall()
    db.close()
    return render_template('staff/index.html', staff=staff, departments=departments, q=q)

@bp.route('/add', methods=['GET','POST'])
@login_required
def add():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        last = db.execute("SELECT staff_no FROM staff ORDER BY id DESC LIMIT 1").fetchone()
        try:
            num = int((last['staff_no'] if last else 'TCH000').replace('TCH','')) + 1
        except:
            num = 1
        staff_no = f'TCH{num:03d}'
        db.execute("""
            INSERT INTO staff(staff_no,full_name,email,phone,department_id,role,gender,dob,hire_date,national_id,qualification)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
        """, (staff_no, f['full_name'], f.get('email'), f.get('phone'),
              f.get('department_id') or None, f.get('role','Teacher'),
              f.get('gender'), f.get('dob'), f.get('hire_date'),
              f.get('national_id'), f.get('qualification')))
        db.commit()
        flash(f'Staff {f["full_name"]} added with number {staff_no}.', 'success')
        db.close()
        return redirect(url_for('staff.index'))
    departments = db.execute("SELECT * FROM departments").fetchall()
    db.close()
    return render_template('staff/add.html', departments=departments)
