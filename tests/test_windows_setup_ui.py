"""Exercise the user's optional-password-strength policy and setup interactions."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QLineEdit
from src.ui.first_run_setup import FirstRunSetup


class WindowsSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_usernames_are_explicit_above_the_passwords(self):
        dialog = FirstRunSetup()
        try:
            captions = {label.text() for label in dialog.findChildren(QLabel)}
            for username in ("admin", "hr_officer"):
                self.assertIn(f"Sign-in username: {username}", captions)
                self.assertIn(f"Password for {username}", captions)
        finally:
            dialog.close()

    def test_short_passwords_are_accepted(self):
        dialog = FirstRunSetup()
        try:
            for field, text in zip(dialog.fields, ("admin123", "admin123", "hr123", "hr123")):
                field.setText(text)
            dialog.create_button.click()
            self.assertEqual(dialog.result(), QDialog.Accepted)
            self.assertEqual(dialog.passwords(), ("admin123", "hr123"))
        finally:
            dialog.close()

    def test_no_length_complexity_or_distinctness_requirement(self):
        dialog = FirstRunSetup()
        try:
            for field in dialog.fields:
                field.setText("a")
            dialog.create_button.click()
            self.assertEqual(dialog.result(), QDialog.Accepted)
        finally:
            dialog.close()

    def test_empty_and_mismatched_confirmations_stay_on_screen(self):
        dialog = FirstRunSetup()
        try:
            dialog.create_button.click()
            self.assertNotEqual(dialog.result(), QDialog.Accepted)
            self.assertIn("Enter a password", dialog.feedback.text())
            for field, text in zip(dialog.fields, ("admin123", "different", "hr123", "hr123")):
                field.setText(text)
            dialog.create_button.click()
            self.assertNotEqual(dialog.result(), QDialog.Accepted)
            self.assertIn("do not match", dialog.feedback.text())
        finally:
            dialog.close()

    def test_password_visibility_and_cancel(self):
        dialog = FirstRunSetup()
        try:
            self.assertTrue(all(field.echoMode() == QLineEdit.Password for field in dialog.fields))
            dialog.show_passwords.setChecked(True)
            self.assertTrue(all(field.echoMode() == QLineEdit.Normal for field in dialog.fields))
            dialog.show_passwords.setChecked(False)
            self.assertTrue(all(field.echoMode() == QLineEdit.Password for field in dialog.fields))
            dialog.cancel_button.click()
            self.assertEqual(dialog.result(), QDialog.Rejected)
        finally:
            dialog.close()
