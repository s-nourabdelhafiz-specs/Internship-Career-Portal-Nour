from urllib.parse import urlparse

from models._query import execute, fetch_all

FIELDS = ("company_name", "industry", "website_url", "logo_url", "description")


def is_http_url(value):
    parts = urlparse(value)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def validate_company(form):
    """Returns (clean_data, errors). errors maps field name -> message (UC-12 ext. 4a)."""
    data = {name: (form.get(name) or "").strip() for name in FIELDS}
    errors = {}

    if not data["company_name"]:
        errors["company_name"] = "Company name is required."
    elif len(data["company_name"]) > 150:
        errors["company_name"] = "Company name must be 150 characters or fewer."
    if len(data["industry"]) > 100:
        errors["industry"] = "Industry must be 100 characters or fewer."
    for name, label in (("website_url", "website"), ("logo_url", "logo")):
        value = data[name]
        if value and (len(value) > 255 or not is_http_url(value)):
            errors[name] = f"Enter a full {label} link starting with http:// or https://"
    if len(data["description"]) > 2000:
        errors["description"] = "Description must be 2000 characters or fewer."
    return data, errors


class Company:
    @staticmethod
    def get_for_user(user_id):
        """The employer's company row, or None if this user has no employer profile."""
        rows = fetch_all(
            "SELECT employer_id, company_name, industry, website_url, logo_url, description "
            "FROM employers WHERE user_id = %s", [user_id])
        return rows[0] if rows else None

    @staticmethod
    def update(user_id, data):
        execute(
            "UPDATE employers SET company_name = %s, industry = %s, website_url = %s, "
            "logo_url = %s, description = %s WHERE user_id = %s",
            [data["company_name"], data["industry"] or None, data["website_url"] or None,
             data["logo_url"] or None, data["description"] or None, user_id])
