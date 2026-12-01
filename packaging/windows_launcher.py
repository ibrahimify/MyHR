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
                SystemUser(organization_id=1, username="admin", password_hash=connection._hash(admin_password), role="admin", full_name="System Administrator"),
                SystemUser(organization_id=1, username="hr_officer", password_hash=connection._hash(officer_password), role="hr_officer", full_name="HR Officer"),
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
            if not session.query(SystemUser).filter_by(organization_id=1, username=username).first():
                session.add(SystemUser(organization_id=1, username=username, role=role,
                                       full_name=name, is_active=False,
                                       password_hash=connection._hash(secrets.token_urlsafe(32))))
        session.flush()
        original_seed(session)

    connection._seed_defaults = safe_seed


def prompt_passwords():
    from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox

    global _application
    _application = QApplication.instance() or QApplication(sys.argv)
    dialog = QDialog()
    dialog.setWindowTitle("MyHR first-time setup")
    layout = QFormLayout(dialog)
    layout.addRow(QLabel("Choose passwords for the admin and HR officer accounts."))
    fields = []
    for label in ("Admin password", "Confirm admin password", "HR officer password", "Confirm HR officer password"):
        field = QLineEdit()
        field.setEchoMode(QLineEdit.Password)
        layout.addRow(label, field)
        fields.append(field)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    layout.addRow(buttons)

    def accept():
        values = [field.text() for field in fields]
        if values[0] != values[1] or values[2] != values[3] or min(len(values[0]), len(values[2])) < 12 or values[0] == values[2]:
            QMessageBox.warning(dialog, "Check passwords", "Use different passwords of at least 12 characters and confirm each password.")
            return
        dialog.accept()

    buttons.accepted.connect(accept)
    buttons.rejected.connect(dialog.reject)
    if dialog.exec() != QDialog.Accepted:
        return None
    return fields[0].text(), fields[2].text()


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
