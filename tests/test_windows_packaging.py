"""Exercise the installed launcher's first-run database safety in isolation."""

import subprocess
import sys
from pathlib import Path


def test_installed_database_initialization_is_atomic_and_uses_chosen_passwords(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = r'''
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("windows_launcher", "packaging/windows_launcher.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)
path = Path(sys.argv[1]) / "profile" / "myhr.db"
launcher.initialize_database(path, "synthetic-admin-password", "synthetic-officer-password")
from src.database import connection
assert connection.verify_login("admin", "synthetic-admin-password")
assert connection.verify_login("hr_officer", "synthetic-officer-password")
assert not connection.verify_login("admin", "admin123")
assert not connection.verify_login("hr_officer", "hr123")
connection.init_db()
assert connection.verify_login("admin", "synthetic-admin-password")
try:
    launcher.initialize_database(path, "another-admin-password", "another-officer-password")
except FileExistsError:
    pass
else:
    raise AssertionError("existing database was overwritten")
launcher.configure_database(path)
assert connection.verify_login("admin", "synthetic-admin-password")
assert not list(path.parent.glob(".myhr-init-*.db"))
from src.database.models import SystemUser
with connection.SessionLocal() as session:
    session.query(SystemUser).filter_by(username="hr_officer").delete()
    session.commit()
launcher.protect_missing_seed_accounts(connection)
connection.init_db()
assert not connection.verify_login("hr_officer", "hr123")
with connection.SessionLocal() as session:
    assert not session.query(SystemUser).filter_by(username="hr_officer").one().is_active
'''
    subprocess.run([sys.executable, '-c', code, str(tmp_path)], cwd=root, check=True)
