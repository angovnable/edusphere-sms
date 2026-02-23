from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('comms', __name__, url_prefix='/comms')

@bp.route('/')
@login_required
def index():
    db = get_db()
    announcements = db.execute("""
        SELECT a.*, u.full_name as created_by_name
        FROM announcements a LEFT JOIN users u ON a.created_by=u.id
        ORDER BY a.created_at DESC
    """).fetchall()
    db.close()
    return render_template('comms/index.html', announcements=announcements, sms_logs=[])

@bp.route('/announcement/add', methods=['POST'])
@login_required
def add_announcement():
    db = get_db()
    f = request.form
    db.execute("INSERT INTO announcements(title,content,target_audience,created_by) VALUES(?,?,?,?)",
               (f['title'], f['content'], f.get('target','all'), session.get('user_id')))
    db.commit()
    db.close()
    flash('Announcement published.', 'success')
    return redirect(url_for('comms.index'))
