from flask import Blueprint, render_template
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('dashboard', __name__)

def count(row):
    """Extract count from MySQL dict cursor or SQLite row."""
    if row is None:
        return 0
    if isinstance(row, dict):
        return list(row.values())[0] or 0
    return row[0] or 0

@bp.route('/')
@bp.route('/dashboard')
@login_required
def index():
    db = get_db()
    stats = {
        'students': count(db.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()),
        'staff': count(db.execute("SELECT COUNT(*) FROM staff WHERE is_active=1").fetchone()),
        'classes': count(db.execute("SELECT COUNT(*) FROM classes").fetchone()),
        'total_fees': count(db.execute("SELECT COALESCE(SUM(amount_paid),0) FROM fee_payments").fetchone()),
        'paid_fees': count(db.execute("SELECT COALESCE(SUM(amount_paid),0) FROM fee_payments").fetchone()),
        'unpaid': 0,
        'announcements': count(db.execute("SELECT COUNT(*) FROM announcements").fetchone()),
        'books': count(db.execute("SELECT COUNT(*) FROM library_books").fetchone()),
    }
    # Recent students
    recent_students = db.execute("""
        SELECT s.*, c.name as class_name FROM students s
        LEFT JOIN classes c ON s.class_id=c.id
        ORDER BY s.created_at DESC LIMIT 5
    """).fetchall()
    # Today's attendance summary
    import datetime
    today = datetime.date.today().isoformat()
    att = db.execute("""
        SELECT 
          SUM(CASE WHEN status='present' THEN 1 ELSE 0 END) as present,
          SUM(CASE WHEN status='absent' THEN 1 ELSE 0 END) as absent,
          SUM(CASE WHEN status='late' THEN 1 ELSE 0 END) as late,
          COUNT(*) as total
        FROM attendance WHERE date=?
    """, (today,)).fetchone()
    # Announcements
    announcements = db.execute("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 5").fetchall()
    # Fee collection by class
    fee_by_class = db.execute("""
        SELECT c.name, 
               COALESCE(SUM(fp.amount_paid),0) as paid,
               COALESCE(SUM(fs.amount),0) as total
        FROM classes c 
        LEFT JOIN students s ON s.class_id=c.id
        LEFT JOIN fee_payments fp ON fp.student_id=s.id
        LEFT JOIN fee_structures fs ON fs.class_id=c.id
        GROUP BY c.id, c.name LIMIT 8
    """).fetchall()
    fee_by_class = [list(r.values()) if isinstance(r, dict) else list(r) for r in fee_by_class]
    db.close()
    return render_template('dashboard/index.html',
        stats=stats, recent_students=recent_students,
        att=att, announcements=announcements,
        fee_by_class=fee_by_class, today=today)
