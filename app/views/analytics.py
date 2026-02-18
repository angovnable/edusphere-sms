from flask import Blueprint, render_template
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('analytics', __name__, url_prefix='/analytics')

@bp.route('/')
@login_required
def index():
    db = get_db()
    # Student population by class
    by_class = db.execute("""
        SELECT c.name, COUNT(s.id) as count,
               SUM(CASE WHEN s.gender='M' THEN 1 ELSE 0 END) as male,
               SUM(CASE WHEN s.gender='F' THEN 1 ELSE 0 END) as female
        FROM classes c LEFT JOIN students s ON s.class_id=c.id AND s.is_active=1
        GROUP BY c.id ORDER BY c.level
    """).fetchall()
    # Fee collection per class
    fee_collection = db.execute("""
        SELECT c.name, COALESCE(SUM(i.paid_amount),0) as paid, COALESCE(SUM(i.total_amount),0) as total
        FROM classes c LEFT JOIN students s ON s.class_id=c.id
        LEFT JOIN invoices i ON i.student_id=s.id
        GROUP BY c.id ORDER BY c.level
    """).fetchall()
    # Exam performance - grade distribution
    grade_dist = db.execute("""
        SELECT grade, COUNT(*) as count FROM exam_results WHERE grade IS NOT NULL GROUP BY grade ORDER BY grade
    """).fetchall()
    # Attendance trend (last 10 days)
    att_trend = db.execute("""
        SELECT date,
          ROUND(100.0*SUM(CASE WHEN status='P' THEN 1 ELSE 0 END)/COUNT(*),1) as rate
        FROM attendance GROUP BY date ORDER BY date DESC LIMIT 10
    """).fetchall()
    # KPIs
    kpis = {
        'total_students': db.execute("SELECT COUNT(*) FROM students WHERE is_active=1").fetchone()[0],
        'total_staff': db.execute("SELECT COUNT(*) FROM staff WHERE is_active=1").fetchone()[0],
        'collection_rate': 0,
        'avg_attendance': 0,
    }
    fee_total = db.execute("SELECT COALESCE(SUM(total_amount),0), COALESCE(SUM(paid_amount),0) FROM invoices").fetchone()
    if fee_total[0] > 0:
        kpis['collection_rate'] = round(fee_total[1] / fee_total[0] * 100, 1)
    att_avg = db.execute("SELECT ROUND(100.0*SUM(CASE WHEN status='P' THEN 1 ELSE 0 END)/COUNT(*),1) FROM attendance").fetchone()[0]
    kpis['avg_attendance'] = att_avg or 0
    # Subject performance
    subject_perf = db.execute("""
        SELECT sub.name, ROUND(AVG(er.marks),1) as avg_marks, COUNT(er.id) as count
        FROM exam_results er JOIN subjects sub ON er.subject_id=sub.id
        WHERE er.marks IS NOT NULL
        GROUP BY er.subject_id ORDER BY avg_marks DESC
    """).fetchall()
    # Expense breakdown
    expense_cats = db.execute("""
        SELECT category, COALESCE(SUM(amount),0) as total FROM expenses GROUP BY category
    """).fetchall()
    db.close()
    # Convert to lists for JSON serialization
    by_class = [list(r) for r in by_class]
    fee_collection = [list(r) for r in fee_collection]
    grade_dist = [list(r) for r in grade_dist]
    att_trend = [list(r) for r in att_trend]
    return render_template('analytics/index.html',
        by_class=by_class, fee_collection=fee_collection,
        grade_dist=grade_dist, att_trend=att_trend,
        kpis=kpis, subject_perf=subject_perf, expense_cats=expense_cats)
