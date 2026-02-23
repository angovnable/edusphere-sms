from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('fees', __name__, url_prefix='/fees')

def val(row, key, default=0):
    if row is None: return default
    if isinstance(row, dict): return row.get(key, default) or default
    return default

@bp.route('/')
@login_required
def index():
    db = get_db()
    total_paid_row = db.execute("SELECT COALESCE(SUM(amount_paid),0) as total FROM fee_payments").fetchone()
    total_paid = val(total_paid_row, 'total')
    recent_payments = db.execute("""
        SELECT fp.*, s.full_name, s.admission_no, fs.name as fee_name, u.full_name as received_by_name
        FROM fee_payments fp
        JOIN students s ON fp.student_id=s.id
        LEFT JOIN fee_structures fs ON fp.fee_structure_id=fs.id
        LEFT JOIN users u ON fp.received_by=u.id
        ORDER BY fp.payment_date DESC LIMIT 20
    """).fetchall()
    structures = db.execute("""
        SELECT fs.*, c.name as class_name
        FROM fee_structures fs LEFT JOIN classes c ON fs.class_id=c.id
        ORDER BY fs.id DESC
    """).fetchall()
    db.close()
    summary = {'total_collected': total_paid, 'total_invoices': 0, 'total_billed': 0, 'outstanding': 0, 'fully_paid': 0, 'partial': 0, 'unpaid': 0}
    return render_template('fees/index.html', summary=summary, arrears=[], payments=recent_payments, expenses=[], total_expenses=0, structures=structures)

@bp.route('/payment/add', methods=['GET','POST'])
@login_required
def add_payment():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        amount = float(f.get('amount', 0))
        db.execute("""
            INSERT INTO fee_payments(student_id,fee_structure_id,amount_paid,payment_method,transaction_ref,received_by,notes)
            VALUES(?,?,?,?,?,?,?)
        """, (f['student_id'], f.get('fee_structure_id') or None, amount,
              f.get('method'), f.get('reference'), session.get('user_id'), f.get('notes')))
        db.commit()
        flash(f'Payment of KES {amount:,.0f} recorded successfully.', 'success')
        db.close()
        return redirect(url_for('fees.index'))
    student_id = request.args.get('student_id')
    students = db.execute("SELECT s.*, c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.is_active=1 ORDER BY s.full_name").fetchall()
    structures = db.execute("SELECT * FROM fee_structures ORDER BY name").fetchall()
    db.close()
    return render_template('fees/add_payment.html', students=students, structures=structures, student_id=student_id)

@bp.route('/structures')
@login_required
def structures():
    db = get_db()
    structs = db.execute("""
        SELECT fs.*, c.name as class_name
        FROM fee_structures fs LEFT JOIN classes c ON fs.class_id=c.id
        ORDER BY fs.id DESC
    """).fetchall()
    db.close()
    return render_template('fees/structures.html', structures=structs)

@bp.route('/structures/add', methods=['GET','POST'])
@login_required
def add_structure():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        db.execute("INSERT INTO fee_structures(name,amount,term,academic_year,class_id,description) VALUES(?,?,?,?,?,?)",
                   (f['name'], float(f.get('amount',0)), f.get('term'), f.get('academic_year'),
                    f.get('class_id') or None, f.get('description')))
        db.commit()
        flash('Fee structure created.', 'success')
        db.close()
        return redirect(url_for('fees.structures'))
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    db.close()
    return render_template('fees/add_structure.html', classes=classes, terms=[])
