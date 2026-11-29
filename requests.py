import sqlite3
from flask import Blueprint, flash, g, redirect, url_for
from auth import login_required
from db import get_db

bp = Blueprint('requests', __name__)


@bp.post('/trips/<int:trip_id>/request')
@login_required
def request_seat(trip_id):
    db = get_db()
    trip = db.execute('SELECT * FROM trips WHERE id = ?', (trip_id,)).fetchone()
    error = None
    if trip is None or trip['status'] != 'active':
        error = 'That trip is not available.'
    elif trip['driver_id'] == g.user['id']:
        error = 'You cannot request a seat on your own trip.'
    elif trip['seats_available'] <= 0:
        error = 'No seats left on this trip.'
    if error is None:
        try:
            db.execute(
                'INSERT INTO ride_requests (trip_id, rider_id) VALUES (?, ?)',
                (trip_id, g.user['id']))
            db.commit()
        except sqlite3.IntegrityError:
            # the unique(trip_id, rider_id) constraint throws on a dupe
            # catching it here is better than pre checking as it covers fast clicks 
            error = 'You already requested a seat on this trip.'
    if error:
        flash(error)
    return redirect(url_for('trips.index'))