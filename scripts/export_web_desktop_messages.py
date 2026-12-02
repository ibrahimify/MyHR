"""Export existing desktop translations for static web labels (no UI/data rewriting)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.core.i18n import TRANSLATIONS

CORE = "Overview|Dashboard|People|Employees|Org hierarchy|Growth|Promotions|Commendations|Compliance|Sanctions|Audit log|Data|Import data|System|Settings|My account|Sign out|Sign in|Email|Password|Show password|Hide password|Use light theme|Use dark theme|Color theme|Authorized personnel only|Administrator|HR Officer|Signing in|Enter your password|Language|Main navigation|Open navigation|Close navigation|Authenticated user|Local development|Local operator".split("|")
CORE += "Personal details|Promotion history|Active|Inactive|On leave|Terminated".split("|")


def build():
    english = {}
    for key, value in TRANSLATIONS["en"].items():
        english.setdefault(value.casefold(), key)
    labels = set(CORE)
    for path in (ROOT / "frontend/src").rglob("*.tsx"):
        source = path.read_text(encoding="utf-8")
        labels.update(re.sub(r"\s+", " ", value).strip() for value in re.findall(
            r">([A-Za-z][^<>{}\n]{1,200})<", source))
        labels.update(re.findall(r'\bt\("([^"\n]+)"\)', source))
        labels.update(re.findall(r'\b(?:label|placeholder|aria-label|title)="([^"\n]+)"', source))
    result = {}
    for label in sorted(labels):
        key = english.get(label.casefold())
        if key and all(key in TRANSLATIONS[language] for language in ("hu", "ar")):
            result[label] = {language: TRANSLATIONS[language][key] for language in ("hu", "ar")}
    return json.dumps(result, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    destination = ROOT / "frontend/src/lib/desktop-messages.json"
    output = build()
    if "--check" in sys.argv:
        if not destination.exists() or destination.read_text(encoding="utf-8") != output:
            raise SystemExit("Desktop web messages need regeneration")
    else:
        destination.write_text(output, encoding="utf-8")
    print("Desktop web message catalog verified" if "--check" in sys.argv else "Desktop web message catalog exported")
