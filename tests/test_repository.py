import unittest
import os
import tempfile

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import get_connection, init_db
from app import repository as repo
from app.repository import RepositoryError
from app.models import ValidationError


class TestRepository(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(self.db_path)
        self.conn = get_connection(self.db_path)

    def tearDown(self):
        self.conn.close()
        os.remove(self.db_path)

    def test_create_and_list_books(self):
        repo.create_book(self.conn, "Dune", "Frank Herbert", 2)
        books = repo.list_books(self.conn)
        self.assertEqual(len(books), 1)
        self.assertEqual(books[0].available_copies, 2)

    def test_create_and_list_members(self):
        repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        members = repo.list_members(self.conn)
        self.assertEqual(len(members), 1)
        self.assertEqual(members[0].email, "alex@example.com")

    def test_duplicate_member_email_rejected(self):
        repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        with self.assertRaises(RepositoryError):
            repo.create_member(self.conn, "Someone Else", "alex@example.com")

    def test_borrow_book_decrements_available_copies(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 2)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        repo.borrow_book(self.conn, book.book_id, member.member_id)
        refreshed = repo.get_book(self.conn, book.book_id)
        self.assertEqual(refreshed.available_copies, 1)

    def test_borrow_book_with_no_copies_available_fails(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        m1 = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        m2 = repo.create_member(self.conn, "Sam Lee", "sam@example.com")
        repo.borrow_book(self.conn, book.book_id, m1.member_id)
        with self.assertRaises(RepositoryError):
            repo.borrow_book(self.conn, book.book_id, m2.member_id)

    def test_member_with_unpaid_fine_cannot_borrow(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 2)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        self.conn.execute(
            "UPDATE members SET unpaid_fines = 1.0 WHERE id = ?", (member.member_id,)
        )
        self.conn.commit()
        with self.assertRaises(RepositoryError):
            repo.borrow_book(self.conn, book.book_id, member.member_id)

    def test_return_book_on_time_charges_no_fine(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        loan = repo.borrow_book(self.conn, book.book_id, member.member_id)
        returned = repo.return_book(self.conn, loan.loan_id, return_date=loan.due_date)
        self.assertEqual(returned.fine_charged, 0.0)

    def test_return_book_increments_available_copies(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        loan = repo.borrow_book(self.conn, book.book_id, member.member_id)
        repo.return_book(self.conn, loan.loan_id)
        refreshed = repo.get_book(self.conn, book.book_id)
        self.assertEqual(refreshed.available_copies, 1)

    def test_late_return_charges_fine_and_updates_member_balance(self):
        from datetime import timedelta
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        loan = repo.borrow_book(self.conn, book.book_id, member.member_id)
        late_date = loan.due_date + timedelta(days=2)
        returned = repo.return_book(self.conn, loan.loan_id, return_date=late_date)
        self.assertEqual(returned.fine_charged, 1.0)
        refreshed_member = repo.get_member(self.conn, member.member_id)
        self.assertEqual(refreshed_member.unpaid_fines, 1.0)

    def test_returning_already_returned_loan_fails(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        loan = repo.borrow_book(self.conn, book.book_id, member.member_id)
        repo.return_book(self.conn, loan.loan_id)
        with self.assertRaises(RepositoryError):
            repo.return_book(self.conn, loan.loan_id)

    def test_pay_fine_reduces_member_balance(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 1)
        member = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        self.conn.execute(
            "UPDATE members SET unpaid_fines = 5.0 WHERE id = ?", (member.member_id,)
        )
        self.conn.commit()
        updated = repo.pay_fine(self.conn, member.member_id, 2.0)
        self.assertEqual(updated.unpaid_fines, 3.0)

    def test_list_loans_filters_by_member_and_active(self):
        book = repo.create_book(self.conn, "Dune", "Frank Herbert", 2)
        m1 = repo.create_member(self.conn, "Alex Kim", "alex@example.com")
        m2 = repo.create_member(self.conn, "Sam Lee", "sam@example.com")
        loan1 = repo.borrow_book(self.conn, book.book_id, m1.member_id)
        repo.borrow_book(self.conn, book.book_id, m2.member_id)
        repo.return_book(self.conn, loan1.loan_id)

        all_loans = repo.list_loans(self.conn)
        self.assertEqual(len(all_loans), 2)

        m1_loans = repo.list_loans(self.conn, member_id=m1.member_id)
        self.assertEqual(len(m1_loans), 1)

        active_loans = repo.list_loans(self.conn, active_only=True)
        self.assertEqual(len(active_loans), 1)
        self.assertEqual(active_loans[0].member_id, m2.member_id)


if __name__ == "__main__":
    unittest.main()
