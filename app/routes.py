from flask import Blueprint, jsonify, request, current_app, Response
from app import repository as repo
from app.models import ValidationError
from app.repository import RepositoryError
bp = Blueprint("api", __name__)
def db():
    return current_app.config["get_conn"]()

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Library Management</title>
<style>
  :root{
    --bg:#f6f1e6;
    --panel:#fffdf8;
    --border:#dcd3bd;
    --border-strong:#c7bb9c;
    --text:#2c2617;
    --text-dim:#7a715a;
    --spine:#7a3b2e;
    --spine-dim:#c98d7c;
    --green:#3f6b47;
    --green-bg:#e5efe4;
    --red:#a3372c;
    --red-bg:#f6e6e2;
    --amber:#8a5a1e;
    --amber-bg:#f3e6cf;
    --mono: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    --serif: Georgia, 'Times New Roman', serif;
    --sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  }
  *{box-sizing:border-box;}
  body{
    margin:0;
    background:var(--bg);
    color:var(--text);
    font-family:var(--sans);
    font-size:14px;
    line-height:1.5;
  }
  header{
    border-bottom:2px solid var(--spine);
    padding:22px 28px;
    display:flex;
    align-items:baseline;
    justify-content:space-between;
    flex-wrap:wrap;
    gap:8px;
    background:var(--panel);
  }
  header h1{
    font-family:var(--serif);
    font-size:22px;
    font-weight:700;
    margin:0;
    color:var(--spine);
  }
  header .tag{
    font-family:var(--mono);
    font-size:11px;
    color:var(--text-dim);
    margin-left:10px;
  }
  #health{
    font-family:var(--mono);
    font-size:12px;
    display:flex;
    align-items:center;
    gap:6px;
  }
  #health .dot{width:7px;height:7px;border-radius:50%;background:var(--text-dim);}
  #health.up .dot{background:var(--green);}
  #health.down .dot{background:var(--red);}

  main{
    max-width:1100px;
    margin:0 auto;
    padding:24px 28px 60px;
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:22px;
  }
  @media (max-width: 840px){ main{grid-template-columns:1fr;} }

  section{
    background:var(--panel);
    border:1px solid var(--border);
    border-radius:3px;
    padding:16px 18px;
    margin-bottom:20px;
  }
  h2{
    font-family:var(--serif);
    font-size:15px;
    margin:0 0 12px;
    color:var(--spine);
    border-bottom:1px solid var(--border);
    padding-bottom:8px;
  }
  label{display:block; font-size:12px; color:var(--text-dim); margin:10px 0 4px;}
  label:first-of-type{margin-top:0;}
  input, select{
    width:100%;
    background:#fffef9;
    border:1px solid var(--border-strong);
    color:var(--text);
    padding:8px 10px;
    border-radius:3px;
    font-family:var(--sans);
    font-size:13px;
  }
  input:focus, select:focus{outline:none; border-color:var(--spine);}
  button{
    background:var(--spine);
    color:#fff8f0;
    border:none;
    font-weight:600;
    padding:9px 14px;
    border-radius:3px;
    cursor:pointer;
    font-size:13px;
    margin-top:12px;
  }
  button:hover{background:#8f4636;}
  button.secondary{
    background:transparent;
    color:var(--spine);
    border:1px solid var(--spine-dim);
    font-weight:600;
    margin-top:0;
    padding:5px 10px;
    font-size:12px;
  }
  button.secondary:hover{background:var(--amber-bg);}
  .err{color:var(--red); font-size:12px; margin-top:8px; font-family:var(--mono);}
  .ok{color:var(--green); font-size:12px; margin-top:8px; font-family:var(--mono);}

  .card-row{
    border-bottom:1px solid var(--border);
    padding:10px 0;
  }
  .card-row:last-child{border-bottom:none;}
  .card-top{
    display:flex;
    justify-content:space-between;
    align-items:baseline;
    gap:10px;
  }
  .card-title{font-weight:600; font-size:13.5px;}
  .card-sub{font-size:12px; color:var(--text-dim); margin-top:2px;}
  .card-id{font-family:var(--mono); font-size:11px; color:var(--text-dim);}

  .pill{
    font-family:var(--mono);
    font-size:10.5px;
    padding:2px 8px;
    border-radius:9px;
    white-space:nowrap;
  }
  .pill.avail{background:var(--green-bg); color:var(--green);}
  .pill.none{background:var(--red-bg); color:var(--red);}
  .pill.fine{background:var(--amber-bg); color:var(--amber);}
  .pill.clear{background:var(--green-bg); color:var(--green);}

  .empty{color:var(--text-dim); font-size:13px; padding:10px 0;}

  .inline-form{
    display:flex;
    gap:6px;
    margin-top:8px;
  }
  .inline-form input{flex:1; font-size:12px; padding:6px 8px;}
  .inline-form button{margin-top:0; padding:6px 10px; font-size:12px;}

  .loan{
    border:1px solid var(--border);
    border-radius:3px;
    padding:10px 12px;
    margin-bottom:8px;
  }
  .loan-top{
    display:flex;
    justify-content:space-between;
    gap:10px;
    align-items:flex-start;
  }
  .full-width{grid-column:1 / -1;}
</style>
</head>
<body>

<header>
  <div>
    <span style="display:inline-flex; align-items:baseline;">
      <h1>Library Management</h1>
      <span class="tag">/api dashboard</span>
    </span>
  </div>
  <div id="health"><span class="dot"></span><span id="health-text">checking...</span></div>
</header>

<main>
  <div>
    <section>
      <h2>Add a book</h2>
      <label for="book-title">Title</label>
      <input id="book-title" placeholder="Dune">
      <label for="book-author">Author</label>
      <input id="book-author" placeholder="Frank Herbert">
      <label for="book-copies">Total copies</label>
      <input id="book-copies" type="number" min="1" value="1">
      <button onclick="createBook()">Add book</button>
      <div id="book-msg"></div>
    </section>

    <section>
      <h2>Books</h2>
      <div id="book-list"><div class="empty">Loading...</div></div>
    </section>
  </div>

  <div>
    <section>
      <h2>Add a member</h2>
      <label for="mem-name">Name</label>
      <input id="mem-name" placeholder="Alex Kim">
      <label for="mem-email">Email</label>
      <input id="mem-email" placeholder="alex@example.com">
      <button onclick="createMember()">Add member</button>
      <div id="mem-msg"></div>
    </section>

    <section>
      <h2>Members</h2>
      <div id="mem-list"><div class="empty">Loading...</div></div>
    </section>
  </div>

  <section class="full-width">
    <h2>Borrow a book</h2>
    <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:flex-end;">
      <div style="flex:1; min-width:180px;">
        <label for="loan-book">Book</label>
        <select id="loan-book"></select>
      </div>
      <div style="flex:1; min-width:180px;">
        <label for="loan-member">Member</label>
        <select id="loan-member"></select>
      </div>
      <button onclick="createLoan()">Borrow</button>
    </div>
    <div id="loan-msg"></div>
  </section>

  <section class="full-width">
    <h2>Loans</h2>
    <div class="inline-form" style="margin-bottom:12px;">
      <select id="loan-filter" style="max-width:200px;">
        <option value="true">Active loans</option>
        <option value="">All loans</option>
      </select>
      <button class="secondary" onclick="loadLoans()">Refresh</button>
    </div>
    <div id="loan-list"><div class="empty">Loading...</div></div>
  </section>
</main>

<script>
const API = '';

async function api(path, opts) {
  const res = await fetch(API + path, Object.assign({
    headers: {'Content-Type': 'application/json'}
  }, opts));
  let body = null;
  try { body = await res.json(); } catch (e) {}
  if (!res.ok) {
    const msg = (body && body.error) ? body.error : ('Request failed (' + res.status + ')');
    throw new Error(msg);
  }
  return body;
}

let books = [];
let members = [];

async function checkHealth() {
  const el = document.getElementById('health');
  const txt = document.getElementById('health-text');
  try {
    await api('/health');
    el.className = 'up';
    txt.textContent = 'API online';
  } catch (e) {
    el.className = 'down';
    txt.textContent = 'API unreachable';
  }
}

async function loadBooks() {
  const list = document.getElementById('book-list');
  try {
    books = await api('/books');
  } catch (e) {
    list.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
    return;
  }
  if (!books.length) {
    list.innerHTML = '<div class="empty">No books yet. Add one to get started.</div>';
  } else {
    list.innerHTML = books.map(b => {
      const avail = (b.available_copies !== undefined) ? b.available_copies : b.availableCopies;
      const total = (b.total_copies !== undefined) ? b.total_copies : b.totalCopies;
      const isAvail = avail > 0;
      return (
        '<div class="card-row">' +
          '<div class="card-top">' +
            '<div>' +
              '<div class="card-title">' + escapeHtml(b.title) + '</div>' +
              '<div class="card-sub">' + escapeHtml(b.author || '') + ' &middot; <span class="card-id">#' + b.id + '</span></div>' +
            '</div>' +
            '<span class="pill ' + (isAvail ? 'avail' : 'none') + '">' + avail + ' / ' + total + ' available</span>' +
          '</div>' +
        '</div>'
      );
    }).join('');
  }

  const loanSel = document.getElementById('loan-book');
  loanSel.innerHTML = books.map(b => '<option value="' + b.id + '">' + escapeHtml(b.title) + ' (#' + b.id + ')</option>').join('');
}

async function loadMembers() {
  const list = document.getElementById('mem-list');
  try {
    members = await api('/members');
  } catch (e) {
    list.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
    return;
  }
  if (!members.length) {
    list.innerHTML = '<div class="empty">No members yet. Add one to get started.</div>';
  } else {
    list.innerHTML = members.map(m => {
      const fines = (m.unpaid_fines !== undefined) ? m.unpaid_fines : (m.unpaidFines || 0);
      const hasFine = fines > 0;
      return (
        '<div class="card-row">' +
          '<div class="card-top">' +
            '<div>' +
              '<div class="card-title">' + escapeHtml(m.name) + '</div>' +
              '<div class="card-sub">' + escapeHtml(m.email || '') + ' &middot; <span class="card-id">#' + m.id + '</span></div>' +
            '</div>' +
            '<span class="pill ' + (hasFine ? 'fine' : 'clear') + '">$' + Number(fines).toFixed(2) + ' owed</span>' +
          '</div>' +
          (hasFine ?
            '<div class="inline-form">' +
              '<input id="pay-amount-' + m.id + '" type="number" step="0.01" min="0" placeholder="Amount">' +
              '<button class="secondary" onclick="payFine(' + m.id + ')">Pay fine</button>' +
            '</div>' +
            '<div id="pay-msg-' + m.id + '"></div>'
            : '') +
        '</div>'
      );
    }).join('');
  }

  const loanSel = document.getElementById('loan-member');
  loanSel.innerHTML = members.map(m => '<option value="' + m.id + '">' + escapeHtml(m.name) + ' (#' + m.id + ')</option>').join('');
}

async function createBook() {
  const title = document.getElementById('book-title').value.trim();
  const author = document.getElementById('book-author').value.trim();
  const total_copies = parseInt(document.getElementById('book-copies').value, 10) || 1;
  const msg = document.getElementById('book-msg');
  msg.innerHTML = '';
  if (!title) { msg.innerHTML = '<div class="err">Title is required.</div>'; return; }
  try {
    await api('/books', { method: 'POST', body: JSON.stringify({ title, author, total_copies }) });
    document.getElementById('book-title').value = '';
    document.getElementById('book-author').value = '';
    document.getElementById('book-copies').value = '1';
    msg.innerHTML = '<div class="ok">Book added.</div>';
    await loadBooks();
  } catch (e) {
    msg.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
  }
}

async function createMember() {
  const name = document.getElementById('mem-name').value.trim();
  const email = document.getElementById('mem-email').value.trim();
  const msg = document.getElementById('mem-msg');
  msg.innerHTML = '';
  if (!name) { msg.innerHTML = '<div class="err">Name is required.</div>'; return; }
  try {
    await api('/members', { method: 'POST', body: JSON.stringify({ name, email }) });
    document.getElementById('mem-name').value = '';
    document.getElementById('mem-email').value = '';
    msg.innerHTML = '<div class="ok">Member added.</div>';
    await loadMembers();
  } catch (e) {
    msg.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
  }
}

async function createLoan() {
  const book_id = parseInt(document.getElementById('loan-book').value, 10);
  const member_id = parseInt(document.getElementById('loan-member').value, 10);
  const msg = document.getElementById('loan-msg');
  msg.innerHTML = '';
  if (!book_id || !member_id) { msg.innerHTML = '<div class="err">Add a book and a member first.</div>'; return; }
  try {
    await api('/loans', { method: 'POST', body: JSON.stringify({ book_id, member_id }) });
    msg.innerHTML = '<div class="ok">Book borrowed.</div>';
    await Promise.all([loadBooks(), loadLoans()]);
  } catch (e) {
    msg.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
  }
}

async function payFine(memberId) {
  const input = document.getElementById('pay-amount-' + memberId);
  const amount = parseFloat(input.value);
  const msg = document.getElementById('pay-msg-' + memberId);
  msg.innerHTML = '';
  if (!amount || amount <= 0) { msg.innerHTML = '<div class="err">Enter a positive amount.</div>'; return; }
  try {
    await api('/members/' + memberId + '/pay-fine', { method: 'POST', body: JSON.stringify({ amount }) });
    await loadMembers();
  } catch (e) {
    msg.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
  }
}

async function loadLoans() {
  const list = document.getElementById('loan-list');
  const active = document.getElementById('loan-filter').value;
  const params = new URLSearchParams();
  if (active) params.set('active', active);
  const qs = params.toString() ? ('?' + params.toString()) : '';

  let loans;
  try {
    loans = await api('/loans' + qs);
  } catch (e) {
    list.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
    return;
  }
  if (!loans.length) {
    list.innerHTML = '<div class="empty">No loans match this filter.</div>';
    return;
  }
  list.innerHTML = loans.map(l => {
    const returned = !!(l.returned_at || l.return_date || l.returned);
    return (
      '<div class="loan">' +
        '<div class="loan-top">' +
          '<div>' +
            '<div class="card-sub"><span class="card-id">Loan #' + l.id + '</span> &middot; Book #' + l.book_id + ' &middot; Member #' + l.member_id + '</div>' +
          '</div>' +
          (returned
            ? '<span class="pill clear">returned</span>'
            : '<button class="secondary" onclick="returnLoan(' + l.id + ')">Return</button>') +
        '</div>' +
        (l.fine_charged ? '<div class="card-sub" style="margin-top:6px;">Fine charged: $' + Number(l.fine_charged).toFixed(2) + '</div>' : '') +
        '<div id="return-msg-' + l.id + '"></div>' +
      '</div>'
    );
  }).join('');
}

async function returnLoan(loanId) {
  const msgEl = document.getElementById('return-msg-' + loanId);
  try {
    const result = await api('/loans/' + loanId + '/return', { method: 'PATCH' });
    if (msgEl) {
      const fine = result && result.fine_charged;
      msgEl.innerHTML = '<div class="ok">Returned' + (fine ? (' — fine charged: $' + Number(fine).toFixed(2)) : '') + '</div>';
    }
    await Promise.all([loadBooks(), loadMembers(), loadLoans()]);
  } catch (e) {
    if (msgEl) msgEl.innerHTML = '<div class="err">' + escapeHtml(e.message) + '</div>';
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str == null ? '' : String(str);
  return div.innerHTML;
}

document.getElementById('loan-filter').addEventListener('change', loadLoans);

(async function init() {
  await checkHealth();
  await Promise.all([loadBooks(), loadMembers()]);
  await loadLoans();
})();
</script>

</body>
</html>
"""

@bp.get("/")
def home():
    return Response(DASHBOARD_HTML, mimetype="text/html")
@bp.get("/health")
def health():
    return jsonify({"status": "ok"})
# ---- Books ----
@bp.post("/books")
def create_book():
    data = request.get_json(force=True, silent=True) or {}
    try:
        book = repo.create_book(
            db(),
            data.get("title"),
            data.get("author"),
            data.get("total_copies")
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
        member = repo.create_member(
            db(),
            data.get("name"),
            data.get("email")
        )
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
        member = repo.pay_fine(
            db(),
            member_id,
            data.get("amount", 0)
        )
        return jsonify(member.to_dict())
    except (ValidationError, RepositoryError) as e:
        return jsonify({"error": str(e)}), 400
# ---- Loans ----
@bp.post("/loans")
def create_loan():
    data = request.get_json(force=True, silent=True) or {}
    try:
        loan = repo.borrow_book(
            db(),
            data.get("book_id"),
            data.get("member_id")
        )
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
