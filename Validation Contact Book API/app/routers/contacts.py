"""Contact endpoints. ``app.main`` mounts this router at ``/contacts``."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from app.schemas import Category, ContactCreate, ContactResponse, ContactUpdate, ErrorResponse
from app.store import ContactStore

router = APIRouter()


def get_contact_store(request: Request) -> ContactStore:
    """Provide the store that ``create_app`` attached to the running app."""
    store: ContactStore = request.app.state.contact_store
    return store


ContactStoreDep = Annotated[ContactStore, Depends(get_contact_store)]

_NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "No contact has this ID"}
}


def _not_found(contact_id: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail=f"Contact {contact_id} not found"
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a contact")
def create_contact(
    payload: ContactCreate,
    store: ContactStoreDep,
    request: Request,
    response: Response,
) -> ContactResponse:
    """Store a new contact and return it with its ID and creation time.

    The `Location` response header holds the new contact's URL.
    """
    contact = store.create(payload)
    response.headers["Location"] = str(request.url_for("get_contact", contact_id=contact.id))
    return contact


@router.get("", summary="List contacts")
def list_contacts(
    store: ContactStoreDep,
    category: Annotated[
        Category | None, Query(description="Only return contacts in this category.")
    ] = None,
) -> list[ContactResponse]:
    """Return contacts, oldest first, optionally filtered by category."""
    return store.list_all(category)


@router.get("/{contact_id}", summary="Get a contact", responses=_NOT_FOUND_RESPONSE)
def get_contact(contact_id: int, store: ContactStoreDep) -> ContactResponse:
    """Return one contact by its ID."""
    contact = store.get(contact_id)
    if contact is None:
        raise _not_found(contact_id)
    return contact


@router.patch("/{contact_id}", summary="Update a contact", responses=_NOT_FOUND_RESPONSE)
def update_contact(
    contact_id: int, changes: ContactUpdate, store: ContactStoreDep
) -> ContactResponse:
    """Change some of a contact's fields; fields left out keep their values.

    Send `"phone": null` to remove the phone number.
    """
    contact = store.update(contact_id, changes)
    if contact is None:
        raise _not_found(contact_id)
    return contact
