import functools
import sqlite3
from flask import (Blueprint, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db

bp = Blueprint('auth', __name__)

@bp.route('/signup', methods=('GET', 'POST'))
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        db = get_db()
        error = None
        if not (name and email and phone and password):
            error = 'All fields are required.'
        if error is None:
            try:
                cur = db.execute(
                    'INSERT INTO users (name, email, phone, password_hash)'
                    ' VALUES (?, ?, ?, ?)',
                    (name, email, phone, generate_password_hash(password)))
                db.commit()
            except sqlite3.IntegrityError:
                error = f'{email} is already registered.'
            else:
                session.clear()
                session['user_id'] = cur.lastrowid
                return redirect(url_for('trips.index'))
        flash(error)
    return render_template('auth/signup.html')

@bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = get_db().execute(
            'SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        error = None
        if user is None or not check_password_hash(user['password_hash'], password):
            error = 'Incorrect email or password.'
        if error is None:
            session.clear()
            session['user_id'] = user['id']
            return redirect(url_for('trips.index'))
        flash(error)
    return render_template('auth/login.html')

@bp.get('/logout')
def logout():
    session.clear()
    return redirect(url_for('trips.index'))

@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = get_db().execute(
            'SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()

def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped

