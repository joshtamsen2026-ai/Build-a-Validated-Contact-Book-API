from fastapi.testclient import TestClient

from app.main import create_app
from app.sample_data import SAMPLE_CONTACTS
from app.schemas import Category


def test_there_are_ten_sample_contacts_with_distinct_emails() -> None:
    emails = [contact.email for contact in SAMPLE_CONTACTS]

    assert len(emails) == 10
    assert len(set(emails)) == 10


def test_sample_contacts_cover_every_category() -> None:
    assert {contact.category for contact in SAMPLE_CONTACTS} == set(Category)


def test_app_starts_with_sample_contacts_as_ids_1_to_10() -> None:
    with TestClient(create_app()) as client:
        body = client.get("/contacts").json()

    assert [contact["id"] for contact in body] == list(range(1, 11))
    assert [contact["email"] for contact in body] == [contact.email for contact in SAMPLE_CONTACTS]


def test_sample_contacts_can_be_filtered_by_category() -> None:
    expected = [contact.email for contact in SAMPLE_CONTACTS if contact.category is Category.FAMILY]

    with TestClient(create_app()) as client:
        body = client.get("/contacts", params={"category": "family"}).json()

    assert [contact["email"] for contact in body] == expected


def test_new_contact_is_numbered_after_the_samples() -> None:
    payload = {
        "first_name": "Grace",
        "last_name": "Hopper",
        "email": "grace@example.com",
        "category": "work",
    }

    with TestClient(create_app()) as client:
        response = client.post("/contacts", json=payload)

    assert response.status_code == 201
    assert response.json()["id"] == 11


def test_app_can_start_without_sample_contacts() -> None:
    with TestClient(create_app(load_sample_contacts=False)) as client:
        assert client.get("/contacts").json() == []
