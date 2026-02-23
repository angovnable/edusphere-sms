from flask import Blueprint, render_template
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('analytics', __name__, url_prefix='/analytics')

def safe_val(row, idx_or_key, default=0):
    if row is None: return default
    try:
        if isinstance(row, dict): return list(row.values())[0] or default
        return row[0] or default
    except: return default

@bp.route('/')
@login_required
def index():
    db = get_db()
    by_class = db.execute("""
        SELECT c.name, COUNT(s.id) as count,
               SUM(CASE WHEN s.gender='Male' THEN 1 ELSE 0 END) as male,
               SUM(CASE WHEN s.gender='Female' THEN 1 ELSE 0 END) as female
        FROM classes c LEFT JOIN students s ON s.class_id=c.id AND s.is_active=1
        GROUP BY c.id, c.name ORDER BY c.name
    """).fetchall()
    grade_dist = db.execute("""
        SELECT grade, COUNT(*) as count FROM exam_results WHERE grade IS NOT NULL GROUP BY grade ORDER BY grade
    """).fetchall()
    att_trend = db.execute("""
        SELECT date,
          ROUND(100.0*SUM(CASE WHEN status='present' THEN 1 ELSE 0 END)/COUNT(*),1) as rate
        FROM attendance GROUP BY date ORDER BY date DESC LIMIT 10
    """).fetchall()
    kpis = {
        'total_students': safe_val(db.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()),
        'total_staff': safe_val(db.execute("SELECT COUNT(*) FROM staff WHERE is_active=1").fetchone()),
        'collection_rate': 0,
        'avg_attendance': 0,
    }
    att_avg_row = db.execute("SELECT ROUND(100.0*SUM(CASE WHEN status='present' THEN 1 ELSE 0 END)/COUNT(*),1) FROM attendance").fetchone()
    kpis['avg_attendance'] = safe_val(att_avg_row) or 0
    subject_perf = db.execute("""
        SELECT sub.name, ROUND(AVG(er.marks),1) as avg_marks, COUNT(er.id) as count
        FROM exam_results er JOIN subjects sub ON er.subject_id=sub.id
        WHERE er.marks IS NOT NULL
        GROUP BY er.subject_id, sub.name ORDER BY avg_marks DESC
    """).fetchall()
    fee_collection = db.execute("""
        SELECT c.name, COALESCE(SUM(fp.amount_paid),0) as paid, 0 as total
        FROM classes c LEFT JOIN students s ON s.class_id=c.id
        LEFT JOIN fee_payments fp ON fp.student_id=s.id
        GROUP BY c.id, c.name ORDER BY c.name
    """).fetchall()
    db.close()
    by_class = [list(r.values()) if isinstance(r, dict) else list(r) for r in by_class]
    fee_collection = [list(r.values()) if isinstance(r, dict) else list(r) for r in fee_collection]
    grade_dist = [list(r.values()) if isinstance(r, dict) else list(r) for r in grade_dist]
    att_trend = [list(r.values()) if isinstance(r, dict) else list(r) for r in att_trend]
    return render_template('analytics/index.html',
        by_class=by_class, fee_collection=fee_collection,
        grade_dist=grade_dist, att_trend=att_trend,
        kpis=kpis, subject_perf=subject_perf, expense_cats=[])
