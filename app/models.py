"""
Domain classes for the Library Management System.

These classes hold validation and business rules with zero dependency on
Flask or the database, so they're fast to unit test in isolation.
"""
from datetime import datetime, timedelta

LOAN_PERIOD_DAYS = 14
FINE_RATE_PER_DAY = 0.50


class ValidationError(Exception):
    """Raised when domain data fails validation."""
    pass


class Book:
    def __init__(self, title, author, total_copies, available_copies=None, book_id=None):
        if not title or not title.strip():
            raise ValidationError("Book title is required")
        if not author or not author.strip():
            raise ValidationError("Book author is required")
        if not isinstance(total_copies, int) or total_copies < 1:
            raise ValidationError("total_copies must be a positive integer")

        self.book_id = book_id
        self.title = title.strip()
        self.author = author.strip()
        self.total_copies = total_copies
        self.available_copies = (
            available_copies if available_copies is not None else total_copies
        )

        if self.available_copies < 0 or self.available_copies > self.total_copies:
            raise ValidationError("available_copies must be between 0 and total_copies")

    def has_available_copy(self):
        return self.available_copies > 0

    def to_dict(self):
        return {
            "id": self.book_id,
            "title": self.title,
            "author": self.author,
            "total_copies": self.total_copies,
            "available_copies": self.available_copies,
        }


class Member:
    def __init__(self, name, email, unpaid_fines=0.0, member_id=None):
        if not name or not name.strip():
            raise ValidationError("Member name is required")
        if not email or "@" not in email:
            raise ValidationError("A valid email is required")
        if unpaid_fines < 0:
            raise ValidationError("unpaid_fines cannot be negative")

        self.member_id = member_id
        self.name = name.strip()
        self.email = email.strip().lower()
        self.unpaid_fines = round(unpaid_fines, 2)

    def is_blocked(self):
        """A member with any unpaid fine balance is blocked from borrowing."""
        return self.unpaid_fines > 0

    def apply_fine(self, amount):
        if amount < 0:
            raise ValidationError("Fine amount cannot be negative")
        self.unpaid_fines = round(self.unpaid_fines + amount, 2)

    def pay_fine(self, amount):
        """Reduce the unpaid balance, never below zero. Partial payments allowed."""
        if amount <= 0:
            raise ValidationError("Payment amount must be positive")
        self.unpaid_fines = round(max(0.0, self.unpaid_fines - amount), 2)

    def to_dict(self):
        return {
            "id": self.member_id,
            "name": self.name,
            "email": self.email,
            "unpaid_fines": self.unpaid_fines,
        }


class Loan:
    def __init__(self, book_id, member_id, borrow_date=None, due_date=None,
                 return_date=None, fine_charged=0.0, loan_id=None):
        self.loan_id = loan_id
        self.book_id = book_id
        self.member_id = member_id
        self.borrow_date = borrow_date or datetime.utcnow()
        self.due_date = due_date or (self.borrow_date + timedelta(days=LOAN_PERIOD_DAYS))
        self.return_date = return_date
        self.fine_charged = fine_charged

    def is_active(self):
        return self.return_date is None

    def is_overdue(self, as_of=None):
        as_of = as_of or datetime.utcnow()
        return self.is_active() and as_of > self.due_date

    def calculate_fine(self, return_date=None):
        """
        Pure function: how much fine is owed if the book is returned on
        `return_date` (defaults to now). $0.50/day for each day past due_date,
        rounded up to the nearest whole day. Zero if returned on time.
        """
        return_date = return_date or datetime.utcnow()
        if return_date <= self.due_date:
            return 0.0

        overdue_seconds = (return_date - self.due_date).total_seconds()
        overdue_days = int(overdue_seconds // 86400)
        if overdue_seconds % 86400 > 0:
            overdue_days += 1

        return round(overdue_days * FINE_RATE_PER_DAY, 2)

    def to_dict(self):
        return {
            "id": self.loan_id,
            "book_id": self.book_id,
            "member_id": self.member_id,
            "borrow_date": self.borrow_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "fine_charged": self.fine_charged,
            "active": self.is_active(),
        }
