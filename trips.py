from flask import (Blueprint, flash, g, redirect, render_template,
                   request, url_for)
from auth import login_required
from db import get_db
from datetime import datetime, timedelta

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
            weeks = int(request.form.get('repeat_weeks') or 1)
        except ValueError:
            error = 'Seats, price, and repeat must be numbers.'
        else:
            if not (origin and destination and depart_at):
                error = 'All fields are required.'
            elif seats < 1:
                error = 'Seats must be at least 1.'
            elif not (1 <= weeks <= 16):
                error = 'Repeat must be between 1 and 16 weeks.'
        if error is None:
            db = get_db()
            # parse the iso text, add a week at a time, store back as iso text
            start = datetime.fromisoformat(depart_at)
            for i in range(weeks):
                when = (start + timedelta(weeks=i)).isoformat(timespec='minutes')
                db.execute(
                    'INSERT INTO trips (driver_id, origin, destination, depart_at,'
                    ' seats_total, seats_available, price)'
                    ' VALUES (?, ?, ?, ?, ?, ?, ?)',
                    (g.user['id'], origin, destination, when,
                     seats, seats, price))  # a new trip so all seats are available
            # one commit for the whole loop so all n trips save or none do
            db.commit()
            return redirect(url_for('trips.index'))
        flash(error)
    return render_template('trips/new.html')

@bp.get('/')
def index():
    destination = request.args.get('destination', '').strip()
    date = request.args.get('date', '')
    query = ('SELECT trips.*, users.name AS driver_name'
             ' FROM trips JOIN users ON trips.driver_id = users.id'
             ' WHERE status = ?')
    params = ['active']
    # each filter adds one ? to the query and one value to params, in the same order
    # values go in as data, never into the sql text, so no sql injection
    if destination:
        query += ' AND destination LIKE ?' # LIKE means substring match, case-insensitive
        params.append(f'%{destination}%') # this f string is safe because it builds a value and not sql text
    if date:
        query += ' AND date(depart_at) = ?'  # compare just the calendar day
        params.append(date)
    query += ' ORDER BY depart_at'
    trips = get_db().execute(query, params).fetchall()
    return render_template('index.html', trips=trips,
                           destination=destination, date=date)

@bp.get('/my-trips')
@login_required
def my_trips():
    db = get_db()
    driving = db.execute(
        'SELECT * FROM trips WHERE driver_id = ? ORDER BY depart_at',
        (g.user['id'],)).fetchall()
    reqs = db.execute(
        'SELECT ride_requests.*, users.name AS rider_name,'
        ' users.email AS rider_email, users.phone AS rider_phone'
        ' FROM ride_requests JOIN trips ON ride_requests.trip_id = trips.id'
        ' JOIN users ON ride_requests.rider_id = users.id'
        ' WHERE trips.driver_id = ?', (g.user['id'],)).fetchall()
    # one query for all requests on my trips, grouped by trip in python instead of new query per trip
    reqs_by_trip = {}
    for r in reqs:
        reqs_by_trip.setdefault(r['trip_id'], []).append(r)
    riding = db.execute(
        'SELECT ride_requests.*, trips.origin, trips.destination, trips.depart_at,'
        ' users.name AS driver_name, users.email AS driver_email, users.phone AS driver_phone'
        ' FROM ride_requests JOIN trips ON ride_requests.trip_id = trips.id'
        ' JOIN users ON trips.driver_id = users.id'
        ' WHERE ride_requests.rider_id = ?', (g.user['id'],)).fetchall()
    return render_template('my_trips.html', driving=driving,
                           reqs_by_trip=reqs_by_trip, riding=riding)

@bp.post('/trips/<int:trip_id>/cancel')
@login_required
def cancel(trip_id):
    db = get_db()
    trip = db.execute('SELECT * FROM trips WHERE id = ?', (trip_id,)).fetchone()
    if trip is None or trip['driver_id'] != g.user['id']:
        flash('Only the trip driver can cancel this trip.')
        return redirect(url_for('trips.my_trips'))
    with db:
        db.execute("UPDATE trips SET status = 'cancelled' WHERE id = ?",
                   (trip_id,))
        # all live requests get cancelled when the trip gets cancelled
        db.execute(
            "UPDATE ride_requests SET status = 'cancelled' "
            "WHERE trip_id = ? AND status IN ('pending', 'accepted')",
            (trip_id,))
    flash('Trip cancelled.')
    return redirect(url_for('trips.my_trips'))