from flask import Blueprint, render_template, request, redirect, url_for, flash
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
        SELECT s.*, c.name as class_name, st.name as stream_name
        FROM students s
        LEFT JOIN classes c ON s.class_id=c.id
        LEFT JOIN streams st ON s.stream_id=st.id
        WHERE 1=1
    """
    params = []
    if status == 'active': query += " AND s.is_active=1"; 
    elif status == 'inactive': query += " AND s.is_active=0"
    if q:
        query += " AND (s.full_name LIKE ? OR s.admission_no LIKE ?)"
        params += [f'%{q}%', f'%{q}%']
    if class_id:
        query += " AND s.class_id=?"
        params.append(class_id)
    query += " ORDER BY s.full_name"
    students = db.execute(query, params).fetchall()
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    db.close()
    return render_template('students/index.html', students=students, classes=classes, q=q, class_id=class_id, status=status)

@bp.route('/add', methods=['GET','POST'])
@login_required
def add():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        # Auto generate admission number
        last = db.execute("SELECT admission_no FROM students ORDER BY id DESC LIMIT 1").fetchone()
        if last:
            try:
                num = int(last['admission_no'].replace('ADM','')) + 1
            except:
                num = 1
        else:
            num = 1
        adm = f'ADM{num:04d}'
        db.execute("""
            INSERT INTO students(admission_no,full_name,gender,dob,class_id,stream_id,nemis_no,medical_notes,address)
            VALUES(?,?,?,?,?,?,?,?,?)
        """, (adm, f['full_name'], f['gender'], f.get('dob'), f.get('class_id') or None,
              f.get('stream_id') or None, f.get('nemis_no'), f.get('medical_notes'), f.get('address')))
        db.commit()
        flash(f'Student {f["full_name"]} registered with admission number {adm}.', 'success')
        db.close()
        return redirect(url_for('students.index'))
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    streams = db.execute("SELECT * FROM streams").fetchall()
    db.close()
    return render_template('students/add.html', classes=classes, streams=streams)

@bp.route('/<int:id>')
@login_required
def view(id):
    db = get_db()
    student = db.execute("""
        SELECT s.*, c.name as class_name, st.name as stream_name
        FROM students s LEFT JOIN classes c ON s.class_id=c.id LEFT JOIN streams st ON s.stream_id=st.id
        WHERE s.id=?
    """, (id,)).fetchone()
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('students.index'))
    # Recent attendance
    attendance = db.execute("""
        SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC LIMIT 20
    """, (id,)).fetchall()
    # Exam results
    results = db.execute("""
        SELECT er.*, s.name as subject, e.name as exam_name
        FROM exam_results er
        JOIN subjects s ON er.subject_id=s.id
        JOIN exams e ON er.exam_id=e.id
        WHERE er.student_id=?
        ORDER BY e.date DESC
    """, (id,)).fetchall()
    # Fee info
    invoices = db.execute("""
        SELECT i.*, t.name as term_name
        FROM invoices i LEFT JOIN terms t ON i.term_id=t.id
        WHERE i.student_id=? ORDER BY i.created_at DESC
    """, (id,)).fetchall()
    # Parents
    parents = db.execute("""
        SELECT p.*, sp.is_primary FROM parents p
        JOIN student_parents sp ON sp.parent_id=p.id
        WHERE sp.student_id=?
    """, (id,)).fetchall()
    # Discipline
    incidents = db.execute("SELECT * FROM incidents WHERE student_id=? ORDER BY date DESC", (id,)).fetchall()
    db.close()
    return render_template('students/view.html',
        student=student, attendance=attendance, results=results,
        invoices=invoices, parents=parents, incidents=incidents)

@bp.route('/<int:id>/edit', methods=['GET','POST'])
@login_required
def edit(id):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id=?", (id,)).fetchone()
    if request.method == 'POST':
        f = request.form
        db.execute("""
            UPDATE students SET full_name=?,gender=?,dob=?,class_id=?,stream_id=?,
            nemis_no=?,medical_notes=?,address=? WHERE id=?
        """, (f['full_name'], f['gender'], f.get('dob'), f.get('class_id') or None,
              f.get('stream_id') or None, f.get('nemis_no'), f.get('medical_notes'),
              f.get('address'), id))
        db.commit()
        flash('Student record updated.', 'success')
        db.close()
        return redirect(url_for('students.view', id=id))
    classes = db.execute("SELECT * FROM classes ORDER BY level").fetchall()
    streams = db.execute("SELECT * FROM streams WHERE class_id=?", (student['class_id'],)).fetchall()
    db.close()
    return render_template('students/edit.html', student=student, classes=classes, streams=streams)

@bp.route('/<int:id>/deactivate', methods=['POST'])
@login_required
def deactivate(id):
    db = get_db()
    db.execute("UPDATE students SET is_active=0 WHERE id=?", (id,))
    db.commit()
    db.close()
    flash('Student deactivated.', 'info')
    return redirect(url_for('students.index'))

@bp.route('/api/streams/<int:class_id>')
@login_required
def api_streams(class_id):
    from flask import jsonify
    db = get_db()
    streams = db.execute("SELECT * FROM streams WHERE class_id=?", (class_id,)).fetchall()
    db.close()
    return jsonify([dict(s) for s in streams])
