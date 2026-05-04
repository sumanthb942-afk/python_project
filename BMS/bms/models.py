from datetime import datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash

from .extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # customer, accountant, manager, auditor, support, admin
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    failed_login_count = db.Column(db.Integer, nullable=False, default=0)
    last_login_at = db.Column(db.DateTime(timezone=True))

    accounts = db.relationship("Account", back_populates="owner", lazy="dynamic")
    performed_transactions = db.relationship("Transaction", back_populates="performed_by", lazy="dynamic")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles: str) -> bool:
        return self.role in roles

    def has_permission(self, permission: str) -> bool:
        from .permissions import has_permission
        return has_permission(self.role, permission)

    @property
    def role_label(self) -> str:
        from .permissions import role_label
        return role_label(self.role)

    @property
    def is_staff_user(self) -> bool:
        return self.role != "customer"

    def __repr__(self):
        return f"<User {self.email}>"


class Account(TimestampMixin, db.Model):
    __tablename__ = "accounts"

    id = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.String(24), unique=True, nullable=False, index=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    account_type = db.Column(db.String(20), nullable=False, default="Savings")
    status = db.Column(db.String(20), nullable=False, default="active")  # active, frozen, closed
    balance = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    owner = db.relationship("User", back_populates="accounts")
    outgoing_transactions = db.relationship("Transaction", foreign_keys="Transaction.from_account_id", back_populates="from_account")
    incoming_transactions = db.relationship("Transaction", foreign_keys="Transaction.to_account_id", back_populates="to_account")

    @property
    def display_balance(self):
        return f"₹{Decimal(self.balance):,.2f}"

    @property
    def can_transact(self) -> bool:
        return self.status == "active"

    def __repr__(self):
        return f"<Account {self.account_number}>"


class Transaction(TimestampMixin, db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    transaction_type = db.Column(db.String(30), nullable=False)  # deposit, withdrawal, transfer_in, transfer_out, account_opened
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    balance_after = db.Column(db.Numeric(14, 2), nullable=False)
    note = db.Column(db.String(255))

    from_account_id = db.Column(db.Integer, db.ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    to_account_id = db.Column(db.Integer, db.ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    performed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    from_account = db.relationship("Account", foreign_keys=[from_account_id], back_populates="outgoing_transactions")
    to_account = db.relationship("Account", foreign_keys=[to_account_id], back_populates="incoming_transactions")
    performed_by = db.relationship("User", back_populates="performed_transactions")

    @property
    def signed_amount(self):
        prefix = "+" if Decimal(self.amount) >= 0 else "-"
        return f"{prefix}₹{abs(Decimal(self.amount)):,.2f}"


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False)
    details = db.Column(db.String(500))
    ip_address = db.Column(db.String(64))
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    actor = db.relationship("User")
