"""Auth utilities - session management, decorators, password hashing."""
import hashlib, functools
from flask import session, redirect, url_for, flash, request, g
from .database import get_db

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(password, hashed):
    return hash_password(password) == hashed

def login_user(user_id):
    session['user_id'] = user_id
    session.permanent = True
    db = get_db()
    db.execute("UPDATE users SET last_login=datetime('now') WHERE id=?", (user_id,))
    db.commit()
    db.close()

def logout_user():
    session.pop('user_id', None)

def get_current_user():
    if 'user_id' not in session:
        return None
    db = get_db()
    user = db.execute("""
        SELECT u.*, r.name as role_name 
        FROM users u JOIN roles r ON u.role_id=r.id 
        WHERE u.id=? AND u.is_active=1
    """, (session['user_id'],)).fetchone()
    db.close()
    return user

def login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        g.user = user
        return f(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return redirect(url_for('auth.login'))
            if user['role_name'] not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('dashboard.index'))
            g.user = user
            return f(*args, **kwargs)
        return wrapper
    return decorator

def inject_user():
    return dict(current_user=get_current_user())
"""Auth utilities - session management, decorators, password hashing."""
import hashlib, functools
from flask import session, redirect, url_for, flash, request, g
from .database import get_db

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(password, hashed):
    return hash_password(password) == hashed

def login_user(user_id):
    session['user_id'] = user_id
    session.permanent = True
    db = get_db()
    db.execute("UPDATE users SET last_login=datetime('now') WHERE id=?", (user_id,))
    db.commit()
    db.close()

def logout_user():
    session.pop('user_id', None)

def get_current_user():
    if 'user_id' not in session:
        return None
    db = get_db()
    user = db.execute("""
        SELECT u.*, r.name as role_name 
        FROM users u JOIN roles r ON u.role_id=r.id 
        WHERE u.id=? AND u.is_active=1
    """, (session['user_id'],)).fetchone()
    db.close()
    return user

def login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        g.user = user
        return f(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return redirect(url_for('auth.login'))
            if user['role_name'] not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('dashboard.index'))
            g.user = user
            return f(*args, **kwargs)
        return wrapper
    return decorator

def inject_user():
    return dict(current_user=get_current_user())
