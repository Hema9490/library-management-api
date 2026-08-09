from flask import Blueprint, jsonify, request, current_app

from app import repository as repo
from app.models import ValidationError
from app.repository import RepositoryError

bp = Blueprint("api", __name__)


def db():
    return current_app.config["get_conn"]()


@bp.get("/")
def home():
    return jsonify({
        "status": "ok",
        "message": "Library Management API is running.",
        "health_check": "/health"
    })


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


# ---- Books ----

@bp.post("/books")
def create_book():
    data = request.get_json(force=True, silent=True) or {}
    try:
        book = repo.create_book(
            db(), data.get("title"), data.get("author"), data.get("total_copies")
        )
        return jsonify(book.to_dict()), 201
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 400


@bp.get("/books")
def get_books():
    books = repo.list_books(db())
    return jsonify([b.to_dict() for b in books])


# ---- Members ----

@bp.post("/members")
def create_member():
    data = request.get_json(force=True, silent=True) or {}
    try:
        member = repo.create_member(db(), data.get("name"), data.get("email"))
        return jsonify(member.to_dict()), 201
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 400


@bp.get("/members")
def get_members():
    members = repo.list_members(db())
    return jsonify([m.to_dict() for m in members])


@bp.post("/members/<int:member_id>/pay-fine")
def pay_member_fine(member_id):
    data = request.get_json(force=True, silent=True) or {}
    try:
        member = repo.pay_fine(db(), member_id, data.get("amount", 0))
        return jsonify(member.to_dict())
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 400


# ---- Loans ----

@bp.post("/loans")
def create_loan():
    data = request.get_json(force=True, silent=True) or {}
    try:
        loan = repo.borrow_book(db(), data.get("book_id"), data.get("member_id"))
        return jsonify(loan.to_dict()), 201
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 409


@bp.get("/loans")
def get_loans():
    member_id = request.args.get("member_id", type=int)
    active = request.args.get("active", type=str)
    active_only = active is not None and active.lower() == "true"
    loans = repo.list_loans(db(), member_id=member_id, active_only=active_only)
    return jsonify([l.to_dict() for l in loans])


@bp.patch("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    try:
        loan = repo.return_book(db(), loan_id)
        return jsonify(loan.to_dict())
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 400