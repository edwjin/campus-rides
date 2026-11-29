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

@bp.post('/requests/<int:request_id>/accept')
@login_required
def accept(request_id):
    db = get_db()
    # join so one query gets the request and driver
    req = db.execute(
        'SELECT ride_requests.*, trips.driver_id'
        ' FROM ride_requests JOIN trips ON ride_requests.trip_id = trips.id'
        ' WHERE ride_requests.id = ?', (request_id,)).fetchone()
    error = None
    if req is None:
        error = 'Request not found.'
    elif req['driver_id'] != g.user['id']:
        # checks for permission to accept a request
        error = 'Only the trip driver can accept requests.'
    elif req['status'] != 'pending':
        error = 'This request was already handled.'
    if error:
        flash(error)
        return redirect(url_for('trips.my_trips'))
    # both updates happen or neither does, an error in one would leave disagreeing counts
    with db:
        # the seats check lives inside the update itself (synchronization from cs180)
        cur = db.execute(
            'UPDATE trips SET seats_available = seats_available - 1'
            ' WHERE id = ? AND seats_available > 0', (req['trip_id'],))
        if cur.rowcount == 0:
            flash('No seats left.')
            return redirect(url_for('trips.my_trips'))
        db.execute(
            "UPDATE ride_requests SET status = 'accepted' WHERE id = ?",
            (request_id,))
    flash('Request accepted.')
    return redirect(url_for('trips.my_trips'))

@bp.post('/requests/<int:request_id>/decline')
@login_required
def decline(request_id):
    db = get_db()
    req = db.execute(
        'SELECT ride_requests.*, trips.driver_id'
        ' FROM ride_requests JOIN trips ON ride_requests.trip_id = trips.id'
        ' WHERE ride_requests.id = ?', (request_id,)).fetchone()
    error = None
    if req is None:
        error = 'Request not found.'
    elif req['driver_id'] != g.user['id']:
        error = 'Only the trip driver can decline requests.'
    elif req['status'] != 'pending':
        error = 'This request was already handled.'
    if error:
        flash(error)
    else:
        db.execute(
            "UPDATE ride_requests SET status = 'declined' WHERE id = ?",
            (request_id,))
        db.commit()
    return redirect(url_for('trips.my_trips'))

@bp.post('/requests/<int:request_id>/cancel')
@login_required
def cancel(request_id):
    db = get_db()
    req = db.execute('SELECT * FROM ride_requests WHERE id = ?',
                     (request_id,)).fetchone()
    error = None
    if req is None:
        error = 'Request not found.'
    elif req['rider_id'] != g.user['id']:
        error = 'Only the rider can cancel this request.'
    elif req['status'] not in ('pending', 'accepted'):
        error = 'This request can no longer be cancelled.'
    if error:
        flash(error)
        return redirect(url_for('trips.my_trips'))
    with db:
        # an accepted request held a seat so give it back. pending never took one
        if req['status'] == 'accepted':
            db.execute(
                'UPDATE trips SET seats_available = seats_available + 1'
                ' WHERE id = ?', (req['trip_id'],))
        db.execute(
            "UPDATE ride_requests SET status = 'cancelled' WHERE id = ?",
            (request_id,))
    flash('Request cancelled.')
    return redirect(url_for('trips.my_trips'))