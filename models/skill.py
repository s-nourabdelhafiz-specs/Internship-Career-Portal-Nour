import re

from models._query import execute, fetch_all

MAX_SKILLS = 30
MAX_LEN = 40

_SPLIT = re.compile(r"[,;\n\r\u060c]+")
_VALID = re.compile(r"^[\w+#./& -]+$")  


def parse_skills(raw):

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