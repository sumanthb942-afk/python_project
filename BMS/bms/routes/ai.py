from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required

from ..ai import ask_openrouter
from ..extensions import limiter
from ..forms import AssistantForm
from ..security import permission_required


ai_bp = Blueprint("ai", __name__, url_prefix="/assistant")


@ai_bp.route("")
@login_required
@permission_required("USE_AI_ASSISTANT")
def assistant_page():
    return render_template("assistant.html", form=AssistantForm())


@ai_bp.route("/ask", methods=["POST"])
@login_required
@permission_required("USE_AI_ASSISTANT")
@limiter.limit("20 per minute")
def ask():
    form = AssistantForm()
    if not form.validate_on_submit():
        return jsonify({"answer": "Please enter a valid question under 700 characters."}), 400
    answer = ask_openrouter(form.message.data.strip(), user_role=current_user.role)
    return jsonify({"answer": answer})
