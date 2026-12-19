"""Skills Management - a student's skills, stored in students.skills (TEXT, comma separated).
No new table: the column already exists in the Phase 3 ER diagram.

students(student_id, user_id, full_name, skills, ...)
"""
import re

from models._query import execute, fetch_all

MAX_SKILLS = 30
MAX_LEN = 40

_SPLIT = re.compile(r"[,;\n\r\u060c]+")      # , ; newline and the Arabic comma
_VALID = re.compile(r"^[\w+#./& -]+$")        # letters, digits, space and + # . / & -


def parse_skills(raw):
    """'Python, sql ,Python' -> ['Python', 'sql'] (trimmed, no case-insensitive duplicates)."""
    seen, result = set(), []
    for part in _SPLIT.split(raw or ""):
        name = " ".join(part.split())
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            result.append(name)
    return result


def _save(user_id, skills):
    execute("UPDATE students SET skills = %s WHERE user_id = %s", [", ".join(skills), user_id])


class Skill:
    @staticmethod
    def list_for_user(user_id):
        """List of skills, or None if this user has no student profile."""
        rows = fetch_all("SELECT skills FROM students WHERE user_id = %s", [user_id])
        return None if not rows else parse_skills(rows[0]["skills"])

    @staticmethod
    def add(user_id, raw):
        """Add one or more comma-separated skills. Returns what happened to each."""
        current = Skill.list_for_user(user_id)
        if current is None:
            raise LookupError("student profile not found")
        known = {s.casefold() for s in current}
        result = {"added": [], "duplicates": [], "invalid": [], "limit_reached": False}

        for part in _SPLIT.split(raw or ""):
            name = " ".join(part.split())
            if not name:
                continue
            if len(name) > MAX_LEN or not _VALID.match(name):
                result["invalid"].append(name[:MAX_LEN])
            elif name.casefold() in known:
                result["duplicates"].append(name)
            elif len(current) + len(result["added"]) >= MAX_SKILLS:
                result["limit_reached"] = True
                break
            else:
                result["added"].append(name)
                known.add(name.casefold())

        if result["added"]:
            _save(user_id, current + result["added"])
        return result

    @staticmethod
    def edit(user_id, old_name, new_name):
        """Rename an existing skill. Returns: ok | not_found | invalid | duplicate | unchanged."""
        current = Skill.list_for_user(user_id)
        if current is None:
            raise LookupError("student profile not found")

        old_clean = " ".join((old_name or "").split())
        new_clean = " ".join((new_name or "").split())

        if not new_clean or len(new_clean) > MAX_LEN or not _VALID.match(new_clean):
            return "invalid"

        idx = next((i for i, s in enumerate(current) if s.casefold() == old_clean.casefold()), None)
        if idx is None:
            return "not_found"

        if current[idx] == new_clean:
            return "unchanged"

        # Case-insensitive duplicate check against all OTHER skills
        if any(i != idx and s.casefold() == new_clean.casefold() for i, s in enumerate(current)):
            return "duplicate"

        updated = list(current)
        updated[idx] = new_clean
        _save(user_id, updated)
        return "ok"

    @staticmethod
    def remove(user_id, name):
        """Remove one skill. Returns True if it was there."""
        current = Skill.list_for_user(user_id)
        if current is None:
            raise LookupError("student profile not found")
        remaining = [s for s in current if s.casefold() != (name or "").strip().casefold()]
        if len(remaining) == len(current):
            return False
        _save(user_id, remaining)
        return True
