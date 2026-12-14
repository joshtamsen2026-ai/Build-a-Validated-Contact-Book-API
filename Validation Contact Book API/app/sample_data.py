"""Sample contacts the app starts with, so there is data to try in Swagger UI.

All of them are fictional. The emails use domains reserved for examples
(RFC 2606), and the phone numbers come from ranges set aside for fiction:
555-0100 to 555-0199 in North America, and 020 7946 0xxx in London.

Each sample is a ``ContactCreate``, so it passes the same validation as an API
request: a bad sample fails as soon as this module is imported.
"""

from app.schemas import Category, ContactCreate

SAMPLE_CONTACTS: tuple[ContactCreate, ...] = (
    ContactCreate(
        first_name="Maya",
        last_name="Patel",
        email="maya.patel@example.com",
        phone="212-555-0147",
        category=Category.WORK,
    ),
    ContactCreate(
        first_name="James",
        last_name="Carter",
        email="james.carter@example.org",
        phone="(312) 555-0182",
        category=Category.PERSONAL,
    ),
    ContactCreate(
        first_name="Sofia",
        last_name="Martinez",
        email="sofia.martinez@example.net",
        category=Category.FAMILY,
    ),
    ContactCreate(
        first_name="Liam",
        last_name="Chen",
        email="liam.chen@example.com",
        phone="+1 415 555 0123",
        category=Category.WORK,
    ),
    ContactCreate(
        first_name="Olivia",
        last_name="Brooks",
        email="olivia.brooks@example.org",
        phone="617.555.0164",
        category=Category.PERSONAL,
    ),
    ContactCreate(
        first_name="Noah",
        last_name="Williams",
        email="noah.williams@example.com",
        category=Category.FAMILY,
    ),
    ContactCreate(
        first_name="Emma",
        last_name="Johnson",
        email="emma.johnson@example.net",
        phone="5125550139",
        category=Category.FAMILY,
    ),
    ContactCreate(
        first_name="Lucas",
        last_name="Rossi",
        email="lucas.rossi@example.com",
        phone="+442079460321",
        category=Category.WORK,
    ),
    ContactCreate(
        first_name="Hannah",
        last_name="Kim",
        email="hannah.kim@example.org",
        phone="(206) 555-0175",
        category=Category.PERSONAL,
    ),
    ContactCreate(
        first_name="Daniel",
        last_name="Reyes",
        email="daniel.reyes@example.net",
        category=Category.WORK,
    ),
)
