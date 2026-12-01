"""Protected one-time production catalogue bootstrap function."""
import hmac
import os
from flask import Flask, jsonify, request

app = Flask(__name__)

@app.route("/api/internal/bootstrap-catalog", methods=["GET", "POST"])
@app.route("/", methods=["GET", "POST"])
def bootstrap_catalog():
    if request.method == "GET":
        if os.environ.get("CATALOG_BOOTSTRAP_ON_GET") != "1":
            return jsonify({"error": "Unauthorized"}), 403
    else:
        expected = os.environ.get("CATALOG_BOOTSTRAP_TOKEN", "")
        supplied = request.headers.get("X-Yatra-Bootstrap", "") or request.form.get("token", "")
        if not expected or not hmac.compare_digest(supplied, expected):
            return jsonify({"error": "Unauthorized"}), 403

    try:
        from app import app as yatra_app, LocalBus, PrivateOperator
        from api.index import initialize_database
        with yatra_app.app_context():
            if not initialize_database():
                raise RuntimeError("Database initialization failed")
            return jsonify({
                "ok": True,
                "government_services": LocalBus.query.count(),
                "private_services": PrivateOperator.query.count(),
            })
    except Exception:
        app.logger.exception("Production catalogue bootstrap failed")
        return jsonify({"error": "Catalogue bootstrap failed"}), 500
