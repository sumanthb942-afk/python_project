import functools
import secrets
import string
from decimal import Decimal, InvalidOperation

from flask import abort, request
from flask_login import current_user

from .extensions import db
from .models import AuditLog


ACCOUNT_PREFIX = "SB"
REFERENCE_PREFIX = "TXN"


def role_required(*roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(403)
            if not current_user.has_role(*roles):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def permission_required(*permissions: str):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(403)
            if not all(current_user.has_permission(permission) for permission in permissions):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def account_view_required(account):
    if current_user.has_permission("VIEW_ALL_ACCOUNTS"):
        return True
    if account.owner_id == current_user.id and current_user.has_permission("VIEW_OWN_ACCOUNTS"):
        return True
    abort(403)


def account_money_permission_required(account, staff_permission: str, owner_permission: str):
    if current_user.has_permission(staff_permission):
        return True
    if account.owner_id == current_user.id and current_user.has_permission(owner_permission):
        return True
    abort(403)


def money_to_decimal(value) -> Decimal:
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid amount")
    if amount <= Decimal("0.00"):
        raise ValueError("Amount must be greater than zero")
    if amount > Decimal("100000000.00"):
        raise ValueError("Amount is too large")
    return amount


def generate_account_number() -> str:
    digits = "".join(secrets.choice(string.digits) for _ in range(10))
    return f"{ACCOUNT_PREFIX}{digits}"


def generate_reference() -> str:
    token = secrets.token_hex(8).upper()
    return f"{REFERENCE_PREFIX}-{token}"


def audit(action: str, details: str = "", actor_id=None):
    log = AuditLog(
        actor_id=actor_id if actor_id is not None else (current_user.id if current_user.is_authenticated else None),
        action=action,
        details=details[:500] if details else None,
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
    )
    db.session.add(log)
