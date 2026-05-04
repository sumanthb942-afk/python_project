from datetime import datetime, timezone

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import generate_password_hash

from ..extensions import db, limiter
from ..forms import LoginForm, RegisterForm
from ..models import User
from ..security import audit


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return render_template("landing.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("30 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        if user and user.is_active and user.check_password(form.password.data):
            user.failed_login_count = 0
            user.last_login_at = datetime.now(timezone.utc)
            login_user(user)
            audit("login_success", f"{email} logged in", actor_id=user.id)
            db.session.commit()
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))

        if user:
            user.failed_login_count += 1
            audit("login_failed", f"Failed login for {email}", actor_id=user.id)
            db.session.commit()
        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("12 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("This email is already registered. Please log in.", "warning")
            return redirect(url_for("auth.login"))

        user = User(
            name=form.name.data.strip(),
            email=email,
            password_hash=generate_password_hash(form.password.data),
            role="customer",
            is_active=True,
        )
        db.session.add(user)
        db.session.flush()
        audit("customer_registered", f"Customer {email} registered", actor_id=user.id)
        db.session.commit()
        flash("Account profile created. An accountant, manager, or admin can now open your bank account.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    audit("logout", f"{current_user.email} logged out")
    db.session.commit()
    logout_user()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("auth.landing"))
