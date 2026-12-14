from typing import Any

import pytest
from fastapi.testclient import TestClient

CONTACTS = "/contacts"

ADA: dict[str, Any] = {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "phone": "555-123-4567",
    "category": "work",
}
GRACE: dict[str, Any] = {
    "first_name": "Grace",
    "last_name": "Hopper",
    "email": "grace@example.com",
    "category": "personal",
}
ALAN: dict[str, Any] = {
    "first_name": "Alan",
    "last_name": "Turing",
    "email": "alan@example.com",
    "phone": "+442079460958",
    "category": "work",
}


def create(client: TestClient, payload: dict[str, Any]) -> dict[str, Any]:
    response = client.post(CONTACTS, json=payload)
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def only_error(response: Any) -> dict[str, Any]:
    """The single validation error in a 422 response."""
    assert response.status_code == 422, response.text
    errors: list[dict[str, Any]] = response.json()["detail"]
    assert len(errors) == 1, errors
    return errors[0]


# --- POST /contacts ----------------------------------------------------------


def test_create_returns_201_with_id_and_created_at(client: TestClient, created_at: str) -> None:
    assert create(client, ADA) == {**ADA, "id": 1, "created_at": created_at}


def test_create_without_phone_stores_null_phone(client: TestClient) -> None:
    assert create(client, GRACE)["phone"] is None


def test_create_sets_location_header(client: TestClient) -> None:
    response = client.post(CONTACTS, json=ADA)

    assert response.headers["location"] == "http://testserver/contacts/1"
    assert client.get(response.headers["location"]).json() == response.json()


def test_ids_auto_increment(client: TestClient) -> None:
    ids = [create(client, payload)["id"] for payload in (ADA, GRACE, ALAN)]

    assert ids == [1, 2, 3]


def test_create_error_names_the_rule_that_failed(client: TestClient) -> None:
    error = only_error(client.post(CONTACTS, json={**ADA, "email": "ada.example.com"}))

    assert error["loc"] == ["body", "email"]
    assert error["type"] == "email_missing_at"
    assert error["msg"] == "Email must contain '@'."
    assert error["input"] == "ada.example.com"


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("first_name", "", "string_too_short"),
        ("last_name", "x" * 51, "string_too_long"),
        ("email", "ada@", "email_malformed"),
        ("phone", "555", "string_too_short"),
        ("phone", "555-CALL-ADA", "phone_malformed"),
        ("category", "friends", "enum"),
    ],
)
def test_create_rejects_invalid_field(
    client: TestClient, field: str, value: object, error_type: str
) -> None:
    error = only_error(client.post(CONTACTS, json={**ADA, field: value}))

    assert (error["loc"], error["type"]) == (["body", field], error_type)
    assert client.get(CONTACTS).json() == []


def test_create_rejects_missing_field(client: TestClient) -> None:
    payload = {key: value for key, value in ADA.items() if key != "email"}

    error = only_error(client.post(CONTACTS, json=payload))

    assert (error["loc"], error["type"]) == (["body", "email"], "missing")


def test_create_rejects_unknown_field(client: TestClient) -> None:
    error = only_error(client.post(CONTACTS, json={**ADA, "id": 99}))

    assert (error["loc"], error["type"]) == (["body", "id"], "extra_forbidden")


def test_failed_create_does_not_use_up_an_id(client: TestClient) -> None:
    client.post(CONTACTS, json={**ADA, "category": "friends"})

    assert create(client, ADA)["id"] == 1


@pytest.mark.parametrize(
    "raw_body",
    [
        b'{"first_name": NaN, "last_name": "L", "email": "a@b.c", "category": "work"}',
        b'{"first_name": "A", "last_name": Infinity, "email": "a@b.c", "category": "work"}',
        b'{"first_name": "A", "last_name": "L", "email": 1e400, "category": "work"}',
    ],
)
def test_non_finite_numbers_get_422_not_500(client: TestClient, raw_body: bytes) -> None:
    # Python's JSON parser accepts NaN/Infinity and overflows 1e400 to inf;
    # echoing those back in the error body must not crash the response.
    response = client.post(CONTACTS, content=raw_body, headers={"Content-Type": "application/json"})

    assert only_error(response)["input"] in {"inf", "-inf", "nan"}


# --- GET /contacts -----------------------------------------------------------


def test_list_is_empty_at_start(client: TestClient) -> None:
    response = client.get(CONTACTS)

    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_all_contacts_oldest_first(client: TestClient) -> None:
    for payload in (ADA, GRACE, ALAN):
        create(client, payload)

    names = [contact["first_name"] for contact in client.get(CONTACTS).json()]

    assert names == ["Ada", "Grace", "Alan"]


