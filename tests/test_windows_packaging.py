"""The installed launcher must never initialize or overwrite the source database."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.database import connection as db


class WindowsDataPathTests(unittest.TestCase):
    def test_installed_database_is_writable_and_preserved_on_reconfigure(self):
        spec = importlib.util.spec_from_file_location(
            "windows_launcher", Path(__file__).resolve().parents[1] / "packaging/windows_launcher.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        original = db.engine, db.SessionLocal, db.DB_PATH, db.DB_URL
        try:
            with tempfile.TemporaryDirectory() as profile, patch.dict(os.environ, LOCALAPPDATA=profile):
                expected = Path(profile) / "MyHR/myhr.db"
                launcher.initialize_database(expected, "admin123", "hr123")
                self.assertEqual(Path(db.DB_PATH), expected)
                db.init_db()
                self.assertIsNone(db.verify_login("admin", "incorrect-password"))
                self.assertIsNotNone(db.verify_login("admin", "admin123"))
                self.assertIsNotNone(db.verify_login("hr_officer", "hr123"))
                db.engine.dispose()
                before = expected.read_bytes()
                launcher.configure_database(expected)
                self.assertEqual(expected.read_bytes(), before)
                with self.assertRaises(FileExistsError):
                    launcher.initialize_database(expected, "replacement-admin-password", "replacement-officer-password")
                self.assertEqual(expected.read_bytes(), before)
                db.engine.dispose()
        finally:
            db.engine, db.SessionLocal, db.DB_PATH, db.DB_URL = original
