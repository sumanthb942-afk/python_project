from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from werkzeug.exceptions import HTTPException
from flask_login import current_user, login_required

from ..extensions import db, limiter
from ..forms import TransactionForm, TransferForm
from ..models import Account, Transaction
from ..security import audit, account_money_permission_required, generate_reference, money_to_decimal


transactions_bp = Blueprint("transactions", __name__, url_prefix="/transactions")


def lock_account_by_number(account_number):
    return Account.query.filter_by(account_number=account_number).with_for_update().first()


def ensure_page_allowed(staff_permission: str, owner_permission: str):
    if not (current_user.has_permission(staff_permission) or current_user.has_permission(owner_permission)):
        abort(403)


def ensure_active(account):
    if not account:
        raise ValueError("Account not found")
    if not account.can_transact:
        raise ValueError(f"Account {account.account_number} is {account.status}; transactions are not allowed")


@transactions_bp.route("/deposit", methods=["GET", "POST"])
@login_required
@limiter.limit("40 per hour", methods=["POST"])
def deposit():
    ensure_page_allowed("PROCESS_DEPOSIT", "DEPOSIT_OWN")
    form = TransactionForm()
    if form.validate_on_submit():
        try:
            amount = money_to_decimal(form.amount.data)
            account = lock_account_by_number(form.account_number.data.strip())
            ensure_active(account)
            account_money_permission_required(account, "PROCESS_DEPOSIT", "DEPOSIT_OWN")

            account.balance = Decimal(account.balance) + amount
            transaction = Transaction(
                reference=generate_reference(),
                transaction_type="deposit",
                amount=amount,
                balance_after=account.balance,
                to_account_id=account.id,
                performed_by_id=current_user.id,
                note=(form.note.data or "Online deposit")[:255],
            )
            db.session.add(transaction)
            audit("deposit", f"{amount} deposited to {account.account_number}")
            db.session.commit()
            flash(f"₹{amount:,.2f} deposited successfully.", "success")
            return redirect(url_for("accounts.detail", account_number=account.account_number))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except HTTPException:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            flash("Deposit failed. Please try again.", "danger")
    return render_template("transactions/deposit.html", form=form)


@transactions_bp.route("/withdraw", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per hour", methods=["POST"])
def withdraw():
    ensure_page_allowed("PROCESS_WITHDRAWAL", "WITHDRAW_OWN")
    form = TransactionForm()
    if form.validate_on_submit():
        try:
            amount = money_to_decimal(form.amount.data)
            account = lock_account_by_number(form.account_number.data.strip())
            ensure_active(account)
            account_money_permission_required(account, "PROCESS_WITHDRAWAL", "WITHDRAW_OWN")

            if Decimal(account.balance) < amount:
                raise ValueError(f"Insufficient funds. Available balance is ₹{Decimal(account.balance):,.2f}")

            account.balance = Decimal(account.balance) - amount
            transaction = Transaction(
                reference=generate_reference(),
                transaction_type="withdrawal",
                amount=-amount,
                balance_after=account.balance,
                from_account_id=account.id,
                performed_by_id=current_user.id,
                note=(form.note.data or "Online withdrawal")[:255],
            )
            db.session.add(transaction)
            audit("withdrawal", f"{amount} withdrawn from {account.account_number}")
            db.session.commit()
            flash(f"₹{amount:,.2f} withdrawn successfully.", "success")
            return redirect(url_for("accounts.detail", account_number=account.account_number))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except HTTPException:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            flash("Withdrawal failed. Please try again.", "danger")
    return render_template("transactions/withdraw.html", form=form)


@transactions_bp.route("/transfer", methods=["GET", "POST"])
@login_required
@limiter.limit("25 per hour", methods=["POST"])
def transfer():
    ensure_page_allowed("PROCESS_TRANSFER", "TRANSFER_OWN")
    form = TransferForm()
    if form.validate_on_submit():
        try:
            from_number = form.from_account_number.data.strip()
            to_number = form.to_account_number.data.strip()
            if from_number == to_number:
                raise ValueError("Cannot transfer to the same account")

            amount = money_to_decimal(form.amount.data)
            accounts = (
                Account.query.filter(Account.account_number.in_([from_number, to_number]))
                .order_by(Account.id.asc())
                .with_for_update()
                .all()
            )
            account_map = {account.account_number: account for account in accounts}
            sender = account_map.get(from_number)
            recipient = account_map.get(to_number)
            ensure_active(sender)
            ensure_active(recipient)
            account_money_permission_required(sender, "PROCESS_TRANSFER", "TRANSFER_OWN")

            if Decimal(sender.balance) < amount:
                raise ValueError(f"Insufficient funds. Available balance is ₹{Decimal(sender.balance):,.2f}")

            sender.balance = Decimal(sender.balance) - amount
            recipient.balance = Decimal(recipient.balance) + amount
            note = (form.note.data or "Secure fund transfer")[:255]

            out_txn = Transaction(
                reference=generate_reference(),
                transaction_type="transfer_out",
                amount=-amount,
                balance_after=sender.balance,
                from_account_id=sender.id,
                to_account_id=recipient.id,
                performed_by_id=current_user.id,
                note=note,
            )
            in_txn = Transaction(
                reference=generate_reference(),
                transaction_type="transfer_in",
                amount=amount,
                balance_after=recipient.balance,
                from_account_id=sender.id,
                to_account_id=recipient.id,
                performed_by_id=current_user.id,
                note=note,
            )
            db.session.add_all([out_txn, in_txn])
            audit("transfer", f"{amount} transferred from {sender.account_number} to {recipient.account_number}")
            db.session.commit()
            flash(f"₹{amount:,.2f} transferred successfully.", "success")
            return redirect(url_for("accounts.detail", account_number=sender.account_number))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except HTTPException:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            flash("Transfer failed. Please try again.", "danger")
    return render_template("transactions/transfer.html", form=form)
