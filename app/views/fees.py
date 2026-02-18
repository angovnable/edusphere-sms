from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('fees', __name__, url_prefix='/fees')

@bp.route('/')
@login_required
def index():
    db = get_db()
    summary = db.execute("""
        SELECT 
          COUNT(*) as total_invoices,
          COALESCE(SUM(total_amount),0) as total_billed,
          COALESCE(SUM(paid_amount),0) as total_collected,
          COALESCE(SUM(total_amount-paid_amount),0) as outstanding,
          SUM(CASE WHEN status='paid' THEN 1 ELSE 0 END) as fully_paid,
          SUM(CASE WHEN status='partial' THEN 1 ELSE 0 END) as partial,
          SUM(CASE WHEN status='unpaid' THEN 1 ELSE 0 END) as unpaid
        FROM invoices
    """).fetchone()
    # Arrears (unpaid/partial)
    arrears = db.execute("""
        SELECT s.admission_no, s.full_name, c.name as class_name,
               i.total_amount, i.paid_amount, (i.total_amount-i.paid_amount) as balance,
               i.status, i.id as invoice_id, s.id as student_id
        FROM invoices i
        JOIN students s ON i.student_id=s.id
        LEFT JOIN classes c ON s.class_id=c.id
        WHERE i.status != 'paid'
        ORDER BY balance DESC
        LIMIT 20
    """).fetchall()
    # Recent payments
    payments = db.execute("""
        SELECT p.*, s.full_name, s.admission_no, u.full_name as received_by_name
        FROM payments p
        JOIN students s ON p.student_id=s.id
        LEFT JOIN users u ON p.received_by=u.id
        ORDER BY p.created_at DESC LIMIT 10
    """).fetchall()
    # Expenses
    expenses = db.execute("SELECT * FROM expenses ORDER BY date DESC LIMIT 10").fetchall()
    total_expenses = db.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0]
    db.close()
    return render_template('fees/index.html',
        summary=summary, arrears=arrears, payments=payments,
        expenses=expenses, total_expenses=total_expenses)

@bp.route('/payment/add', methods=['GET','POST'])
@login_required
def add_payment():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        from flask import g, session
        invoice = db.execute("SELECT * FROM invoices WHERE id=?", (f['invoice_id'],)).fetchone()
        if not invoice:
            flash('Invoice not found.', 'danger')
            return redirect(url_for('fees.index'))
        amount = float(f['amount'])
        new_paid = invoice['paid_amount'] + amount
        status = 'paid' if new_paid >= invoice['total_amount'] else 'partial'
        db.execute("""
            INSERT INTO payments(invoice_id,student_id,amount,method,reference,mpesa_code,received_by)
            VALUES(?,?,?,?,?,?,?)
        """, (f['invoice_id'], invoice['student_id'], amount,
              f['method'], f.get('reference',''), f.get('mpesa_code',''),
              session.get('user_id')))
        db.execute("UPDATE invoices SET paid_amount=?, status=? WHERE id=?",
                   (new_paid, status, f['invoice_id']))
        db.commit()
        flash(f'Payment of KES {amount:,.0f} recorded successfully.', 'success')
        db.close()
        return redirect(url_for('fees.index'))
    # Get student invoice
    student_id = request.args.get('student_id')
    students = db.execute("SELECT s.*, c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.is_active=1 ORDER BY s.full_name").fetchall()
    invoice = None
    if student_id:
        invoice = db.execute("SELECT * FROM invoices WHERE student_id=? AND status!='paid' ORDER BY created_at DESC LIMIT 1", (student_id,)).fetchone()
    db.close()
    return render_template('fees/add_payment.html', students=students, invoice=invoice, student_id=student_id)

@bp.route('/structures')
@login_required
def structures():
    db = get_db()
    structures = db.execute("""
        SELECT fs.*, c.name as class_name, t.name as term_name,
               COUNT(fi.id) as item_count, COALESCE(SUM(fi.amount),0) as total
        FROM fee_structures fs
        LEFT JOIN classes c ON fs.class_id=c.id
        LEFT JOIN terms t ON fs.term_id=t.id
        LEFT JOIN fee_items fi ON fi.structure_id=fs.id
        GROUP BY fs.id
        ORDER BY fs.created_at DESC
    """).fetchall()
    db.close()
    return render_template('fees/structures.html', structures=structures)

@bp.route('/structures/add', methods=['GET','POST'])
@login_required
def add_structure():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        db.execute("INSERT INTO fee_structures(name,class_id,term_id) VALUES(?,?,?)",
                   (f['name'], f.get('class_id') or None, f.get('term_id') or None))
        fs_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        # Add fee items
        names = request.form.getlist('item_name[]')
        amounts = request.form.getlist('item_amount[]')
        for n, a in zip(names, amounts):
            if n.strip() and a:
                db.execute("INSERT INTO fee_items(structure_id,name,amount) VALUES(?,?,?)", (fs_id, n, float(a)))
        db.commit()
        flash('Fee structure created.', 'success')
        db.close()
        return redirect(url_for('fees.structures'))
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    terms = db.execute("SELECT t.*,ay.year FROM terms t JOIN academic_years ay ON t.year_id=ay.id ORDER BY t.id DESC").fetchall()
    db.close()
    return render_template('fees/add_structure.html', classes=classes, terms=terms)

@bp.route('/invoices/generate', methods=['POST'])
@login_required
def generate_invoices():
    db = get_db()
    structure_id = request.form.get('structure_id')
    fs = db.execute("SELECT fs.*, COALESCE(SUM(fi.amount),0) as total FROM fee_structures fs LEFT JOIN fee_items fi ON fi.structure_id=fs.id WHERE fs.id=? GROUP BY fs.id", (structure_id,)).fetchone()
    if not fs:
        flash('Fee structure not found.', 'danger')
        return redirect(url_for('fees.structures'))
    students = db.execute("SELECT id FROM students WHERE class_id=? AND is_active=1", (fs['class_id'],)).fetchall()
    count = 0
    for s in students:
        existing = db.execute("SELECT id FROM invoices WHERE student_id=? AND term_id=?", (s[0], fs['term_id'])).fetchone()
        if not existing:
            db.execute("INSERT INTO invoices(student_id,term_id,total_amount,paid_amount,status) VALUES(?,?,?,0,'unpaid')",
                       (s[0], fs['term_id'], fs['total']))
            count += 1
    db.commit()
    db.close()
    flash(f'Generated {count} invoices for {fs["name"]}.', 'success')
    return redirect(url_for('fees.index'))

@bp.route('/expenses/add', methods=['POST'])
@login_required
def add_expense():
    from flask import session
    db = get_db()
    f = request.form
    db.execute("INSERT INTO expenses(title,category,amount,date,description,approved_by) VALUES(?,?,?,?,?,?)",
               (f['title'], f.get('category'), float(f['amount']), f['date'], f.get('description'), session.get('user_id')))
    db.commit()
    db.close()
    flash('Expense recorded.', 'success')
    return redirect(url_for('fees.index'))

@bp.route('/mpesa/stkpush', methods=['POST'])
@login_required
def mpesa_stkpush():
    f = request.form
    phone = f.get('phone','').strip()
    amount = f.get('amount','0')
    invoice_id = f.get('invoice_id')
    # In production: call Safaricom Daraja API
    # Simulated response:
    flash(f'M-Pesa STK Push sent to {phone} for KES {amount}. Please enter your PIN.', 'info')
    return redirect(url_for('fees.add_payment', student_id=f.get('student_id')))
