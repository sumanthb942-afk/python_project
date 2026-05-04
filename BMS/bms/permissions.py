"""Central role and permission map for the local demo bank system."""

ROLE_ORDER = ["customer", "accountant", "manager", "auditor", "support", "admin"]

ROLE_LABELS = {
    "customer": "Customer",
    "accountant": "Accountant",
    "manager": "Branch Manager",
    "auditor": "Auditor",
    "support": "Support Officer",
    "admin": "System Admin",
}

ROLE_DESCRIPTIONS = {
    "customer": "Own account access, self-service deposits, withdrawals, transfers, and AI help.",
    "accountant": "Day-to-day banking operations: open accounts and process deposits, withdrawals, and transfers.",
    "manager": "Branch supervision: all accountant powers plus account freezing/closing and audit visibility.",
    "auditor": "Read-only compliance access to users, accounts, reports, and audit logs.",
    "support": "Read-only customer support access for helping users without moving money.",
    "admin": "Complete local system control including users, roles, accounts, audit logs, and reports.",
}

PERMISSION_LABELS = {
    "VIEW_OWN_ACCOUNTS": "View own accounts",
    "DEPOSIT_OWN": "Deposit to own account",
    "WITHDRAW_OWN": "Withdraw from own account",
    "TRANSFER_OWN": "Transfer from own account",
    "VIEW_ALL_ACCOUNTS": "View all customer accounts",
    "OPEN_ACCOUNT": "Open customer accounts",
    "PROCESS_DEPOSIT": "Process deposits for any account",
    "PROCESS_WITHDRAWAL": "Process withdrawals for any account",
    "PROCESS_TRANSFER": "Process transfers for any account",
    "MANAGE_ACCOUNT_STATUS": "Freeze, activate, or close accounts",
    "DELETE_ACCOUNT": "Delete zero-balance accounts",
    "VIEW_USERS": "View user directory",
    "CREATE_USERS": "Create users and assign roles",
    "EDIT_USERS": "Edit users and reset passwords",
    "TOGGLE_USERS": "Enable or disable users",
    "VIEW_AUDIT_LOGS": "View audit logs",
    "EXPORT_REPORTS": "Export local demo reports",
    "USE_AI_ASSISTANT": "Use AI assistant",
}

ROLE_PERMISSIONS = {
    "customer": {
        "VIEW_OWN_ACCOUNTS",
        "DEPOSIT_OWN",
        "WITHDRAW_OWN",
        "TRANSFER_OWN",
        "USE_AI_ASSISTANT",
    },
    "accountant": {
        "VIEW_ALL_ACCOUNTS",
        "OPEN_ACCOUNT",
        "PROCESS_DEPOSIT",
        "PROCESS_WITHDRAWAL",
        "PROCESS_TRANSFER",
        "VIEW_USERS",
        "EXPORT_REPORTS",
        "USE_AI_ASSISTANT",
    },
    "manager": {
        "VIEW_ALL_ACCOUNTS",
        "OPEN_ACCOUNT",
        "PROCESS_DEPOSIT",
        "PROCESS_WITHDRAWAL",
        "PROCESS_TRANSFER",
        "MANAGE_ACCOUNT_STATUS",
        "VIEW_USERS",
        "VIEW_AUDIT_LOGS",
        "EXPORT_REPORTS",
        "USE_AI_ASSISTANT",
    },
    "auditor": {
        "VIEW_ALL_ACCOUNTS",
        "VIEW_USERS",
        "VIEW_AUDIT_LOGS",
        "EXPORT_REPORTS",
        "USE_AI_ASSISTANT",
    },
    "support": {
        "VIEW_ALL_ACCOUNTS",
        "VIEW_USERS",
        "USE_AI_ASSISTANT",
    },
    "admin": set(PERMISSION_LABELS.keys()),
}


def role_label(role: str) -> str:
    return ROLE_LABELS.get(role, role.title())


def permissions_for(role: str) -> set[str]:
    return set(ROLE_PERMISSIONS.get(role, set()))


def has_permission(role: str, permission: str) -> bool:
    return permission in permissions_for(role)
