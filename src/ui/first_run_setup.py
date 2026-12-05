"""A calm, monochrome first-run screen for the installed desktop.

Intent: help an HR administrator create the two local accounts in one step.
Hierarchy: workspace heading, role cards, then one black primary action.
Palette/depth: white paper, black ink, gray inset fields and quiet borders.
Typography/spacing: Segoe UI, 28/16/13px hierarchy, an 8px spacing rhythm.
"""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QVBoxLayout,
)

from src.ui.icons import app_window_icon


class FirstRunSetup(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MyHR first-time setup")
        self.setWindowIcon(app_window_icon())
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setMinimumWidth(680)
        self.setStyleSheet("""
            QDialog { background: #ffffff; }
            QWidget { font-family: 'Segoe UI'; font-size: 13px; color: #141414; }
            QLabel { background: transparent; }
            QLabel#Heading { font-size: 28px; font-weight: 600; }
            QLabel#Brand { font-size: 18px; font-weight: 600; }
            QLabel#Muted, QLabel#Guidance { color: #646464; }
            QLabel#Role { font-size: 16px; font-weight: 600; }
            QLabel#Account { color: #141414; font-size: 14px; font-weight: 600;
                             background: #ffffff; border: 1px solid #e0e0e0;
                             border-radius: 6px; padding: 6px 10px; }
            QFrame#RoleCard { background: #fafafa; border: 1px solid #e5e5e5; border-radius: 16px; }
            QLineEdit { background: #f0f0f0; border: 1px solid transparent; border-radius: 8px;
                        padding: 10px 12px; selection-background-color: #222222; }
            QLineEdit:hover { border-color: #c9c9c9; }
            QLineEdit:focus { background: #ffffff; border: 1px solid #222222; }
            QCheckBox { spacing: 8px; }
            QCheckBox::indicator { width: 18px; height: 18px; }
            QCheckBox::indicator:unchecked { border: 1px solid #b8b8b8; border-radius: 4px; background: #ffffff; }
            QCheckBox::indicator:hover { border: 1px solid #151515; }
            QPushButton { min-height: 40px; padding: 0 20px; border-radius: 8px;
                          background: #ffffff; border: 1px solid #dedede; font-weight: 600; }
            QPushButton:hover { background: #f1f1f1; }
            QPushButton:pressed { background: #e6e6e6; }
            QPushButton:focus { border: 2px solid #777777; }
            QPushButton#Primary { background: #151515; color: #ffffff; border: 1px solid #151515; }
            QPushButton#Primary:hover { background: #353535; }
            QPushButton#Primary:pressed { background: #000000; }
            QLabel#Feedback { color: #444444; }
        """ + "QCheckBox::indicator:checked { image: url('" +
            (Path(__file__).parent / "assets/setup-check.svg").as_posix() + "'); }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)
        brand = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(app_window_icon().pixmap(40, 40))
        brand.addWidget(mark)
        name = QLabel("MyHR")
        name.setObjectName("Brand")
        brand.addWidget(name)
        brand.addStretch()
        local = QLabel("LOCAL WORKSPACE")
        local.setObjectName("Muted")
        brand.addWidget(local)
        layout.addLayout(brand)
        heading = QLabel("Set up your workspace")
        heading.setObjectName("Heading")
        layout.addWidget(heading)
        intro = QLabel("Choose passwords for the two accounts you will use to sign in.")
        intro.setObjectName("Muted")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        cards = QGridLayout()
        cards.setHorizontalSpacing(16)
        self.fields = []
        for column, (role, username, description) in enumerate((
            ("Administrator", "admin", "Full access to your workspace"),
            ("HR officer", "hr_officer", "Everyday employee management"),
        )):
            card = QFrame()
            card.setObjectName("RoleCard")
            form = QVBoxLayout(card)
            form.setContentsMargins(20, 20, 20, 20)
            form.setSpacing(8)
            title = QLabel(role)
            title.setObjectName("Role")
            form.addWidget(title)
            detail = QLabel(description)
            detail.setObjectName("Muted")
            form.addWidget(detail)
            form.addSpacing(8)
            account = QLabel(f"Sign-in username: {username}")
            account.setObjectName("Account")
            account.setTextInteractionFlags(Qt.TextSelectableByMouse)
            form.addWidget(account)
            for caption, placeholder in ((f"Password for {username}", "Choose a password"), ("Confirm password", "Enter it again")):
                label = QLabel(caption)
                field = QLineEdit()
                field.setEchoMode(QLineEdit.Password)
                field.setPlaceholderText(placeholder)
                field.setAccessibleName(f"{role} {caption.lower()}")
                field.setMinimumHeight(40)
                label.setBuddy(field)
                form.addWidget(label)
                form.addWidget(field)
                self.fields.append(field)
            cards.addWidget(card, 0, column)
        cards.setColumnStretch(0, 1)
        cards.setColumnStretch(1, 1)
        layout.addLayout(cards)

        self.show_passwords = QCheckBox("Show passwords")
        self.show_passwords.toggled.connect(self._set_password_visibility)
        layout.addWidget(self.show_passwords)
        guidance = QLabel("Tip: mix uppercase and lowercase letters with numbers for a stronger password. "
                          "This is a suggestion, not a requirement.")
        guidance.setObjectName("Guidance")
        guidance.setWordWrap(True)
        layout.addWidget(guidance)
        self.feedback = QLabel("")
        self.feedback.setObjectName("Feedback")
        self.feedback.setWordWrap(True)
        self.feedback.setMinimumHeight(20)
        layout.addWidget(self.feedback)
        footer = QHBoxLayout()
        footer.addStretch()
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        footer.addWidget(self.cancel_button)
        self.create_button = QPushButton("Create workspace")
        self.create_button.setObjectName("Primary")
        self.create_button.setDefault(True)
        self.create_button.clicked.connect(self._create_workspace)
        footer.addWidget(self.create_button)
        layout.addLayout(footer)
        self.fields[0].setFocus()

    def _set_password_visibility(self, visible):
        for field in self.fields:
            field.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)

    def passwords(self):
        # Login trims whitespace too; keep both entry points consistent.
        return self.fields[0].text().strip(), self.fields[2].text().strip()

    def _create_workspace(self):
        for start, role in ((0, "administrator"), (2, "HR officer")):
            password, confirmation = self.fields[start:start + 2]
            if not password.text().strip():
                self.feedback.setText(f"Enter a password for the {role} account.")
                password.setFocus()
                return
            if password.text() != confirmation.text():
                self.feedback.setText(f"The {role} passwords do not match. Please confirm them again.")
                confirmation.setFocus()
                return
        self.accept()
