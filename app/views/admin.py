from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('admin', __name__, url_prefix='/admin')


@bp.route('/')
@login_required
def index():
    db = get_db()

    users_raw = db.execute("""
        SELECT u.*, r.name AS role_name
        FROM users u
        JOIN roles r ON u.role_id = r.id
        ORDER BY u.full_name
    """).fetchall()

    # Convert rows → dict + format datetime safely
    users = []
    for u in users_raw:
        user = dict(u)

        user['last_login_fmt'] = (
            user['last_login'].strftime('%Y-%m-%d %H:%M')
            if user.get('last_login') else "Never"
        )

        users.append(user)

    roles = db.execute("SELECT * FROM roles").fetchall()

    classes = db.execute("""
        SELECT c.*, COUNT(s.id) AS student_count
        FROM classes c
        LEFT JOIN students s 
            ON s.class_id = c.id AND s.is_active = 1
        GROUP BY c.id, c.name
        ORDER BY c.name
    """).fetchall()

    subjects = db.execute(
        "SELECT * FROM subjects ORDER BY name"
    ).fetchall()

    departments = []
    audit = []

    db.close()

    return render_template(
        'admin/index.html',
        users=users,
        roles=roles,
        classes=classes,
        subjects=subjects,
        departments=departments,
        audit=audit
    )


@bp.route('/users/add', methods=['POST'])
@login_required
def add_user():
    from ..auth_utils import hash_password

    db = get_db()
    f = request.form

    pwd_hash = hash_password(f.get('password', 'Password123'))

    db.execute("""
        INSERT OR IGNORE INTO users
        (username, email, password_hash, full_name, role_id)
        VALUES (?, ?, ?, ?, ?)
    """, (
        f['username'],
        f['email'],
        pwd_hash,
        f['full_name'],
        f['role_id']
    ))

    db.commit()
    db.close()

    flash(f'User {f["full_name"]} created.', 'success')

    return redirect(url_for('admin.index'))


@bp.route('/subjects/add', methods=['POST'])
@login_required
def add_subject():
    db = get_db()
    f = request.form

    db.execute("""
        INSERT OR IGNORE INTO subjects (name, code)
        VALUES (?, ?)
    """, (f['name'], f['code']))

    db.commit()
    db.close()

    flash('Subject added.', 'success')

    return redirect(url_for('admin.index'))