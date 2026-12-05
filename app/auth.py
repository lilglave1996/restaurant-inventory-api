import re
import jwt

from functools import wraps
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User


auth_bp = Blueprint("auth", __name__)
def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get(
            "Authorization", ""
        )

        parts = authorization.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "error": "Unauthorized"
            }), 401

        token = parts[1]

        secret = current_app.config["JWT_SECRET"]

        if not secret:
            raise RuntimeError("JWT_SECRET is required")

        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={
                    "require": ["sub", "role", "exp"]
                }
            )

            user_id = int(payload["sub"])

            if user_id <= 0:
                raise ValueError("Invalid user ID")

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify({
                "error": "Unauthorized"
            }), 401

        g.current_user_id = user_id

        return view(*args, **kwargs)

    return wrapped


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Email is required"}), 400

    if not isinstance(password, str) or not password.strip():
        return jsonify({"error": "Password is required"}), 400

    email = email.strip().lower()

    if not 3 <= len(email) <= 254:
        return jsonify({
            "error": "Email must be between 3 and 254 characters"
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Invalid email format"}), 400

    if not 15 <= len(password) <= 128:
        return jsonify({
            "error": "Password must be between 15 and 128 characters"
        }), 400

    existing_user = db.session.execute(
        db.select(User).where(User.email == email)
    ).scalar_one_or_none()

    if existing_user is not None:
        return jsonify({"error": "Email already registered"}), 409

    user = User(
        email=email,
        password_hash=generate_password_hash(password)
    )

    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        existing_user = db.session.execute(
            db.select(User).where(User.email == email)
        ).scalar_one_or_none()

        if existing_user is not None:
            return jsonify({"error": "Email already registered"}), 409

        raise

    db.session.refresh(user)

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() + "Z"
    }), 201
@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Email is required"}), 400

    if not isinstance(password, str) or not password.strip():
        return jsonify({"error": "Password is required"}), 400

    email = email.strip().lower()

    if len(email) > 254 or len(password) > 128:
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    user = db.session.execute(
        db.select(User).where(User.email == email)
    ).scalar_one_or_none()

    if user is None or not check_password_hash(
        user.password_hash, password
    ):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    secret = current_app.config["JWT_SECRET"]
    lifetime = current_app.config["JWT_EXPIRATION_MINUTES"]

    if not secret:
        raise RuntimeError("JWT_SECRET is required")

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=lifetime
        )
    }

    token = jwt.encode(
        payload,
        secret,
        algorithm="HS256"
    )

    return jsonify({"token": token}), 200


@auth_bp.get("/profile")
@require_auth
def get_profile():
    user = db.session.get(User, g.current_user_id)

    if user is None:
        return jsonify({
            "error": "User not found"
        }), 404

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() + "Z"
    }), 200


@auth_bp.patch("/profile")
@require_auth
def update_profile():
    user = db.session.get(User, g.current_user_id)

    if user is None:
        return jsonify({
            "error": "User not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    allowed_fields = {"email"}

    if not data:
        return jsonify({
            "error": "At least one field is required"
        }), 400

    if set(data) - allowed_fields:
        return jsonify({
            "error": "Disallowed profile fields"
        }), 400

    email = data.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "error": "Email is required"
        }), 400

    email = email.strip().lower()

    if not 3 <= len(email) <= 254:
        return jsonify({
            "error": "Email must be between 3 and 254 characters"
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "error": "Invalid email format"
        }), 400

    existing_user = db.session.execute(
        db.select(User).where(
            User.email == email,
            User.id != user.id
        )
    ).scalar_one_or_none()

    if existing_user is not None:
        return jsonify({
            "error": "Email already registered"
        }), 409

    user.email = email

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        existing_user = db.session.execute(
            db.select(User).where(
                User.email == email,
                User.id != g.current_user_id
            )
        ).scalar_one_or_none()

        if existing_user is not None:
            return jsonify({
                "error": "Email already registered"
            }), 409

        raise

    db.session.refresh(user)

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() + "Z"
    }), 200


@auth_bp.get("/admin/users")
@require_auth
def list_users():
    current_user = db.session.get(
        User, g.current_user_id
    )

    if current_user is None:
        return jsonify({
            "error": "User not found"
        }), 404

    if current_user.role != "admin":
        return jsonify({
            "error": "Forbidden"
        }), 403

    users = db.session.execute(
        db.select(User).order_by(User.id)
    ).scalars().all()

    return jsonify([
        {
            "id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat() + "Z"
        }
        for user in users
    ]), 200
