# SecureBank Local Bank Management System

A presentation-ready **Bank Management System** built with Python Flask, SQLite, secure authentication, role-based permissions, smooth UI transitions, reports, audit logs, and an optional OpenRouter AI assistant.

This edition runs **only locally**. It does **not** need pgAdmin4, PostgreSQL, psql, or any external database server.

## Main features

- Local SQLite database: `instance/bms_local.db`
- Login, logout, customer registration
- Six defined roles: Customer, Accountant, Branch Manager, Auditor, Support Officer, System Admin
- Permission-based backend protection, not only hidden UI buttons
- Account opening, account listing, account details
- Deposit, withdrawal, transfer
- Account freeze / activate / close controls for manager/admin
- Zero-balance account deletion for admin
- User directory and role management for admin
- Read-only auditor and support roles
- Audit logs for sensitive actions
- CSV exports for accounts and transactions
- Rate limiting on login and money routes
- CSRF protection on forms
- Password hashing
- Secure HTTP headers
- Smooth dashboard UI and floating AI assistant

## Role access summary

| Role | What it can do |
|---|---|
| Customer | View own accounts, deposit to own account, withdraw from own account, transfer from own account, use AI assistant |
| Accountant | Open accounts, process deposits, withdrawals, transfers, view users, export reports |
| Branch Manager | Accountant permissions plus freeze/activate/close accounts and view audit logs |
| Auditor | Read-only access to accounts, users, audit logs, and reports |
| Support Officer | Read-only access to users and accounts for helpdesk support |
| System Admin | Full local system control |

## Setup on Windows PowerShell

Extract the ZIP and open PowerShell inside the project folder.

```powershell
cd secure_bank_management_system_local
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m flask --app manage.py reset-demo --yes
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Demo users

After running `reset-demo --yes` or `seed-demo`, use these accounts:

| Role | Email | Password |
|---|---|---|
| Admin | admin@securebank.com | Admin@12345 |
| Manager | manager@securebank.com | Manager@12345 |
| Accountant | accountant@securebank.com | Accountant@12345 |
| Auditor | auditor@securebank.com | Auditor@12345 |
| Support | support@securebank.com | Support@12345 |
| Customer | customer@securebank.com | Customer@12345 |
| Customer 2 | customer2@securebank.com | Customer@12345 |

The login page also has demo buttons that fill credentials automatically.

## Useful commands

Create tables only:

```powershell
python -m flask --app manage.py init-db
```

Create/update only the admin account:

```powershell
python -m flask --app manage.py seed-admin
```

Create/update all demo users and demo banking data:

```powershell
python -m flask --app manage.py seed-demo
```

Reset the complete local demo database:

```powershell
python -m flask --app manage.py reset-demo --yes
```

Show the SQLite database path:

```powershell
python -m flask --app manage.py show-db
```

Run the website:

```powershell
python app.py
```

## OpenRouter AI assistant

The system works even without OpenRouter. To enable real AI answers, edit `.env`:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openrouter/free
```

Restart Flask after editing `.env`.

## Notes for presentation

Recommended presentation flow:

1. Login as Admin and show Users + Permissions matrix.
2. Login as Accountant and open/process accounts.
3. Login as Manager and show account status controls.
4. Login as Auditor and show read-only audit/report access.
5. Login as Support and show no money movement actions.
6. Login as Customer and show only personal accounts and self-service transactions.