@pytest.mark.parametrize(
    ("category", "expected"),
    [("work", ["Ada", "Alan"]), ("personal", ["Grace"]), ("family", [])],
)
def test_list_filters_by_category(client: TestClient, category: str, expected: list[str]) -> None:
    for payload in (ADA, GRACE, ALAN):
        create(client, payload)

    response = client.get(CONTACTS, params={"category": category})

    assert response.status_code == 200
    assert [contact["first_name"] for contact in response.json()] == expected


def test_list_rejects_unknown_category(client: TestClient) -> None:
    error = only_error(client.get(CONTACTS, params={"category": "friends"}))

    assert (error["loc"], error["type"]) == (["query", "category"], "enum")
    assert error["msg"] == "Input should be 'personal', 'work' or 'family'"


# --- GET /contacts/{id} ------------------------------------------------------


def test_get_returns_contact(client: TestClient) -> None:
    create(client, ADA)
    grace = create(client, GRACE)

    response = client.get(f"{CONTACTS}/2")

    assert response.status_code == 200
    assert response.json() == grace


def test_get_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get(f"{CONTACTS}/99")

    assert response.status_code == 404
    assert response.json() == {"detail": "Contact 99 not found"}


def test_get_non_integer_id_returns_422(client: TestClient) -> None:
    error = only_error(client.get(f"{CONTACTS}/abc"))

    assert (error["loc"], error["type"]) == (["path", "contact_id"], "int_parsing")


# --- PATCH /contacts/{id} ----------------------------------------------------


def test_patch_changes_only_the_fields_sent(client: TestClient) -> None:
    original = create(client, ADA)

    response = client.patch(f"{CONTACTS}/1", json={"phone": "555-987-6543", "category": "family"})

    assert response.status_code == 200
    assert response.json() == {**original, "phone": "555-987-6543", "category": "family"}
    assert client.get(f"{CONTACTS}/1").json() == response.json()


def test_patch_validates_and_normalizes_like_create(client: TestClient) -> None:
    create(client, ADA)

    response = client.patch(f"{CONTACTS}/1", json={"last_name": "  King ", "email": "ada@MAIL.com"})

    assert (response.json()["last_name"], response.json()["email"]) == ("King", "ada@mail.com")


def test_patch_null_phone_removes_it(client: TestClient) -> None:
    create(client, ADA)

    response = client.patch(f"{CONTACTS}/1", json={"phone": None})

    assert response.status_code == 200
    assert response.json()["phone"] is None


def test_patch_unknown_id_returns_404(client: TestClient) -> None:
    response = client.patch(f"{CONTACTS}/99", json={"first_name": "Bob"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Contact 99 not found"}


@pytest.mark.parametrize(
    ("payload", "loc", "error_type"),
    [
        ({}, ["body"], "empty_update"),
        ({"first_name": None}, ["body", "first_name"], "null_not_allowed"),
        ({"email": "nope"}, ["body", "email"], "email_missing_at"),
        ({"phone": "12"}, ["body", "phone"], "string_too_short"),
        ({"category": "boss"}, ["body", "category"], "enum"),
        ({"firstname": "Ada"}, ["body", "firstname"], "extra_forbidden"),
    ],
)
def test_patch_rejects_invalid_update(
    client: TestClient, payload: dict[str, Any], loc: list[str], error_type: str
) -> None:
    original = create(client, ADA)

    error = only_error(client.patch(f"{CONTACTS}/1", json=payload))

    assert (error["loc"], error["type"]) == (loc, error_type)
    assert client.get(f"{CONTACTS}/1").json() == original


# --- OpenAPI / Swagger -------------------------------------------------------


def test_all_endpoints_grouped_under_contacts_tag(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    operations = [
        paths[CONTACTS]["post"],
        paths[CONTACTS]["get"],
        paths[f"{CONTACTS}/{{contact_id}}"]["get"],
        paths[f"{CONTACTS}/{{contact_id}}"]["patch"],
    ]

    assert [operation["tags"] for operation in operations] == [["contacts"]] * 4


def test_openapi_documents_404_and_category_choices(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    item = schema["paths"][f"{CONTACTS}/{{contact_id}}"]

    assert "404" in item["get"]["responses"]
    assert "404" in item["patch"]["responses"]
    assert schema["components"]["schemas"]["Category"]["enum"] == ["personal", "work", "family"]
