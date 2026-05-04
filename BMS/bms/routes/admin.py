from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.security import generate_password_hash

from ..extensions import db, limiter
from ..forms import EmptyForm, UserForm
from ..models import Account, AuditLog, User
from ..permissions import ROLE_ORDER, ROLE_LABELS, ROLE_DESCRIPTIONS, PERMISSION_LABELS, ROLE_PERMISSIONS
from ..security import audit, permission_required


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/users")
@login_required
@permission_required("VIEW_USERS")
def users():
    search = request.args.get("q", "").strip()
    role = request.args.get("role", "").strip()
    query = User.query
    if search:
        pattern = f"%{search}%"
        query = query.filter((User.name.ilike(pattern)) | (User.email.ilike(pattern)))
    if role:
        query = query.filter(User.role == role)
    users = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users, search=search, role=role, empty_form=EmptyForm())


@admin_bp.route("/users/new", methods=["GET", "POST"])
@login_required
@permission_required("CREATE_USERS")
@limiter.limit("20 per hour", methods=["POST"])
def create_user():
    form = UserForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "warning")
            return render_template("admin/user_form.html", form=form, mode="new")
        password = form.password.data or "ChangeMe@12345"
        user = User(
            name=form.name.data.strip(),
            email=email,
            role=form.role.data,
            password_hash=generate_password_hash(password),
            is_active=True,
        )
        db.session.add(user)
        db.session.flush()
        audit("user_created", f"{email} created as {form.role.data}")
        db.session.commit()
        flash("User created successfully.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, mode="new")


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@permission_required("EDIT_USERS")
@limiter.limit("30 per hour", methods=["POST"])
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        duplicate = User.query.filter(User.email == email, User.id != user.id).first()
        if duplicate:
            flash("Email already exists.", "warning")
            return render_template("admin/user_form.html", form=form, mode="edit", user=user)
        user.name = form.name.data.strip()
        user.email = email
        user.role = form.role.data
        if form.password.data:
            user.password_hash = generate_password_hash(form.password.data)
        audit("user_updated", f"{email} updated")
        db.session.commit()
        flash("User updated successfully.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, mode="edit", user=user)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@permission_required("TOGGLE_USERS")
@limiter.limit("30 per hour", methods=["POST"])
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    form = EmptyForm()
    if not form.validate_on_submit():
        flash("Invalid request.", "danger")
        return redirect(url_for("admin.users"))
    if user.id == current_user.id:
        flash("You cannot deactivate your own admin account.", "warning")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    audit("user_status_toggled", f"{user.email} active={user.is_active}")
    db.session.commit()
    flash("User status changed.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/audit")
@login_required
@permission_required("VIEW_AUDIT_LOGS")
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(250).all()
    return render_template("admin/audit.html", logs=logs)


@admin_bp.route("/permissions")
@login_required
@permission_required("VIEW_USERS")
def permissions():
    return render_template(
        "admin/permissions.html",
        role_order=ROLE_ORDER,
        role_labels=ROLE_LABELS,
        role_descriptions=ROLE_DESCRIPTIONS,
        permission_labels=PERMISSION_LABELS,
        role_permissions=ROLE_PERMISSIONS,
    )
