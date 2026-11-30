# Campus Rides

A ride-sharing board for college students who travel between campus, nearby cities, and home.

## Project Goal
College students who have to travel regionally, between cities, and home don't have many good options that balance cost, travel time, and schedules (I've taken 6 greyhounds so far this semester). Many students drive the same routes with empty seats in their car. There isn't a good way for drivers and riders to find each other, so the seats are unused. Campus rides lets students post and join rides in one place.

## How to Run
Requires python3.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app.py init-db
./run.sh
```

Then open http://127.0.0.1:5000, sign up, and post a trip. `./run.sh` activates the venv and starts the flask dev server in debug mode. To reset the database, delete `instance/rides.db` and run `flask --app app.py init-db` again.

## Video Walkthrough
https://youtu.be/mSJSfQjMXgk

## Features
- Sign up and log in (hashed passwords, session cookies)
- Drivers post trips with origin, destination, departure time, seats, and price
- Riders browse trips, filter by destination and date, and request a seat
- Drivers accept or decline requests, and seat counts update automatically
- Contact info is revealed only after a request is accepted
- A "My Trips" page for both riders and drivers
- Drivers can cancel a trip (its requests get cancelled too), riders can cancel their own request
- Recurring weekly trips (part 3 schedule feature): post once, repeat the trip for up to 16 weeks in one transaction

Not included (out of scope on purpose):
- Payments
- In-app chat
- Maps and live tracking

## Project Structure
The app follows the official flask tutorial patterns: an app factory in `app.py`, one blueprint per feature (`auth.py`, `trips.py`, `requests.py`), and one database connection per request in `db.py`. Plain SQL with `sqlite3`, no ORM. The schema in `schema.sql` puts the important rules in the database itself: unique emails, no negative seats, one request per rider per trip.

## Future Plans
Items from "Schedule" in my matrix:
- Email notifications
- Ratings and reviews

## Tech Stack
- Language: Python3
- Backend: Flask
- Frontend: HTML, Jinja2 Templates
- Database: SQLite
- Scripting: Bash (run.sh)

## Planning docs found in docs folder
docs/Eisenhower Matrix.pdf
docs/architecture.drawio.png

## References
- App skeleton (app factory, blueprints, db connection per request, auth flow) follows the official Flask tutorial: https://flask.palletsprojects.com/en/stable/tutorial/
- Schema design and the feature logic on top (seat transactions, contact reveal, cancelling, recurring trips) are my own.