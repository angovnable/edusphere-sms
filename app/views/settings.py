import os
from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required, get_current_user, hash_password, check_password

bp = Blueprint('settings', __name__, url_prefix='/settings')

def run_query(sql, params=()):
    """Run a write query on either SQLite or MySQL."""
    db = get_db()
    try:
        if os.environ.get('DATABASE_URL'):
            # MySQL — use %s placeholders
            sql = sql.replace('?', '%s')
            cursor = db.cursor()
            cursor.execute(sql, params)
            cursor.close()
        else:
            # SQLite
            db.execute(sql, params)
        db.commit()
    finally:
        db.close()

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

    run_query("UPDATE users SET password_hash=? WHERE id=?",
              (hash_password(new_pwd), user['id']))

    flash('Password changed successfully!', 'success')
    return redirect(url_for('settings.index'))

@bp.route('/profile', methods=['POST'])
@login_required
def update_profile():
    user = get_current_user()
    run_query("UPDATE users SET full_name=?, email=? WHERE id=?",
              (request.form.get('full_name'), request.form.get('email'), user['id']))
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('settings.index'))