"""In-memory contact storage, standing in for a database.

Data lives only as long as the server process: a restart empties it.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from itertools import count
from threading import Lock

from app.schemas import Category, ContactCreate, ContactResponse, ContactUpdate


def utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(UTC)


class ContactStore:
    """Keeps contacts in memory and assigns them auto-incrementing IDs.

    FastAPI runs sync endpoints in a thread pool, so requests can reach the
    store concurrently. Every operation holds a lock, which keeps ID
    assignment and updates atomic.
    """

    def __init__(self, clock: Callable[[], datetime] = utc_now) -> None:
        """Create an empty store; ``clock`` supplies creation times (tests fix it)."""
        self._contacts: dict[int, ContactResponse] = {}
        self._next_id = count(start=1)
        self._clock = clock
        self._lock = Lock()

    def create(self, data: ContactCreate) -> ContactResponse:
        """Store a new contact under the next free ID and return it."""
        created_at = self._clock().astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._lock:
            contact = ContactResponse(
                id=next(self._next_id), created_at=created_at, **data.model_dump()
            )
            self._contacts[contact.id] = contact
            return contact

    def list_all(self, category: Category | None = None) -> list[ContactResponse]:
        """Return contacts oldest first, optionally only those in ``category``."""
        with self._lock:
            contacts = list(self._contacts.values())
        if category is None:
            return contacts
        return [contact for contact in contacts if contact.category == category]

    def get(self, contact_id: int) -> ContactResponse | None:
        """Return the contact with this ID, or ``None`` if there isn't one."""
        with self._lock:
            return self._contacts.get(contact_id)

    def update(self, contact_id: int, changes: ContactUpdate) -> ContactResponse | None:
        """Apply the fields set in ``changes``; ``None`` if the ID doesn't exist."""
        with self._lock:
            existing = self._contacts.get(contact_id)
            if existing is None:
                return None
            # Only fields the client sent; `changes` is already validated.
            updated = existing.model_copy(update=changes.model_dump(exclude_unset=True))
            self._contacts[contact_id] = updated
            return updated
