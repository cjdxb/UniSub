"""Flask extensions initialization."""
from flask_session import Session
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker


class Base(DeclarativeBase):
    pass


# SQLAlchemy engine and session (initialized in create_app)
engine = None
db_session = None
Session_ext = Session()


def init_db(app):
    """Initialize SQLAlchemy with the Flask app."""
    global engine, db_session
    engine = create_engine(
        app.config["SQLALCHEMY_DATABASE_URI"],
        connect_args={"check_same_thread": False}
        if "sqlite" in app.config["SQLALCHEMY_DATABASE_URI"]
        else {},
    )
    factory = sessionmaker(bind=engine)
    db_session = scoped_session(factory)

    # Import models so SQLAlchemy metadata is populated before table creation
    from app.models import _import_all_models
    _import_all_models()

    Base.metadata.create_all(bind=engine)
    _apply_schema_updates(engine)

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_session.remove()


def _apply_schema_updates(db_engine):
    """Apply the small additive schema changes used by this development app."""
    inspector = inspect(db_engine)
    tables = inspector.get_table_names()
    if "conversions" in tables:
        columns = {column["name"] for column in inspector.get_columns("conversions")}
        if "output_format" not in columns:
            with db_engine.begin() as connection:
                connection.execute(text(
                    "ALTER TABLE conversions "
                    "ADD COLUMN output_format VARCHAR(32) NOT NULL DEFAULT 'clash_meta'"
                ))
        if "last_definition_hash" not in columns:
            with db_engine.begin() as connection:
                connection.execute(text(
                    "ALTER TABLE conversions "
                    "ADD COLUMN last_definition_hash VARCHAR(64)"
                ))

    if "source_subscriptions" in tables:
        columns = {
            column["name"]
            for column in inspector.get_columns("source_subscriptions")
        }
        if "node_cache_ttl_seconds" not in columns:
            with db_engine.begin() as connection:
                connection.execute(text(
                    "ALTER TABLE source_subscriptions "
                    "ADD COLUMN node_cache_ttl_seconds "
                    "INTEGER NOT NULL DEFAULT 86400"
                ))
