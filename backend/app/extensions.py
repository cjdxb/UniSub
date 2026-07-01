"""Flask extensions initialization."""
from flask_session import Session
from sqlalchemy import create_engine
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

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_session.remove()
