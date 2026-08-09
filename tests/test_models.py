import unittest
from datetime import datetime, timedelta

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models import Book, Member, Loan, ValidationError, LOAN_PERIOD_DAYS


class TestBook(unittest.TestCase):
    def test_create_valid_book(self):
        b = Book(title="Dune", author="Frank Herbert", total_copies=3)
        self.assertEqual(b.available_copies, 3)
        self.assertTrue(b.has_available_copy())

    def test_empty_title_rejected(self):
        with self.assertRaises(ValidationError):
            Book(title="  ", author="Frank Herbert", total_copies=1)

    def test_empty_author_rejected(self):
        with self.assertRaises(ValidationError):
            Book(title="Dune", author="", total_copies=1)

    def test_non_positive_total_copies_rejected(self):
        with self.assertRaises(ValidationError):
            Book(title="Dune", author="Frank Herbert", total_copies=0)

    def test_available_copies_cannot_exceed_total(self):
        with self.assertRaises(ValidationError):
            Book(title="Dune", author="Frank Herbert", total_copies=2, available_copies=5)

    def test_no_available_copy(self):
        b = Book(title="Dune", author="Frank Herbert", total_copies=1, available_copies=0)
        self.assertFalse(b.has_available_copy())


class TestMember(unittest.TestCase):
    def test_create_valid_member(self):
        m = Member(name="Alex Kim", email="alex@example.com")
        self.assertFalse(m.is_blocked())

    def test_invalid_email_rejected(self):
        with self.assertRaises(ValidationError):
            Member(name="Alex Kim", email="not-an-email")

    def test_empty_name_rejected(self):
        with self.assertRaises(ValidationError):
            Member(name="", email="alex@example.com")

    def test_member_with_fines_is_blocked(self):
        m = Member(name="Alex Kim", email="alex@example.com", unpaid_fines=1.5)
        self.assertTrue(m.is_blocked())

    def test_apply_fine_increases_balance(self):
        m = Member(name="Alex Kim", email="alex@example.com")
        m.apply_fine(2.0)
        self.assertEqual(m.unpaid_fines, 2.0)
        self.assertTrue(m.is_blocked())

    def test_pay_fine_reduces_balance(self):
        m = Member(name="Alex Kim", email="alex@example.com", unpaid_fines=5.0)
        m.pay_fine(2.0)
        self.assertEqual(m.unpaid_fines, 3.0)

    def test_pay_fine_never_goes_negative(self):
        m = Member(name="Alex Kim", email="alex@example.com", unpaid_fines=1.0)
        m.pay_fine(10.0)
        self.assertEqual(m.unpaid_fines, 0.0)
        self.assertFalse(m.is_blocked())

    def test_pay_fine_rejects_non_positive_amount(self):
        m = Member(name="Alex Kim", email="alex@example.com", unpaid_fines=1.0)
        with self.assertRaises(ValidationError):
            m.pay_fine(0)
        with self.assertRaises(ValidationError):
            m.pay_fine(-5)

    def test_apply_fine_rejects_negative_amount(self):
        m = Member(name="Alex Kim", email="alex@example.com")
        with self.assertRaises(ValidationError):
            m.apply_fine(-1)


class TestLoan(unittest.TestCase):
    def test_default_loan_period_is_14_days(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        self.assertEqual(loan.due_date, borrow + timedelta(days=LOAN_PERIOD_DAYS))

    def test_on_time_return_has_no_fine(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        fine = loan.calculate_fine(return_date=loan.due_date)
        self.assertEqual(fine, 0.0)

    def test_late_return_accrues_fine(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        late_return = loan.due_date + timedelta(days=3)
        fine = loan.calculate_fine(return_date=late_return)
        self.assertEqual(fine, 1.50)  # 3 days * $0.50

    def test_partial_day_overdue_rounds_up(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        late_return = loan.due_date + timedelta(hours=1)
        fine = loan.calculate_fine(return_date=late_return)
        self.assertEqual(fine, 0.50)  # rounds up to 1 day

    def test_is_active_true_until_returned(self):
        loan = Loan(book_id=1, member_id=1)
        self.assertTrue(loan.is_active())
        loan.return_date = datetime.utcnow()
        self.assertFalse(loan.is_active())

    def test_is_overdue(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        self.assertTrue(loan.is_overdue(as_of=loan.due_date + timedelta(days=1)))
        self.assertFalse(loan.is_overdue(as_of=loan.due_date - timedelta(days=1)))

    def test_returned_loan_is_not_overdue(self):
        borrow = datetime(2026, 1, 1)
        loan = Loan(book_id=1, member_id=1, borrow_date=borrow)
        loan.return_date = loan.due_date + timedelta(days=5)
        self.assertFalse(loan.is_overdue(as_of=datetime(2027, 1, 1)))


if __name__ == "__main__":
    unittest.main()
