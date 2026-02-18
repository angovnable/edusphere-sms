from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import hash_password, check_password, login_user, logout_user, get_current_user

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/login', methods=['GET','POST'])
def login():
    if get_current_user():
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        db = get_db()
        user = db.execute(
            "SELECT u.*,r.name as role_name FROM users u JOIN roles r ON u.role_id=r.id WHERE u.username=? AND u.is_active=1",
            (username,)
        ).fetchone()
        db.close()
        if user and check_password(password, user['password_hash']):
            login_user(user['id'])
            next_url = request.args.get('next') or url_for('dashboard.index')
            if user['role_name'] == 'parent':
                next_url = url_for('parent.index')
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            return redirect(next_url)
        flash('Invalid username or password.', 'danger')
    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
