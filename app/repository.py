"""
Data access layer. This is the only place that talks SQL, and it's also
where cross-table business rules live (e.g. borrowing checks touch both
the books and members tables, so that rule belongs here, not in routes.py).
"""
from datetime import datetime
from app.models import Book, Member, Loan, ValidationError


class RepositoryError(Exception):
    """Raised for business-rule violations at the data-access layer."""
    pass


def _row_to_book(row):
    return Book(
        title=row["title"], author=row["author"],
        total_copies=row["total_copies"], available_copies=row["available_copies"],
        book_id=row["id"],
    )


def _row_to_member(row):
    return Member(
        name=row["name"], email=row["email"],
        unpaid_fines=row["unpaid_fines"], member_id=row["id"],
    )


def _row_to_loan(row):
    return Loan(
        book_id=row["book_id"], member_id=row["member_id"],
        borrow_date=datetime.fromisoformat(row["borrow_date"]),
        due_date=datetime.fromisoformat(row["due_date"]),
        return_date=datetime.fromisoformat(row["return_date"]) if row["return_date"] else None,
        fine_charged=row["fine_charged"], loan_id=row["id"],
    )


# ---- Books ----

def create_book(conn, title, author, total_copies):
    book = Book(title=title, author=author, total_copies=total_copies)
    cur = conn.execute(
        "INSERT INTO books (title, author, total_copies, available_copies) VALUES (?, ?, ?, ?)",
        (book.title, book.author, book.total_copies, book.available_copies),
    )
    conn.commit()
    book.book_id = cur.lastrowid
    return book


def list_books(conn):
    rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
    return [_row_to_book(r) for r in rows]


def get_book(conn, book_id):
    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return _row_to_book(row) if row else None


# ---- Members ----

def create_member(conn, name, email):
    member = Member(name=name, email=email)
    try:
        cur = conn.execute(
            "INSERT INTO members (name, email, unpaid_fines) VALUES (?, ?, ?)",
            (member.name, member.email, member.unpaid_fines),
        )
    except Exception as e:
        if "UNIQUE" in str(e):
            raise RepositoryError(f"A member with email {member.email} already exists")
        raise
    conn.commit()
    member.member_id = cur.lastrowid
    return member


def list_members(conn):
    rows = conn.execute("SELECT * FROM members ORDER BY id").fetchall()
    return [_row_to_member(r) for r in rows]


def get_member(conn, member_id):
    row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    return _row_to_member(row) if row else None


def pay_fine(conn, member_id, amount):
    member = get_member(conn, member_id)
    if member is None:
        raise RepositoryError(f"Member {member_id} not found")
    member.pay_fine(amount)  # raises ValidationError if amount <= 0
    conn.execute(
        "UPDATE members SET unpaid_fines = ? WHERE id = ?",
        (member.unpaid_fines, member.member_id),
    )
    conn.commit()
    return member


# ---- Loans ----

def borrow_book(conn, book_id, member_id):
    """
    Cross-table rule enforced here, in one function, so the check-then-act
    sequence stays consistent: a book can't be borrowed unless it has an
    available copy AND the member has no unpaid fines.
    """
    book = get_book(conn, book_id)
    if book is None:
        raise RepositoryError(f"Book {book_id} not found")
    member = get_member(conn, member_id)
    if member is None:
        raise RepositoryError(f"Member {member_id} not found")

    if not book.has_available_copy():
        raise RepositoryError(f"Book '{book.title}' has no available copies")
    if member.is_blocked():
        raise RepositoryError(
            f"Member {member_id} has unpaid fines (${member.unpaid_fines:.2f}) "
            "and cannot borrow until they are paid"
        )

    loan = Loan(book_id=book_id, member_id=member_id)
    cur = conn.execute(
        "INSERT INTO loans (book_id, member_id, borrow_date, due_date, return_date, fine_charged) "
        "VALUES (?, ?, ?, ?, NULL, 0.0)",
        (loan.book_id, loan.member_id, loan.borrow_date.isoformat(), loan.due_date.isoformat()),
    )
    conn.execute(
        "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
        (book_id,),
    )
    conn.commit()
    loan.loan_id = cur.lastrowid
    return loan


def list_loans(conn, member_id=None, active_only=False):
    query = "SELECT * FROM loans WHERE 1=1"
    params = []
    if member_id is not None:
        query += " AND member_id = ?"
        params.append(member_id)
    if active_only:
        query += " AND return_date IS NULL"
    query += " ORDER BY id"
    rows = conn.execute(query, params).fetchall()
    return [_row_to_loan(r) for r in rows]


def get_loan(conn, loan_id):
    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    return _row_to_loan(row) if row else None


def return_book(conn, loan_id, return_date=None):
    loan = get_loan(conn, loan_id)
    if loan is None:
        raise RepositoryError(f"Loan {loan_id} not found")
    if not loan.is_active():
        raise RepositoryError(f"Loan {loan_id} has already been returned")

    return_date = return_date or datetime.utcnow()
    fine = loan.calculate_fine(return_date)

    loan.return_date = return_date
    loan.fine_charged = fine

    conn.execute(
        "UPDATE loans SET return_date = ?, fine_charged = ? WHERE id = ?",
        (loan.return_date.isoformat(), loan.fine_charged, loan_id),
    )
    conn.execute(
        "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
        (loan.book_id,),
    )
    if fine > 0:
        conn.execute(
            "UPDATE members SET unpaid_fines = unpaid_fines + ? WHERE id = ?",
            (fine, loan.member_id),
        )
    conn.commit()
    return loan
