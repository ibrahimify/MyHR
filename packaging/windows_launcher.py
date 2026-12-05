"""Entry point for the installed Windows application."""

import multiprocessing
import os
import secrets
import sys
import tempfile
from pathlib import Path

_application = None


def configure_database(path):
    """Bind the desktop's shared database module before importing any UI."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.database import connection

    connection.engine.dispose()
    connection.DB_PATH = str(path)
    connection.DB_URL = f"sqlite:///{path.as_posix()}"
    connection.engine = create_engine(connection.DB_URL, echo=False)
    connection.SessionLocal = sessionmaker(bind=connection.engine)
    return connection


def initialize_database(path, admin_password, officer_password):
    """Create a complete database atomically without writing seed passwords."""
    from src.database.models import SystemUser

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".myhr-init-", suffix=".db", dir=path.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    connection = configure_database(temporary)
    try:
        connection.Base.metadata.create_all(connection.engine)
        connection._migrate_schema()
        with connection.SessionLocal() as session:
            session.add_all([
                SystemUser(username="admin", password_hash=connection._hash(admin_password), role="admin", full_name="System Administrator"),
                SystemUser(username="hr_officer", password_hash=connection._hash(officer_password), role="hr_officer", full_name="HR Officer"),
            ])
            session.flush()
            connection._seed_defaults(session)
        connection.engine.dispose()
        # A hard link is atomic and never replaces an existing user's database.
        os.link(temporary, path)
    finally:
        connection.engine.dispose()
        temporary.unlink(missing_ok=True)
    configure_database(path)


def protect_missing_seed_accounts(connection):
    """Never recreate a removed or renamed built-in account with a known password."""
    from src.database.models import SystemUser

    original_seed = connection._seed_defaults

    def safe_seed(session):
        for username, role, name in (
            ("admin", "admin", "System Administrator"),
            ("hr_officer", "hr_officer", "HR Officer"),
        ):
            if not session.query(SystemUser).filter_by(username=username).first():
                session.add(SystemUser(username=username, role=role,
                                       full_name=name, is_active=False,
                                       password_hash=connection._hash(secrets.token_urlsafe(32))))
        session.flush()
        original_seed(session)

    connection._seed_defaults = safe_seed


def prompt_passwords():
    from PySide6.QtWidgets import QApplication, QDialog
    from src.ui.first_run_setup import FirstRunSetup

    global _application
    _application = QApplication.instance() or QApplication(sys.argv)
    dialog = FirstRunSetup()
    if dialog.exec() != QDialog.Accepted:
        return None
    return dialog.passwords()


def main():
    data_dir = Path(os.environ["LOCALAPPDATA"]) / "MyHR"
    db_path = data_dir / "myhr.db"
    if not db_path.exists():
        passwords = prompt_passwords()
        if passwords is None:
            return
        try:
            initialize_database(db_path, *passwords)
        except FileExistsError:
            # Another launch initialized the database first; never replace it.
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(None, "MyHR setup", "Another MyHR window completed setup first. Sign in with the passwords chosen there.")
            configure_database(db_path)
    else:
        configure_database(db_path)
    from src.database import connection
    protect_missing_seed_accounts(connection)
    from main import main as launch
    launch()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
