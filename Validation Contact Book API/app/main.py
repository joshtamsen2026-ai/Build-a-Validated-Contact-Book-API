"""Application entry point. Run with: ``uvicorn app.main:app --reload``."""

from fastapi import FastAPI

from app.errors import add_error_handlers
from app.routers import contacts
from app.sample_data import SAMPLE_CONTACTS
from app.store import ContactStore


def create_app(*, store: ContactStore | None = None, load_sample_contacts: bool = True) -> FastAPI:
    """Build the app with its routers and a contact store.

    A factory (rather than only a module-level app) lets each test build its
    own app, with its own store, so no state leaks between tests.

    Args:
        store: The store to serve. Defaults to a new one.
        load_sample_contacts: Add ``SAMPLE_CONTACTS`` to the store first, as
            IDs 1 to 10. Tests pass ``False`` to start from an empty store.
    """
    contact_store = store if store is not None else ContactStore()
    if load_sample_contacts:
        for sample in SAMPLE_CONTACTS:
            contact_store.create(sample)

    app = FastAPI(
        title="Contact Book API",
        version="1.0.0",
        summary="Create, browse and update contacts, with validated input.",
        openapi_tags=[{"name": "contacts", "description": "Manage the contact book."}],
    )
    app.state.contact_store = contact_store
    add_error_handlers(app)
    app.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
    return app


app = create_app()
