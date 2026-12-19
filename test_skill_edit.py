def test_skill_edit_model_rules():
    with use_db():
        assert Skill.edit(10, "Python", "Python 3") == "ok"
        assert "Python 3" in Skill.list_for_user(10)
        assert "Python" not in Skill.list_for_user(10)
        assert Skill.edit(10, "Python 3", "sql") == "duplicate"       # case-insensitive duplicate
        assert Skill.edit(10, "Python 3", "<bad>") == "invalid"
        assert Skill.edit(10, "NonExistent", "Go") == "not_found"
        assert Skill.edit(10, "Python 3", "Python 3") == "unchanged"


def test_skill_edit_route_and_csrf():
    with use_db():
        c = make_client(*STUDENT)
        r = post(c, "/student/skills/edit", old_skill="SQL", new_skill="PostgreSQL")
        assert r.status_code == 302
        page = c.get("/student/skills").data
        assert b"PostgreSQL" in page and b"SQL" not in page
        assert c.post("/student/skills/edit", data={"old_skill": "Python", "new_skill": "Go"}).status_code == 400  # no CSRF
        assert post(make_client(*EMP_A), "/student/skills/edit", old_skill="Python", new_skill="Go").status_code == 403
