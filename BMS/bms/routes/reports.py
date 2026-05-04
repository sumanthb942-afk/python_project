import csv
from io import StringIO
from decimal import Decimal

from flask import Blueprint, Response, render_template
from flask_login import login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Account, Transaction, User
from ..security import permission_required


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("")
@login_required
@permission_required("EXPORT_REPORTS")
def index():
    total_customers = User.query.filter_by(role="customer").count()
    total_staff = User.query.filter(User.role != "customer").count()
    active_accounts = Account.query.filter_by(status="active").count()
    frozen_accounts = Account.query.filter_by(status="frozen").count()
    closed_accounts = Account.query.filter_by(status="closed").count()
    total_balance = db.session.query(func.coalesce(func.sum(Account.balance), 0)).scalar() or Decimal("0.00")
    transaction_count = Transaction.query.count()
    largest_accounts = Account.query.order_by(Account.balance.desc()).limit(8).all()
    return render_template(
        "reports/index.html",
        total_customers=total_customers,
        total_staff=total_staff,
        active_accounts=active_accounts,
        frozen_accounts=frozen_accounts,
        closed_accounts=closed_accounts,
        total_balance=total_balance,
        transaction_count=transaction_count,
        largest_accounts=largest_accounts,
    )


@reports_bp.route("/transactions.csv")
@login_required
@permission_required("EXPORT_REPORTS")
def transactions_csv():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "reference", "type", "amount", "balance_after", "from_account", "to_account", "performed_by", "note"])
    for t in Transaction.query.order_by(Transaction.created_at.desc()).all():
        writer.writerow([
            t.created_at.isoformat(),
            t.reference,
            t.transaction_type,
            str(t.amount),
            str(t.balance_after),
            t.from_account.account_number if t.from_account else "",
            t.to_account.account_number if t.to_account else "",
            t.performed_by.email if t.performed_by else "",
            t.note or "",
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=securebank_transactions.csv"},
    )


@reports_bp.route("/accounts.csv")
@login_required
@permission_required("EXPORT_REPORTS")
def accounts_csv():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["account_number", "customer", "email", "type", "status", "balance", "created_at"])
    for account in Account.query.join(User, Account.owner_id == User.id).order_by(Account.created_at.desc()).all():
        writer.writerow([
            account.account_number,
            account.owner.name,
            account.owner.email,
            account.account_type,
            account.status,
            str(account.balance),
            account.created_at.isoformat(),
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=securebank_accounts.csv"},
    )
