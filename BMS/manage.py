from decimal import Decimal

import click
from werkzeug.security import generate_password_hash

from bms import create_app
from bms.extensions import db
from bms.models import Account, AuditLog, Transaction, User

app = create_app()


DEMO_USERS = [
    ("Bank Admin", "admin@securebank.com", "admin", "Admin@12345"),
    ("Meera Branch Manager", "manager@securebank.com", "manager", "Manager@12345"),
    ("Arjun Accountant", "accountant@securebank.com", "accountant", "Accountant@12345"),
    ("Nisha Auditor", "auditor@securebank.com", "auditor", "Auditor@12345"),
    ("Kiran Support Officer", "support@securebank.com", "support", "Support@12345"),
    ("Sai Customer", "customer@securebank.com", "customer", "Customer@12345"),
    ("Riya Customer", "customer2@securebank.com", "customer", "Customer@12345"),
]


def upsert_user(name: str, email: str, role: str, password: str) -> User:
    email = email.lower().strip()
    user = User.query.filter_by(email=email).first()
    if user is None:
        user = User(email=email)
        db.session.add(user)
    user.name = name
    user.role = role
    user.password_hash = generate_password_hash(password)
    user.is_active = True
    user.failed_login_count = 0
    return user


def get_or_create_account(number: str, owner: User, account_type: str, opening_balance: Decimal, actor: User) -> Account:
    account = Account.query.filter_by(account_number=number).first()
    if account is None:
        account = Account(
            account_number=number,
            owner_id=owner.id,
            account_type=account_type,
            status="active",
            balance=opening_balance,
        )
        db.session.add(account)
        db.session.flush()
        db.session.add(Transaction(
            reference=f"DEMO-OPEN-{number[-4:]}",
            transaction_type="account_opened",
            amount=opening_balance,
            balance_after=opening_balance,
            to_account_id=account.id,
            performed_by_id=actor.id,
            note="Demo account opening balance",
        ))
    return account


def add_demo_transaction(reference: str, transaction_type: str, amount: Decimal, balance_after: Decimal, actor: User, note: str, from_account=None, to_account=None):
    if Transaction.query.filter_by(reference=reference).first():
        return
    db.session.add(Transaction(
        reference=reference,
        transaction_type=transaction_type,
        amount=amount,
        balance_after=balance_after,
        from_account_id=from_account.id if from_account else None,
        to_account_id=to_account.id if to_account else None,
        performed_by_id=actor.id,
        note=note,
    ))


def seed_demo_data():
    db.create_all()
    users = {}
    for name, email, role, password in DEMO_USERS:
        users[email] = upsert_user(name, email, role, password)
    db.session.flush()

    admin = users["admin@securebank.com"]
    accountant = users["accountant@securebank.com"]
    customer = users["customer@securebank.com"]
    customer2 = users["customer2@securebank.com"]

    acc1 = get_or_create_account("SB1000000001", customer, "Savings", Decimal("25000.00"), accountant)
    acc2 = get_or_create_account("SB1000000002", customer2, "Current", Decimal("50000.00"), accountant)
    db.session.flush()

    if not Transaction.query.filter_by(reference="DEMO-DEP-0001").first():
        acc1.balance = Decimal(acc1.balance) + Decimal("15000.00")
        add_demo_transaction("DEMO-DEP-0001", "deposit", Decimal("15000.00"), acc1.balance, accountant, "Demo cash deposit", to_account=acc1)

    if not Transaction.query.filter_by(reference="DEMO-WDR-0001").first():
        acc2.balance = Decimal(acc2.balance) - Decimal("5000.00")
        add_demo_transaction("DEMO-WDR-0001", "withdrawal", Decimal("-5000.00"), acc2.balance, accountant, "Demo branch withdrawal", from_account=acc2)

    if not Transaction.query.filter_by(reference="DEMO-TRF-OUT-0001").first():
        acc1.balance = Decimal(acc1.balance) - Decimal("7500.00")
        acc2.balance = Decimal(acc2.balance) + Decimal("7500.00")
        add_demo_transaction("DEMO-TRF-OUT-0001", "transfer_out", Decimal("-7500.00"), acc1.balance, customer, "Demo customer transfer", from_account=acc1, to_account=acc2)
        add_demo_transaction("DEMO-TRF-IN-0001", "transfer_in", Decimal("7500.00"), acc2.balance, customer, "Demo customer transfer", from_account=acc1, to_account=acc2)

    if not AuditLog.query.filter_by(action="seed_demo").first():
        db.session.add(AuditLog(actor_id=admin.id, action="seed_demo", details="Local demo users, roles, accounts, and transactions created"))
    db.session.commit()


@app.cli.command("init-db")
def init_db():
    """Create all database tables."""
    with app.app_context():
        db.create_all()
        click.echo("Database tables created successfully.")


@app.cli.command("seed-admin")
def seed_admin():
    """Create or update the default admin account from .env values."""
    with app.app_context():
        db.create_all()
        name = app.config.get("ADMIN_NAME", "Bank Admin")
        email = app.config.get("ADMIN_EMAIL", "admin@securebank.com").lower().strip()
        password = app.config.get("ADMIN_PASSWORD", "Admin@12345")

        admin = upsert_user(name, email, "admin", password)
        db.session.flush()
        db.session.add(AuditLog(actor_id=admin.id, action="seed_admin", details=f"Admin {email} created or updated"))
        db.session.commit()
        click.echo(f"Admin ready: {email}")
        click.echo(f"Default password: {password}")


@app.cli.command("seed-demo")
def seed_demo():
    """Create presentation-ready users, roles, accounts, and transactions."""
    with app.app_context():
        seed_demo_data()
        click.echo("Demo data ready.")
        for _, email, role, password in DEMO_USERS:
            click.echo(f"{role:10s} {email:32s} {password}")


@app.cli.command("reset-demo")
@click.option("--yes", is_flag=True, help="Skip confirmation and reset immediately.")
def reset_demo(yes):
    """Drop local tables and recreate the complete presentation demo."""
    with app.app_context():
        if not yes and not click.confirm("This will erase the local SQLite demo database. Continue?"):
            click.echo("Reset cancelled.")
            return
        db.drop_all()
        db.create_all()
        seed_demo_data()
        click.echo("Local demo database reset successfully.")


@app.cli.command("show-db")
def show_db():
    """Show the local SQLite database path used by the app."""
    uri = app.config.get("SQLALCHEMY_DATABASE_URI")
    click.echo(f"Database URI: {uri}")


if __name__ == "__main__":
    app.cli()
