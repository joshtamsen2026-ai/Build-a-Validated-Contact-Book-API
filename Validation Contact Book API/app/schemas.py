"""Request and response models for the Contact Book API.

Input is validated in layers, each catching what the one before can't:

1. Field types and constraints: lengths, and ``Category`` for the category.
2. Custom field validators: the email must contain "@", the phone must be
   made of phone characters.
3. Model validators: rules about the payload as a whole, such as "a PATCH
   must change at least one field".

Every rule raises ``PydanticCustomError`` with its own error type, so a
422 response says exactly which rule failed and why.
"""

from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError


class Category(StrEnum):
    """The group a contact belongs to."""

    PERSONAL = "personal"
    WORK = "work"
    FAMILY = "family"


_PHONE_CHARACTERS = frozenset("0123456789+-(). ")


def require_at_sign(email: str) -> str:
    """Check an email has "@" with text on both sides; lowercase its domain."""
    local_part, at_sign, domain = email.rpartition("@")
    if not at_sign:
        raise PydanticCustomError("email_missing_at", "Email must contain '@'.")
    if not local_part or not domain or any(char.isspace() for char in email):
        raise PydanticCustomError(
            "email_malformed",
            "Email must have text before and after '@' and no spaces, like name@example.com.",
        )
    return f"{local_part}@{domain.lower()}"


def require_phone_characters(phone: str) -> str:
    """Check a phone number is digits, optionally with + - ( ) . and spaces."""
    if not set(phone) <= _PHONE_CHARACTERS or not any(char.isdigit() for char in phone):
        raise PydanticCustomError(
            "phone_malformed",
            "Phone must be digits, optionally with spaces and + - ( ) . characters.",
        )
    return phone


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=254),
    AfterValidator(require_at_sign),
]
Phone = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=10, max_length=15),
    AfterValidator(require_phone_characters),
]

_EXAMPLE_CONTACT: dict[str, JsonValue] = {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "phone": "555-123-4567",
    "category": "work",
}


class ContactCreate(BaseModel):
    """What a client sends to create a contact."""

    # Reject unknown fields: a typo such as "firstname" fails loudly
    # instead of being silently ignored.
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [_EXAMPLE_CONTACT]})

    first_name: Name
    last_name: Name
    email: Email
    phone: Phone | None = None
    category: Category


class ContactUpdate(BaseModel):
    """A partial update: send only the fields to change.

    ``phone`` may be ``null`` to remove it. The other fields can't be null,
    since every contact must have them; leave a field out to keep its value.
    """

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"phone": "555-987-6543", "category": "family"}]},
    )

    first_name: Name | None = None
    last_name: Name | None = None
    email: Email | None = None
    phone: Phone | None = None
    category: Category | None = None

    # Validators don't run on defaults, so these only see a null the
    # client actually sent.
    @field_validator("first_name", "last_name", "email", "category")
    @classmethod
    def _reject_null(cls, value: object) -> object:
        if value is None:
            raise PydanticCustomError(
                "null_not_allowed",
                "This field can't be null. Leave it out to keep its current value.",
            )
        return value

    @model_validator(mode="after")
    def _require_a_change(self) -> Self:
        if not self.model_fields_set:
            raise PydanticCustomError("empty_update", "Provide at least one field to update.")
        return self


class ContactResponse(ContactCreate):
    """A stored contact, with its server-assigned ID and creation time."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{**_EXAMPLE_CONTACT, "id": 1, "created_at": "2026-01-15T09:30:00Z"}]
        }
    )

    id: int
    created_at: str = Field(description="When the contact was created: ISO 8601, in UTC.")


class ErrorResponse(BaseModel):
    """Body of an error response, as produced by ``HTTPException``."""

    detail: str
