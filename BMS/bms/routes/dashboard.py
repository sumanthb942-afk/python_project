from decimal import Decimal

from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from ..extensions import db
from ..models import Account, AuditLog, Transaction, User
from ..permissions import ROLE_DESCRIPTIONS, PERMISSION_LABELS


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("")
@login_required
def index():
    if current_user.has_permission("VIEW_ALL_ACCOUNTS"):
        total_users = User.query.count()
        total_accounts = Account.query.count()
        active_accounts = Account.query.filter_by(status="active").count()
        total_balance = db.session.query(func.coalesce(func.sum(Account.balance), 0)).scalar() or Decimal("0.00")
        recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(8).all()
        recent_audits = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(6).all()
        return render_template(
            "dashboard.html",
            total_users=total_users,
            total_accounts=total_accounts,
            active_accounts=active_accounts,
            total_balance=total_balance,
            recent_transactions=recent_transactions,
            recent_audits=recent_audits,
            role_description=ROLE_DESCRIPTIONS.get(current_user.role),
            permission_labels=PERMISSION_LABELS,
        )

    my_accounts = current_user.accounts.order_by(Account.created_at.desc()).all()
    account_ids = [account.id for account in my_accounts]
    total_balance = sum((account.balance for account in my_accounts), Decimal("0.00"))
    recent_transactions = []
    if account_ids:
        recent_transactions = (
            Transaction.query.filter(or_(Transaction.from_account_id.in_(account_ids), Transaction.to_account_id.in_(account_ids)))
            .order_by(Transaction.created_at.desc())
            .limit(8)
            .all()
        )
    return render_template(
        "dashboard.html",
        my_accounts=my_accounts,
        total_balance=total_balance,
        recent_transactions=recent_transactions,
        role_description=ROLE_DESCRIPTIONS.get(current_user.role),
        permission_labels=PERMISSION_LABELS,
    )
