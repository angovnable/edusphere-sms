from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required
import datetime

bp = Blueprint('library', __name__, url_prefix='/library')

@bp.route('/')
@login_required
def index():
    db = get_db()
    books = db.execute("SELECT * FROM library_books ORDER BY title").fetchall()
    borrowings = db.execute("""
        SELECT b.*, lb.title, s.full_name, s.admission_no
        FROM book_borrowings b
        JOIN library_books lb ON b.book_id=lb.id
        JOIN students s ON b.student_id=s.id
        WHERE b.status='borrowed'
        ORDER BY b.due_date
    """).fetchall()
    overdue = [b for b in borrowings if b['due_date'] < datetime.date.today().isoformat()]
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('library/index.html', books=books, borrowings=borrowings, overdue=overdue, students=students)

@bp.route('/books/add', methods=['POST'])
@login_required
def add_book():
    db = get_db()
    f = request.form
    copies = int(f.get('copies', 1))
    db.execute("INSERT OR IGNORE INTO library_books(title,author,isbn,category,copies,available) VALUES(?,?,?,?,?,?)",
               (f['title'], f.get('author'), f.get('isbn'), f.get('category'), copies, copies))
    db.commit()
    db.close()
    flash('Book added to library.', 'success')
    return redirect(url_for('library.index'))

@bp.route('/borrow', methods=['POST'])
@login_required
def borrow():
    db = get_db()
    f = request.form
    book = db.execute("SELECT * FROM library_books WHERE id=?", (f['book_id'],)).fetchone()
    if not book or book['available'] < 1:
        flash('Book not available for borrowing.', 'danger')
        return redirect(url_for('library.index'))
    due = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
    db.execute("INSERT INTO book_borrowings(book_id,student_id,due_date) VALUES(?,?,?)",
               (f['book_id'], f['student_id'], due))
    db.execute("UPDATE library_books SET available=available-1 WHERE id=?", (f['book_id'],))
    db.commit()
    db.close()
    flash('Book borrowed. Due in 14 days.', 'success')
    return redirect(url_for('library.index'))

@bp.route('/return/<int:id>', methods=['POST'])
@login_required
def return_book(id):
    db = get_db()
    borrowing = db.execute("SELECT * FROM book_borrowings WHERE id=?", (id,)).fetchone()
    if borrowing:
        today = datetime.date.today().isoformat()
        fine = 0
        if today > borrowing['due_date']:
            days = (datetime.date.today() - datetime.date.fromisoformat(borrowing['due_date'])).days
            fine = days * 5  # KES 5 per day
        db.execute("UPDATE book_borrowings SET return_date=?,status='returned',fine=? WHERE id=?",
                   (today, fine, id))
        db.execute("UPDATE library_books SET available=available+1 WHERE id=?", (borrowing['book_id'],))
        db.commit()
        msg = f'Book returned. Fine: KES {fine}' if fine else 'Book returned successfully.'
        flash(msg, 'success' if not fine else 'warning')
    db.close()
    return redirect(url_for('library.index'))
