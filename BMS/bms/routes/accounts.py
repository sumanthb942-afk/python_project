from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..extensions import db, limiter
from ..forms import AccountForm, AccountStatusForm, EmptyForm
from ..models import Account, Transaction, User
from ..security import audit, account_view_required, generate_account_number, generate_reference, money_to_decimal, permission_required


accounts_bp = Blueprint("accounts", __name__, url_prefix="/accounts")


def get_visible_account(account_number):
    account = Account.query.filter_by(account_number=account_number).first_or_404()
    account_view_required(account)
    return account


@accounts_bp.route("")
@login_required
def list_accounts():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()

    if current_user.has_permission("VIEW_ALL_ACCOUNTS"):
        query = Account.query.join(User, Account.owner_id == User.id)
        if search:
            pattern = f"%{search}%"
            query = query.filter(or_(Account.account_number.ilike(pattern), User.name.ilike(pattern), User.email.ilike(pattern)))
    else:
        query = Account.query.filter_by(owner_id=current_user.id)

    if status:
        query = query.filter(Account.status == status)

    accounts = query.order_by(Account.created_at.desc()).all()
    return render_template("accounts/list.html", accounts=accounts, search=search, status=status)


@accounts_bp.route("/new", methods=["GET", "POST"])
@login_required
@permission_required("OPEN_ACCOUNT")
@limiter.limit("20 per hour", methods=["POST"])
def create_account():
    form = AccountForm()
    if form.validate_on_submit():
        owner = User.query.filter_by(email=form.owner_email.data.lower().strip(), role="customer").first()
        if not owner:
            flash("Customer email not found. Create/register the customer first.", "warning")
            return render_template("accounts/new.html", form=form)

        amount = money_to_decimal(form.initial_deposit.data)
        for _ in range(5):
            account = Account(
                account_number=generate_account_number(),
                owner_id=owner.id,
                account_type=form.account_type.data,
                balance=amount,
                status="active",
            )
            db.session.add(account)
            try:
                db.session.flush()
                break
            except IntegrityError:
                db.session.rollback()
        else:
            flash("Could not generate a unique account number. Try again.", "danger")
            return render_template("accounts/new.html", form=form)

        txn = Transaction(
            reference=generate_reference(),
            transaction_type="account_opened",
            amount=amount,
            balance_after=amount,
            to_account_id=account.id,
            performed_by_id=current_user.id,
            note="Account opened with initial deposit",
        )
        db.session.add(txn)
        audit("account_created", f"{account.account_number} opened for {owner.email}")
        db.session.commit()
        flash(f"Account {account.account_number} created successfully.", "success")
        return redirect(url_for("accounts.detail", account_number=account.account_number))

    return render_template("accounts/new.html", form=form)


@accounts_bp.route("/<account_number>")
@login_required
def detail(account_number):
    account = get_visible_account(account_number)
    transactions = (
        Transaction.query.filter(or_(Transaction.from_account_id == account.id, Transaction.to_account_id == account.id))
        .order_by(Transaction.created_at.desc())
        .limit(80)
        .all()
    )
    status_form = AccountStatusForm(status=account.status)
    empty_form = EmptyForm()
    return render_template("accounts/detail.html", account=account, transactions=transactions, status_form=status_form, empty_form=empty_form)


@accounts_bp.route("/<account_number>/status", methods=["POST"])
@login_required
@permission_required("MANAGE_ACCOUNT_STATUS")
@limiter.limit("25 per hour", methods=["POST"])
def update_status(account_number):
    account = Account.query.filter_by(account_number=account_number).first_or_404()
    form = AccountStatusForm()
    if form.validate_on_submit():
        if form.status.data == "closed" and Decimal(account.balance) != Decimal("0.00"):
            flash("Only zero-balance accounts can be closed.", "warning")
            return redirect(url_for("accounts.detail", account_number=account.account_number))
        previous = account.status
        account.status = form.status.data
        audit("account_status_changed", f"{account.account_number}: {previous} -> {account.status}")
        db.session.commit()
        flash("Account status updated.", "success")
    else:
        flash("Invalid status update request.", "danger")
    return redirect(url_for("accounts.detail", account_number=account.account_number))


@accounts_bp.route("/<account_number>/delete", methods=["POST"])
@login_required
@permission_required("DELETE_ACCOUNT")
@limiter.limit("10 per hour", methods=["POST"])
def delete_account(account_number):
    account = Account.query.filter_by(account_number=account_number).first_or_404()
    form = EmptyForm()
    if not form.validate_on_submit():
        flash("Invalid delete request.", "danger")
        return redirect(url_for("accounts.detail", account_number=account.account_number))
    if Decimal(account.balance) != Decimal("0.00"):
        flash("For safety, permanent deletion is allowed only for zero-balance accounts. Freeze or close it first.", "warning")
        return redirect(url_for("accounts.detail", account_number=account.account_number))

    audit("account_deleted", f"{account.account_number} deleted")
    db.session.delete(account)
    db.session.commit()
    flash("Account deleted permanently.", "success")
    return redirect(url_for("accounts.list_accounts"))
