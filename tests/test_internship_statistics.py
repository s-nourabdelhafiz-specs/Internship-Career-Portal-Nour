from unittest.mock import MagicMock, patch
from app import app


def test_admin_dashboard_displays_statistics():
    conn = MagicMock()
    cursor = MagicMock()

    cursor.fetchone.side_effect = [
        {
            "total_internships": 10,
            "active_internships": 6
        },
        {
            "total_applications": 20,
            "pending_applications": 8,
            "accepted_applications": 7,
            "withdrawn_applications": 5
        }
    ]

    conn.cursor.return_value = cursor

    with patch(
        "controllers.admin_controller.get_db_connection",
        return_value=conn
    ):
        client = app.test_client()

        with client.session_transaction() as session:
            session["role"] = "Admin"

        response = client.get("/admin/dashboard")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Total Internships" in html
    assert "Active Internships" in html
    assert "Total Applications" in html
    assert "Pending Applications" in html
    assert "Accepted Applications" in html
    assert "Withdrawn Applications" in html

    for value in ["10", "6", "20", "8", "7", "5"]:
        assert value in html

    assert cursor.execute.call_count == 2


def test_admin_dashboard_rejects_non_admin():
    with patch(
        "controllers.admin_controller.get_db_connection"
    ) as mock_db:
        client = app.test_client()

        with client.session_transaction() as session:
            session["role"] = "Student"

        response = client.get("/admin/dashboard")

    assert response.status_code == 302
    assert mock_db.called is False


def test_admin_dashboard_rejects_guest():
    client = app.test_client()
    response = client.get("/admin/dashboard")

    assert response.status_code == 302