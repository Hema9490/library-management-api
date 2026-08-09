# Library Management System API

A small REST API for managing books, members, and loans — built to practice clean Python, OOP design, and testing rather than to be a big system. Real business rules are enforced (not just CRUD): copy availability, due dates, overdue fines, and fine-based borrowing restrictions.

## Why it's built this way

- Domain logic lives in `models.py`, not in the Flask routes. `Loan.calculate_fine()` and `Member.is_blocked()` are pure functions with zero dependency on Flask or a database, so they're fast to test and easy to reason about.
- `repository.py` is the only place that talks SQL, and it's also where cross-table business rules live — e.g. `borrow_book()` checks both "does this book have a copy available" and "does this member have unpaid fines" before touching the database, inside a single function that keeps the operation consistent.
- Two test files, two different concerns. `test_models.py` tests pure logic (no DB, 20 tests). `test_repository.py` tests the SQL layer against a real temporary SQLite file per test (14 tests).

## Business rules

- A book can't be borrowed if `available_copies` is 0.
- Loans default to a 14-day loan period.
- Returning a book after its due date accrues a fine of $0.50/day late (partial days round up).
- A member with any unpaid fine balance is blocked from borrowing further books until it's paid down to zero (partial payments are allowed and reduce the balance, never below $0).

## Tech stack

Python 3.12 · Flask · SQLite (via the standard library `sqlite3` module, no ORM) · `unittest` for tests

## Project structure

```
library-api/
├── app/
│   ├── __init__.py     # App factory, per-request DB connection lifecycle
│   ├── database.py     # SQLite connection + schema
│   ├── models.py       # OOP domain classes + validation + business rules
│   ├── repository.py   # Data access layer (all SQL + cross-table rules)
│   └── routes.py       # Flask REST endpoints (thin HTTP layer)
├── tests/
│   ├── test_models.py      # Pure logic tests, no DB
│   └── test_repository.py  # SQL layer tests, temp DB per test
├── run.py               # Entry point
├── Procfile              # For deployment (gunicorn)
└── requirements.txt
```

## Running it locally

```bash
pip install -r requirements.txt
python run.py
```

The API starts on `http://127.0.0.1:5000`. It creates `library.db` in the project root on first run.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

34 tests, covering validation rules, fine calculation, borrowing restrictions, and the repository layer against a real (temporary) database.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/books` | Create a book |
| GET | `/books` | List all books |
| POST | `/members` | Create a member |
| GET | `/members` | List all members |
| POST | `/members/<id>/pay-fine` | Pay down a member's fine balance |
| POST | `/loans` | Borrow a book (validated) |
| GET | `/loans?member_id=&active=true` | List loans, optional filters |
| PATCH | `/loans/<id>/return` | Return a book (calculates fine if late) |
| GET | `/health` | Health check |

## Example

```bash
curl -X POST http://127.0.0.1:5000/books \
  -H "Content-Type: application/json" \
  -d '{"title":"Dune","author":"Frank Herbert","total_copies":2}'

curl -X POST http://127.0.0.1:5000/members \
  -H "Content-Type: application/json" \
  -d '{"name":"Alex Kim","email":"alex@example.com"}'

curl -X POST http://127.0.0.1:5000/loans \
  -H "Content-Type: application/json" \
  -d '{"book_id":1,"member_id":1}'

curl -X PATCH http://127.0.0.1:5000/loans/1/return
# On-time return -> fine_charged: 0.0
# Late return -> fine_charged reflects $0.50/day overdue, and the
# member's unpaid_fines balance increases by that amount

curl -X POST http://127.0.0.1:5000/loans \
  -H "Content-Type: application/json" \
  -d '{"book_id":1,"member_id":1}'
# -> 409 {"error": "Member 1 has unpaid fines ($1.00) and cannot borrow until they are paid"}
# (once the member above has an overdue fine on their account)
```

## A design decision worth explaining

The rule "block a member with unpaid fines" is deliberately strict — any balance above $0 blocks borrowing, not just balances over some threshold. This mirrors how most real library systems behave, and it keeps the rule trivial to state and test. `pay_fine()` allows partial payments, so a member isn't required to clear the whole balance in one transaction, but they do stay blocked until it reaches zero.
