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
    students = db.execute("SELECT id,full_name,admission_no FROM students WHERE is_active=1 ORDER BY full_name").fetchall()
    db.close()
    return render_template('library/index.html', books=books, borrowings=[], overdue=[], students=students)

@bp.route('/books/add', methods=['POST'])
@login_required
def add_book():
    db = get_db()
    f = request.form
    copies = int(f.get('copies', 1))
    db.execute("INSERT INTO library_books(title,author,isbn,category,copies_total,copies_available) VALUES(?,?,?,?,?,?)",
               (f['title'], f.get('author'), f.get('isbn'), f.get('category'), copies, copies))
    db.commit()
    db.close()
    flash('Book added to library.', 'success')
    return redirect(url_for('library.index'))
