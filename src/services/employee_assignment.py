"""Pure desktop-compatible starting-title selection over tenant-owned choices."""
from typing import Any, Iterable

DEGREE_START_NAMES = {"BSc": "L7", "MSc": "L6", "PhD": "L5", "Other": "Other"}


def select_starting_title(titles: Iterable[Any], degree: str) -> Any | None:
    choices = list(titles)
    if degree not in DEGREE_START_NAMES:
        return None
    if degree != "Other":
        matches = [title for title in choices if title.degree_requirement == degree]
        if matches:
            # Desktop uses highest persistent title ID, not most recently edited.
            return max(matches, key=lambda title: title.id)
    return next((title for title in choices if title.name == DEGREE_START_NAMES[degree]), None)
