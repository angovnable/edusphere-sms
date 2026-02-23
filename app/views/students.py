from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('students', __name__, url_prefix='/students')

@bp.route('/')
@login_required
def index():
    db = get_db()
    q = request.args.get('q','')
    class_id = request.args.get('class_id','')
    status = request.args.get('status','active')
    query = """
        SELECT s.*, c.name as class_name
        FROM students s
        LEFT JOIN classes c ON s.class_id=c.id
        WHERE 1=1
    """
    params = []
    if status == 'active':
        query += " AND s.is_active=1"
    elif status == 'inactive':
        query += " AND s.is_active=0"
    if q:
        query += " AND (s.full_name LIKE ? OR s.admission_no LIKE ?)"
        params += [f'%{q}%', f'%{q}%']
    if class_id:
        query += " AND s.class_id=?"
        params.append(class_id)
    query += " ORDER BY s.full_name"
    students = db.execute(query, params).fetchall()
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    db.close()
    return render_template('students/index.html', students=students, classes=classes, q=q, class_id=class_id, status=status)

@bp.route('/add', methods=['GET','POST'])
@login_required
def add():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        last = db.execute("SELECT admission_no FROM students ORDER BY id DESC LIMIT 1").fetchone()
        if last:
            try:
                val = last['admission_no'] if isinstance(last, dict) else last[0]
                num = int(val.replace('ADM','')) + 1
            except:
                num = 1
        else:
            num = 1
        adm = f'ADM{num:04d}'
        db.execute("""
            INSERT INTO students(admission_no,full_name,gender,date_of_birth,class_id,address,parent_name,parent_phone,parent_email)
            VALUES(?,?,?,?,?,?,?,?,?)
        """, (adm, f['full_name'], f.get('gender'), f.get('dob'),
              f.get('class_id') or None, f.get('address'),
              f.get('parent_name'), f.get('parent_phone'), f.get('parent_email')))
        db.commit()
        flash(f'Student {f["full_name"]} registered with admission number {adm}.', 'success')
        db.close()
        return redirect(url_for('students.index'))
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    db.close()
    return render_template('students/add.html', classes=classes)

@bp.route('/<int:id>')
@login_required
def view(id):
    db = get_db()
    student = db.execute("""
        SELECT s.*, c.name as class_name
        FROM students s LEFT JOIN classes c ON s.class_id=c.id
        WHERE s.id=?
    """, (id,)).fetchone()
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('students.index'))
    attendance = db.execute("""
        SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC LIMIT 20
    """, (id,)).fetchall()
    results = db.execute("""
        SELECT er.*, s.name as subject, e.name as exam_name
        FROM exam_results er
        JOIN subjects s ON er.subject_id=s.id
        JOIN exams e ON er.exam_id=e.id
        WHERE er.student_id=?
        ORDER BY e.start_date DESC
    """, (id,)).fetchall()
    fee_payments = db.execute("""
        SELECT fp.*, fs.name as fee_name
        FROM fee_payments fp 
        LEFT JOIN fee_structures fs ON fp.fee_structure_id=fs.id
        WHERE fp.student_id=? ORDER BY fp.payment_date DESC
    """, (id,)).fetchall()
    incidents = db.execute("SELECT * FROM discipline WHERE student_id=? ORDER BY incident_date DESC", (id,)).fetchall()
    db.close()
    return render_template('students/view.html',
        student=student, attendance=attendance, results=results,
        fee_payments=fee_payments, incidents=incidents)

@bp.route('/<int:id>/edit', methods=['GET','POST'])
@login_required
def edit(id):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id=?", (id,)).fetchone()
    if request.method == 'POST':
        f = request.form
        db.execute("""
            UPDATE students SET full_name=?,gender=?,date_of_birth=?,class_id=?,
            address=?,parent_name=?,parent_phone=?,parent_email=? WHERE id=?
        """, (f['full_name'], f.get('gender'), f.get('dob'),
              f.get('class_id') or None, f.get('address'),
              f.get('parent_name'), f.get('parent_phone'), f.get('parent_email'), id))
        db.commit()
        flash('Student record updated.', 'success')
        db.close()
        return redirect(url_for('students.view', id=id))
    classes = db.execute("SELECT * FROM classes ORDER BY name").fetchall()
    db.close()
    return render_template('students/edit.html', student=student, classes=classes)

@bp.route('/<int:id>/deactivate', methods=['POST'])
@login_required
def deactivate(id):
    db = get_db()
    db.execute("UPDATE students SET is_active=0 WHERE id=?", (id,))
    db.commit()
    db.close()
    flash('Student deactivated.', 'info')
    return redirect(url_for('students.index'))
