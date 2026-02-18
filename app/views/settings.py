from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db, USING_MYSQL
from ..auth_utils import login_required, get_current_user, hash_password, check_password

bp = Blueprint('settings', __name__, url_prefix='/settings')

def db_execute(db, sql, params=()):
    """Execute SQL compatible with both SQLite and MySQL."""
    if USING_MYSQL:
        sql = sql.replace('?', '%s')
        cursor = db.cursor()
        cursor.execute(sql, params)
        return cursor
    else:
        return db.execute(sql, params)

@bp.route('/')
@login_required
def index():
    user = get_current_user()
    return render_template('settings/index.html', user=user)

@bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    user = get_current_user()
    current = request.form.get('current_password', '')
    new_pwd = request.form.get('new_password', '')
    confirm = request.form.get('confirm_password', '')

    if not check_password(current, user['password_hash']):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('settings.index'))

    if len(new_pwd) < 6:
        flash('New password must be at least 6 characters.', 'danger')
        return redirect(url_for('settings.index'))

    if new_pwd != confirm:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('settings.index'))

    db = get_db()
    db_execute(db, "UPDATE users SET password_hash=? WHERE id=?",
               (hash_password(new_pwd), user['id']))
    db.commit()
    db.close()
    flash('Password changed successfully! Please log in again.', 'success')
    return redirect(url_for('settings.index'))

@bp.route('/profile', methods=['POST'])
@login_required
def update_profile():
    user = get_current_user()
    f = request.form
    db = get_db()
    db_execute(db, "UPDATE users SET full_name=?, email=? WHERE id=?",
               (f.get('full_name'), f.get('email'), user['id']))
    db.commit()
    db.close()
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('settings.index'))
