import os
from flask import Flask, g

from app.database import get_connection, init_db


def create_app(db_path=None):
    app = Flask(__name__)

    db_path = db_path or os.environ.get("DB_PATH", "library.db")
    init_db(db_path)
    app.config["DB_PATH"] = db_path

    def get_conn():
        if "db_conn" not in g:
            g.db_conn = get_connection(db_path)
        return g.db_conn

    @app.teardown_appcontext
    def close_conn(exception=None):
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()

    app.config["get_conn"] = get_conn

    from app.routes import bp
    app.register_blueprint(bp)

    return app
