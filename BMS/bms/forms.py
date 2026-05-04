from flask_wtf import FlaskForm
from wtforms import DecimalField, EmailField, HiddenField, PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password", message="Passwords must match")])


class UserForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    role = SelectField(
        "Role",
        choices=[
            ("customer", "Customer"),
            ("accountant", "Accountant"),
            ("manager", "Branch Manager"),
            ("auditor", "Auditor"),
            ("support", "Support Officer"),
            ("admin", "System Admin"),
        ],
        validators=[DataRequired()],
    )
    password = PasswordField("Temporary password", validators=[Optional(), Length(min=8, max=128)])


class AccountForm(FlaskForm):
    owner_email = EmailField("Customer email", validators=[DataRequired(), Email(), Length(max=255)])
    account_type = SelectField("Account type", choices=[("Savings", "Savings"), ("Current", "Current")], validators=[DataRequired()])
    initial_deposit = DecimalField("Initial deposit", places=2, validators=[DataRequired(), NumberRange(min=0, max=100000000)])


class AccountStatusForm(FlaskForm):
    status = SelectField("Status", choices=[("active", "Active"), ("frozen", "Frozen"), ("closed", "Closed")], validators=[DataRequired()])


class TransactionForm(FlaskForm):
    account_number = StringField("Account number", validators=[DataRequired(), Length(min=4, max=24)])
    amount = DecimalField("Amount", places=2, validators=[DataRequired(), NumberRange(min=0.01, max=100000000)])
    note = TextAreaField("Note", validators=[Optional(), Length(max=255)])


class TransferForm(FlaskForm):
    from_account_number = StringField("From account", validators=[DataRequired(), Length(min=4, max=24)])
    to_account_number = StringField("To account", validators=[DataRequired(), Length(min=4, max=24)])
    amount = DecimalField("Amount", places=2, validators=[DataRequired(), NumberRange(min=0.01, max=100000000)])
    note = TextAreaField("Note", validators=[Optional(), Length(max=255)])


class AssistantForm(FlaskForm):
    message = StringField("Message", validators=[DataRequired(), Length(min=2, max=700)])


class EmptyForm(FlaskForm):
    item_id = HiddenField("Item ID")
