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
    sms_logs = db.execute("SELECT * FROM sms_logs ORDER BY created_at DESC LIMIT 20").fetchall()
    db.close()
    return render_template('comms/index.html', announcements=announcements, sms_logs=sms_logs)

@bp.route('/announcement/add', methods=['POST'])
@login_required
def add_announcement():
    db = get_db()
    f = request.form
    db.execute("INSERT INTO announcements(title,content,target,created_by) VALUES(?,?,?,?)",
               (f['title'], f['content'], f.get('target','all'), session.get('user_id')))
    db.commit()
    db.close()
    flash('Announcement published.', 'success')
    return redirect(url_for('comms.index'))

@bp.route('/sms/send', methods=['POST'])
@login_required
def send_sms():
    db = get_db()
    f = request.form
    message = f.get('message','')
    target = f.get('target','all')
    # In production: integrate Africa's Talking / Twilio
    # Simulate sending
    if target == 'all':
        phones = db.execute("SELECT phone FROM parents WHERE phone IS NOT NULL").fetchall()
    elif target == 'class':
        phones = db.execute("""
            SELECT DISTINCT p.phone FROM parents p
            JOIN student_parents sp ON sp.parent_id=p.id
            JOIN students s ON s.id=sp.student_id
            WHERE s.class_id=? AND p.phone IS NOT NULL
        """, (f.get('class_id'),)).fetchall()
    else:
        phones = []
    for phone in phones:
        db.execute("INSERT INTO sms_logs(recipient,message,status) VALUES(?,?,'sent')", (phone[0], message))
    db.commit()
    db.close()
    flash(f'SMS sent to {len(phones)} recipients.', 'success')
    return redirect(url_for('comms.index'))
