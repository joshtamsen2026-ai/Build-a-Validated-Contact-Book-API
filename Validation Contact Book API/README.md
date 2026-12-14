# Validated Contact Book API

A FastAPI contact book whose input passes through several layers of Pydantic
validation, so bad data is stopped with a clear `422` before it reaches storage.
Contacts are kept in memory (no database yet).

```text
Validation Contact Book API/
├── app/
│   ├── main.py            # create_app(): builds the app, wires in the router
│   ├── sample_data.py     # the 10 fictional contacts the app starts with
│   ├── schemas.py         # Category, ContactCreate, ContactUpdate, ContactResponse
│   ├── store.py           # thread-safe in-memory storage with auto-incrementing IDs
│   ├── errors.py          # 422 handler that can't crash on NaN/Infinity input
│   └── routers/
│       └── contacts.py    # the /contacts endpoints
├── tests/                 # schema, endpoint and storage tests
├── pyproject.toml         # pytest, mypy, pyright and ruff settings
├── requirements.txt       # runtime dependencies
└── requirements-dev.txt   # plus test and lint tools
```

## Set up

From this folder (Windows):

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Run

```powershell
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs>. The endpoints are grouped under **contacts**.

The app starts with 10 fictional sample contacts (IDs 1–10, from
`app/sample_data.py`) so there is data to try; new contacts are numbered from 11.
The store is in memory, so restarting the server resets it to these samples.

## Endpoints

| Method | Path                | Success                                       | Errors                    |
| ------ | ------------------- | --------------------------------------------- | ------------------------- |
| POST   | `/contacts`         | `201`, the new contact; `Location` header     | `422` invalid body        |
| GET    | `/contacts`         | `200`, all contacts, oldest first             | `422` unknown category    |
| GET    | `/contacts/{id}`    | `200`, the contact                            | `404` no such contact     |
| PATCH  | `/contacts/{id}`    | `200`, the updated contact                    | `404`, `422` invalid body |

`GET /contacts?category=work` returns only work contacts.

Create body:

```json
{
  "first_name": "Ada",
  "last_name": "Lovelace",
  "email": "ada@example.com",
  "phone": "555-123-4567",
  "category": "work"
}
```

A contact comes back with an `id` and a `created_at` time in UTC, such as
`"2026-01-15T09:30:00Z"`.

## Validation rules

| Field        | Create   | Rule                                                               |
| ------------ | -------- | ------------------------------------------------------------------ |
| `first_name` | required | 1–50 characters after trimming spaces                              |
| `last_name`  | required | 1–50 characters after trimming spaces                              |
| `email`      | required | must contain `@`, with text on both sides and no spaces            |
| `phone`      | optional | 10–15 characters: digits, plus optional spaces and `+ - ( ) .`     |
| `category`   | required | one of `personal`, `work`, `family`                                |

Also:

- Unknown fields are rejected, so a typo such as `firstname` fails instead of
  being ignored.
- The email's domain is lowercased: `Ada@Example.COM` is stored as `Ada@example.com`.
- `PATCH` takes any subset of the fields, with the same rules. It must change at
  least one field. Send `"phone": null` to remove a phone number; the other
  fields can't be `null`.

Each rule has its own error `type` in the `422` body, for example:

```json
{
  "detail": [
    {
      "type": "email_missing_at",
      "loc": ["body", "email"],
      "msg": "Email must contain '@'.",
      "input": "ada.example.com"
    }
  ]
}
```

## Check

```powershell
pytest
mypy app tests
ruff check .
ruff format --check .
```
