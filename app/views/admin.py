from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.route('/')
@login_required
def index():
    db = get_db()
    users = db.execute("SELECT u.*,r.name as role_name FROM users u JOIN roles r ON u.role_id=r.id ORDER BY u.full_name").fetchall()
    roles = db.execute("SELECT * FROM roles").fetchall()
    classes = db.execute("SELECT c.*,COUNT(s.id) as student_count FROM classes c LEFT JOIN students s ON s.class_id=c.id AND s.is_active=1 GROUP BY c.id ORDER BY c.level").fetchall()
    subjects = db.execute("SELECT s.*,d.name as dept_name FROM subjects s LEFT JOIN departments d ON s.department_id=d.id ORDER BY s.name").fetchall()
    departments = db.execute("SELECT * FROM departments").fetchall()
    audit = db.execute("SELECT al.*,u.full_name FROM audit_logs al LEFT JOIN users u ON al.user_id=u.id ORDER BY al.created_at DESC LIMIT 20").fetchall()
    db.close()
    return render_template('admin/index.html',
        users=users, roles=roles, classes=classes,
        subjects=subjects, departments=departments, audit=audit)

@bp.route('/users/add', methods=['POST'])
@login_required
def add_user():
    from ..auth_utils import hash_password
    db = get_db()
    f = request.form
    pwd_hash = hash_password(f.get('password', 'Password123'))
    db.execute("INSERT OR IGNORE INTO users(username,email,password_hash,full_name,role_id) VALUES(?,?,?,?,?)",
               (f['username'], f['email'], pwd_hash, f['full_name'], f['role_id']))
    db.commit()
    db.close()
    flash(f'User {f["full_name"]} created.', 'success')
    return redirect(url_for('admin.index'))

@bp.route('/subjects/add', methods=['POST'])
@login_required
def add_subject():
    db = get_db()
    f = request.form
    db.execute("INSERT OR IGNORE INTO subjects(name,code,department_id) VALUES(?,?,?)",
               (f['name'], f['code'], f.get('department_id') or None))
    db.commit()
    db.close()
    flash('Subject added.', 'success')
    return redirect(url_for('admin.index'))
