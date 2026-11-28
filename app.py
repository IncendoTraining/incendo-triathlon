import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask

import db
import auth
import main
import payments_routes
from main import _youtube_embed_url, _discipline_icon, _session_steps


def create_app():
    # Ensures notifications.py's "email not configured yet" / "email failed
    # to send" log lines (and anything else logged via the standard logging
    # module) actually surface in Render's log viewer, rather than silently
    # going nowhere without an explicit logging config.
    logging.basicConfig(level=logging.INFO)

    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
    )

    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(payments_routes.bp)
    app.jinja_env.filters["youtube_embed"] = _youtube_embed_url
    app.jinja_env.filters["discipline_icon"] = _discipline_icon
    app.jinja_env.filters["session_steps"] = _session_steps

    @app.context_processor
    def inject_now_year():
        return {"now_year": datetime.now(timezone.utc).year}

    @app.cli.command("init-db")
    def init_db_command():
        """Create tables from schema.sql."""
        db.init_db()
        print("Initialized the database.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
