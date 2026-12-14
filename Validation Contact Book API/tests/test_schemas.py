from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas import Category, ContactCreate, ContactUpdate

VALID: dict[str, Any] = {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "phone": "555-123-4567",
    "category": "work",
}


def failures(error: pytest.ExceptionInfo[ValidationError]) -> list[tuple[tuple[Any, ...], str]]:
    """Each validation error as (location, error type)."""
    return [(tuple(item["loc"]), item["type"]) for item in error.value.errors()]


# --- ContactCreate -------------------------------------------------------


def test_valid_contact_is_accepted() -> None:
    contact = ContactCreate.model_validate(VALID)

    assert contact.category is Category.WORK
    assert contact.model_dump(mode="json") == VALID


def test_phone_is_optional() -> None:
    payload = {key: value for key, value in VALID.items() if key != "phone"}

    assert ContactCreate.model_validate(payload).phone is None


def test_surrounding_whitespace_is_trimmed() -> None:
    contact = ContactCreate.model_validate(
        {**VALID, "first_name": "  Ada ", "email": " ada@example.com ", "phone": " 555-123-4567 "}
    )

    assert (contact.first_name, contact.email, contact.phone) == (
        "Ada",
        "ada@example.com",
        "555-123-4567",
    )


def test_email_domain_is_lowercased_but_local_part_kept() -> None:
    contact = ContactCreate.model_validate({**VALID, "email": "Ada.L@Example.COM"})

    assert contact.email == "Ada.L@example.com"


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("first_name", "", "string_too_short"),
        ("first_name", "   ", "string_too_short"),
        ("first_name", "x" * 51, "string_too_long"),
        ("last_name", "", "string_too_short"),
        ("last_name", "x" * 51, "string_too_long"),
        ("email", "ada.example.com", "email_missing_at"),
        ("email", "@example.com", "email_malformed"),
        ("email", "ada@", "email_malformed"),
        ("email", "ada lovelace@example.com", "email_malformed"),
        ("email", 42, "string_type"),
        ("phone", "555-1234", "string_too_short"),
        ("phone", "5" * 16, "string_too_long"),
        ("phone", "555-CALL-ADA", "phone_malformed"),
        ("phone", "(---------)", "phone_malformed"),
        ("category", "friends", "enum"),
        ("category", "Work", "enum"),
    ],
)
def test_create_rejects_invalid_value(field: str, value: object, error_type: str) -> None:
    with pytest.raises(ValidationError) as error:
        ContactCreate.model_validate({**VALID, field: value})

    assert failures(error) == [((field,), error_type)]


@pytest.mark.parametrize("field", ["first_name", "last_name", "email", "category"])
def test_create_requires_field(field: str) -> None:
    payload = {key: value for key, value in VALID.items() if key != field}

    with pytest.raises(ValidationError) as error:
        ContactCreate.model_validate(payload)

    assert failures(error) == [((field,), "missing")]


def test_name_and_phone_length_limits_are_inclusive() -> None:
    contact = ContactCreate.model_validate(
        {**VALID, "first_name": "x" * 50, "last_name": "y", "phone": "5" * 10}
    )

    assert (len(contact.first_name), len(contact.last_name)) == (50, 1)
    assert ContactCreate.model_validate({**VALID, "phone": "5" * 15}).phone == "5" * 15


def test_create_rejects_unknown_field() -> None:
    with pytest.raises(ValidationError) as error:
        ContactCreate.model_validate({**VALID, "nickname": "Ada"})

    assert failures(error) == [(("nickname",), "extra_forbidden")]


# --- ContactUpdate -------------------------------------------------------


@pytest.mark.parametrize(("field", "value"), list(VALID.items()))
def test_update_accepts_any_single_field(field: str, value: object) -> None:
    update = ContactUpdate.model_validate({field: value})

    assert update.model_dump(mode="json", exclude_unset=True) == {field: value}


def test_update_rejects_empty_payload() -> None:
    with pytest.raises(ValidationError) as error:
        ContactUpdate.model_validate({})

    assert failures(error) == [((), "empty_update")]


@pytest.mark.parametrize("field", ["first_name", "last_name", "email", "category"])
def test_update_rejects_null_for_required_field(field: str) -> None:
    with pytest.raises(ValidationError) as error:
        ContactUpdate.model_validate({field: None})

    assert failures(error) == [((field,), "null_not_allowed")]


def test_update_allows_null_phone_to_remove_it() -> None:
    update = ContactUpdate.model_validate({"phone": None})

    assert update.model_dump(exclude_unset=True) == {"phone": None}


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("first_name", "", "string_too_short"),
        ("email", "no-at-sign", "email_missing_at"),
        ("phone", "123", "string_too_short"),
        ("category", "coworker", "enum"),
    ],
)
def test_update_applies_the_same_field_rules(field: str, value: object, error_type: str) -> None:
    with pytest.raises(ValidationError) as error:
        ContactUpdate.model_validate({field: value})

    assert failures(error) == [((field,), error_type)]


def test_update_rejects_unknown_field() -> None:
    with pytest.raises(ValidationError) as error:
        ContactUpdate.model_validate({"firstname": "Ada"})

    assert failures(error) == [(("firstname",), "extra_forbidden")]
