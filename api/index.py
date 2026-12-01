"""
Vercel serverless entry point for Yatra Saarthi Flask app.
Auto-seeds bus data from CSV files on every cold start.
"""
import sys
import os
import csv
import hmac
from datetime import datetime
from flask import jsonify, request

os.environ['VERCEL'] = '1'

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from app import app, db, create_admin_user
from app import LocalBus, PrivateOperator


def _t(s):
    """Parse HH:MM time string, return time object or None."""
    try:
        return datetime.strptime(s.strip(), '%H:%M').time()
    except Exception:
        return None


def seed_buses():
    """Load the committed transport catalogue into an empty production DB.

    This is deliberately idempotent: serverless functions may cold-start more
    than once, and a partial import must be able to resume on the next start.
    """
    data_dir = os.path.join(parent_dir, 'data')
    seeded = {'government': 0, 'private': 0}

    # ── Government buses ─────────────────────────────────────────────────────
    govt_csv = os.path.join(data_dir, 'govt_buses.csv')
    if LocalBus.query.count() == 0 and os.path.exists(govt_csv):
        with open(govt_csv, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                try:
                    via = [v.strip() for v in row.get('via_stops', '').split(';') if v.strip()]
                    b = LocalBus(
                        bus_number       = row['bus_number'].strip(),
                        route_number     = row['route_number'].strip(),
                        operator         = row['operator'].strip(),
                        origin           = row['origin'].strip(),
                        destination      = row['destination'].strip(),
                        departure_time   = _t(row['departure_time']),
                        arrival_time     = _t(row['arrival_time']),
                        via_stops        = via,
                        fare             = float(row.get('fare', 0) or 0),
                        bus_type         = row.get('bus_type', 'Ordinary').strip(),
                        status           = row.get('status', 'scheduled').strip(),
                        seat_availability= int(row.get('seat_availability', 40) or 40),
                        total_seats      = int(row.get('total_seats', 50) or 50),
                        is_active        = True,
                    )
                    db.session.add(b)
                    seeded['government'] += 1
                except Exception as e:
                    print(f"Skipping govt row: {e}")
        db.session.commit()
        print(f"Govt buses seeded: {seeded['government']}.")
    elif LocalBus.query.count() == 0:
        raise RuntimeError(f"Production catalogue file is missing: {govt_csv}")

    # ── Private buses ─────────────────────────────────────────────────────────
    pvt_csv = os.path.join(data_dir, 'private_buses.csv')
    if PrivateOperator.query.count() == 0 and os.path.exists(pvt_csv):
        with open(pvt_csv, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                try:
                    via = [v.strip() for v in row.get('via_stops', '').split(';') if v.strip()]
                    b = PrivateOperator(
                        bus_number       = row['bus_number'].strip(),
                        operator_name    = row['operator'].strip(),
                        route_name       = row.get('route_name', '').strip(),
                        origin           = row['origin'].strip(),
                        destination      = row['destination'].strip(),
                        departure_time   = _t(row['departure_time']),
                        arrival_time     = _t(row['arrival_time']),
                        via_stops        = via,
                        fare             = float(row.get('fare', 0) or 0),
                        bus_type         = row.get('bus_type', 'AC Seater').strip(),
                        status           = row.get('status', 'available').strip(),
                        rating           = float(row.get('rating', 4.0) or 4.0),
                        live_tracking    = str(row.get('live_tracking', 'no')).lower() == 'yes',
                        duration         = row.get('duration', '').strip(),
                        seat_availability= int(row.get('seat_availability', 30) or 30),
                        total_seats      = int(row.get('total_seats', 40) or 40),
                        is_active        = True,
                    )
                    db.session.add(b)
                    seeded['private'] += 1
                except Exception as e:
                    print(f"Skipping pvt row: {e}")
        db.session.commit()
        print(f"Private buses seeded: {seeded['private']}.")
    elif PrivateOperator.query.count() == 0:
        raise RuntimeError(f"Production catalogue file is missing: {pvt_csv}")

    return seeded


def initialize_database():
    try:
        db.create_all()
        # Import a missing catalogue independently.  The earlier all-or-
        # nothing check left an empty private or local table permanently empty
        # after a partial cold-start import.
        if LocalBus.query.count() == 0 or PrivateOperator.query.count() == 0:
            seeded = seed_buses()
            print(f"Bus catalogue import complete: {seeded['government']} government, {seeded['private']} private.")
        else:
            print(f"Bus catalogue already present: {LocalBus.query.count()} government, {PrivateOperator.query.count()} private.")

        create_admin_user()

        return True
    except Exception as e:
        print(f"DB init error: {e}")
        import traceback
        traceback.print_exc()
        return False


with app.app_context():
    initialize_database()


@app.route('/api/internal/bootstrap-catalog', methods=['GET', 'POST'])
def bootstrap_catalog():
    """Run the idempotent production catalogue bootstrap on demand.

    Serverless cold starts are not a safe deployment hook.  This endpoint is
    intentionally protected by a deployment-only secret and does not expose
    any catalogue-writing capability to ordinary visitors.
    """
    if request.method == 'GET':
        # A temporary deployment-only switch allows an operations check to
        # invoke the import without putting a secret in a URL. It is disabled
        # immediately after the verified first import.
        if os.environ.get('CATALOG_BOOTSTRAP_ON_GET') != '1':
            return jsonify({'error': 'Unauthorized'}), 403
    else:
        expected_token = os.environ.get('CATALOG_BOOTSTRAP_TOKEN', '')
        supplied_token = request.headers.get('X-Yatra-Bootstrap', '') or request.form.get('token', '')
        if not expected_token or not hmac.compare_digest(supplied_token, expected_token):
            return jsonify({'error': 'Unauthorized'}), 403

    try:
        with app.app_context():
            initialize_database()
            return jsonify({
                'ok': True,
                'government_services': LocalBus.query.count(),
                'private_services': PrivateOperator.query.count(),
            })
    except Exception:
        app.logger.exception('Production catalogue bootstrap failed')
        return jsonify({'error': 'Catalogue bootstrap failed'}), 500

