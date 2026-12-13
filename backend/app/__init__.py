import os
import sqlite3

from flask import Flask
from flask_cors import CORS
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .extensions import db, jwt
from .utils.helpers import ApiError, fail


@event.listens_for(Engine, "connect")
def _sqlite_fk(dbapi_con, _):
    if isinstance(dbapi_con, sqlite3.Connection):
        cur = dbapi_con.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)
    os.makedirs(os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance"), exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from . import models

    @jwt.token_in_blocklist_loader
    def _revoked(_header, payload):
        return models.RevokedToken.query.filter_by(jti=payload["jti"]).first() is not None

    @jwt.expired_token_loader
    def _expired(_h, _p):
        return fail("Session expired. Please log in again.", 401)

    @jwt.invalid_token_loader
    def _invalid(_reason):
        return fail("Invalid token", 401)

    @jwt.unauthorized_loader
    def _missing(_reason):
        return fail("Authentication required", 401)

    @jwt.revoked_token_loader
    def _revoked_msg(_h, _p):
        return fail("Token has been revoked. Please log in again.", 401)

    from .routes import (academic_routes, attendance_routes, auth_routes, face_routes, misc_routes, report_routes,
                         users_routes)
    for m in (auth_routes, academic_routes, users_routes, attendance_routes, face_routes, misc_routes, report_routes):
        app.register_blueprint(m.bp)

    @app.errorhandler(ApiError)
    def _api_error(e):
        db.session.rollback()
        return fail(e.message, e.status, e.errors)

    @app.errorhandler(404)
    def _404(_e):
        return fail("Resource not found", 404)

    @app.errorhandler(405)
    def _405(_e):
        return fail("Method not allowed", 405)

    @app.errorhandler(413)
    def _413(_e):
        return fail("Request too large", 413)

    @app.errorhandler(Exception)
    def _500(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            return fail(e.description, e.code)
        db.session.rollback()
        app.logger.exception("Unhandled error")      # stack trace stays in server log only
        return fail("Internal server error", 500)

    @app.get("/api/health")
    def health():
        return {"success": True, "status": "ok"}

    with app.app_context():
        db.create_all()

    from .cli import register_cli
    register_cli(app)
    return app
