from flask import Blueprint, render_template
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('dashboard', __name__)

@bp.route('/')
@bp.route('/dashboard')
@login_required
def index():
    db = get_db()
    stats = {
        'students': db.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()[0],
        'staff': db.execute("SELECT COUNT(*) FROM staff WHERE is_active=1").fetchone()[0],
        'classes': db.execute("SELECT COUNT(*) FROM classes").fetchone()[0],
        'total_fees': db.execute("SELECT COALESCE(SUM(total_amount),0) FROM invoices").fetchone()[0],
        'paid_fees': db.execute("SELECT COALESCE(SUM(paid_amount),0) FROM invoices").fetchone()[0],
        'unpaid': db.execute("SELECT COUNT(*) FROM invoices WHERE status='unpaid'").fetchone()[0],
        'announcements': db.execute("SELECT COUNT(*) FROM announcements").fetchone()[0],
        'books': db.execute("SELECT COUNT(*) FROM library_books").fetchone()[0],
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
          SUM(CASE WHEN status='P' THEN 1 ELSE 0 END) as present,
          SUM(CASE WHEN status='A' THEN 1 ELSE 0 END) as absent,
          SUM(CASE WHEN status='L' THEN 1 ELSE 0 END) as late,
          COUNT(*) as total
        FROM attendance WHERE date=?
    """, (today,)).fetchone()
    # Announcements
    announcements = db.execute("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 5").fetchall()
    # Fee collection by class (as plain lists for JSON serialization)
    fee_by_class = db.execute("""
        SELECT c.name, COALESCE(SUM(i.paid_amount),0) as paid, COALESCE(SUM(i.total_amount),0) as total
        FROM classes c LEFT JOIN students s ON s.class_id=c.id
        LEFT JOIN invoices i ON i.student_id=s.id
        GROUP BY c.id ORDER BY c.level LIMIT 8
    """).fetchall()
    fee_by_class = [list(r) for r in fee_by_class]
    db.close()
    return render_template('dashboard/index.html',
        stats=stats, recent_students=recent_students,
        att=att, announcements=announcements,
        fee_by_class=fee_by_class, today=today)
