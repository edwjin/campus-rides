from flask import (Blueprint, flash, g, redirect, render_template,
                   request, url_for)
from auth import login_required
from db import get_db

bp = Blueprint('trips', __name__)


@bp.route('/trips/new', methods=('GET', 'POST'))
@login_required
def new():
    if request.method == 'POST':
        origin = request.form['origin'].strip()
        destination = request.form['destination'].strip()
        # datetime-local input gives 'YYYY-MM-DDTHH:MM'
        # ISO sorts correctly in SQLite so I just stored as is
        depart_at = request.form['depart_at']
        error = None
        try:
            seats = int(request.form['seats'])
            price = float(request.form.get('price') or 0)
        except ValueError:
            error = 'Seats and price must be numbers.'
        else:
            if not (origin and destination and depart_at):
                error = 'All fields are required.'
            elif seats < 1:
                error = 'Seats must be at least 1.'
        if error is None:
            db = get_db()
            db.execute(
                'INSERT INTO trips (driver_id, origin, destination, depart_at,'
                ' seats_total, seats_available, price)'
                ' VALUES (?, ?, ?, ?, ?, ?, ?)',
                (g.user['id'], origin, destination, depart_at,
                 seats, seats, price))  # a new trip so all seats are available
            db.commit()
            return redirect(url_for('index'))
        flash(error)
    return render_template('trips/new.html')