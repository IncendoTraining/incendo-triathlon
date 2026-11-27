import os
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask

import db
import auth
import main


def create_app():
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
    )

    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)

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
