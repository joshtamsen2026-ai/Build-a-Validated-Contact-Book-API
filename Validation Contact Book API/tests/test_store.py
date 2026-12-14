from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone

from app.schemas import Category, ContactCreate, ContactUpdate
from app.store import ContactStore

ADA = ContactCreate(
    first_name="Ada", last_name="Lovelace", email="ada@example.com", category=Category.WORK
)


def test_created_at_is_utc_iso_8601_whatever_the_clock_zone() -> None:
    paris_time = datetime(2026, 6, 1, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    store = ContactStore(clock=lambda: paris_time)

    assert store.create(ADA).created_at == "2026-06-01T12:00:00Z"


def test_default_clock_produces_parseable_utc_time() -> None:
    created_at = ContactStore().create(ADA).created_at

    assert datetime.fromisoformat(created_at).tzinfo == UTC


def test_get_and_update_unknown_id_return_none() -> None:
    store = ContactStore()

    assert store.get(1) is None
    assert store.update(1, ContactUpdate(first_name="Bob")) is None


def test_concurrent_creates_get_unique_sequential_ids() -> None:
    store = ContactStore()

    with ThreadPoolExecutor(max_workers=16) as pool:
        created = list(pool.map(lambda _: store.create(ADA), range(500)))

    assert sorted(contact.id for contact in created) == list(range(1, 501))
    assert len(store.list_all()) == 500
