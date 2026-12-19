from unittest.mock import patch

from app import app

STUDENT = {"student_id": 4, "user_id": 11}


def student_client():
    client = app.test_client()
    with client.session_transaction() as s:
        s["role"] = "Student"
        s["user_id"] = 11
    return client


def test_save_route_uses_student_id():
    with patch("controllers.student_controller.get_student_by_user_id", return_value=STUDENT), \
         patch("controllers.student_controller.save_internship", return_value=(True, "Saved")) as save:
        student_client().post("/student/save/3")
    save.assert_called_once_with(4, 3)


def test_save_route_requires_login():
    response = app.test_client().post("/student/save/3")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_status_change_notifies_student():
    client = app.test_client()
    with client.session_transaction() as s:
        s["role"] = "Employer"
        s["user_id"] = 2
        s["employer_id"] = 2
    with patch("controllers.employer_controller.Internship.verify_ownership", return_value=True), \
         patch("controllers.employer_controller.Application.update_status", return_value=True), \
         patch("controllers.employer_controller.Notification.create_for_application") as notify:
        client.post("/employer/applicants/3/update/7", data={"status": "Accepted"})
    notify.assert_called_once_with(7, "Accepted")


def test_notifications_page_shows_only_own():
    with patch("controllers.student_controller.get_student_by_user_id", return_value=STUDENT), \
         patch("controllers.student_controller.Notification.get_by_user", return_value=[]) as get:
        response = student_client().get("/student/notifications")
    assert response.status_code == 200
    get.assert_called_once_with(11)
