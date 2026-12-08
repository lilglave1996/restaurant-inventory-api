
from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.auth import require_auth
from app.extensions import db
from app.models import InventoryItem, User
from app.validation import (
    ValidationError,
    validate_inventory_payload,
)


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory-items"
)


@inventory_bp.get("")
@require_auth
def list_inventory_items():
    defaults = {
        "page": 1,
        "per_page": 10,
    }

    limits = {
        "page": 1000000,
        "per_page": 100,
    }

    params = {}

    for name, default in defaults.items():
        values = request.args.getlist(name)

        if not values:
            params[name] = default
            continue

        if len(values) != 1:
            return jsonify({
                "error": f"{name} must be provided only once"
            }), 400

        raw = values[0]

        if not raw.isascii() or not raw.isdecimal():
            return jsonify({
                "error": f"{name} must be a positive integer"
            }), 400

        try:
            value = int(raw)
        except ValueError:
            return jsonify({
                "error": f"{name} must be a valid integer"
            }), 400

        if value < 1 or value > limits[name]:
            return jsonify({
                "error": (
                    f"{name} must be between "
                    f"1 and {limits[name]}"
                )
            }), 400

        params[name] = value

    page = params["page"]
    per_page = params["per_page"]

    statement = (
        db.select(InventoryItem)
        .where(
            InventoryItem.user_id == g.current_user_id
        )
        .order_by(InventoryItem.id.asc())
    )

    pagination = db.paginate(
        statement,
        page=page,
        per_page=per_page,
        max_per_page=limits["per_page"],
        error_out=False,
        count=True,
    )

    return jsonify({
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "quantity": str(item.quantity),
                "unit": item.unit,
                "user_id": item.user_id,
                "created_at": item.created_at.isoformat() + "Z",
                "updated_at": item.updated_at.isoformat() + "Z"
            }
            for item in pagination.items
        ],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
    }), 200


@inventory_bp.post("")
@require_auth
def create_inventory_item():
    data = request.get_json(silent=True)

    try:
        validated = validate_inventory_payload(data)
    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    name = validated["name"]
    quantity = validated["quantity"]
    unit = validated["unit"]

    user = db.session.get(User, g.current_user_id)

    if user is None:
        return jsonify({"error": "Unauthorized"}), 401

    item = InventoryItem(
        name=name,
        quantity=quantity,
        unit=unit,
        user_id=g.current_user_id
    )

    db.session.add(item)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "Inventory item could not be created"
        }), 400

    db.session.refresh(item)

    return jsonify({
        "id": item.id,
        "name": item.name,
        "quantity": str(item.quantity),
        "unit": item.unit,
        "user_id": item.user_id,
        "created_at": item.created_at.isoformat() + "Z",
        "updated_at": item.updated_at.isoformat() + "Z"
    }), 201


@inventory_bp.get("/<int:item_id>")
@require_auth
def get_inventory_item(item_id):
    item = InventoryItem.query.filter_by(
        id=item_id,
        user_id=g.current_user_id
    ).first()

    if item is None:
        return jsonify({
            "error": "Inventory item not found"
        }), 404

    return jsonify({
        "id": item.id,
        "name": item.name,
        "quantity": str(item.quantity),
        "unit": item.unit,
        "user_id": item.user_id,
        "created_at": item.created_at.isoformat() + "Z",
        "updated_at": item.updated_at.isoformat() + "Z"
    }), 200


@inventory_bp.patch("/<int:item_id>")
@require_auth
def update_inventory_item(item_id):
    item = InventoryItem.query.filter_by(
        id=item_id,
        user_id=g.current_user_id
    ).first()

    if item is None:
        return jsonify({
            "error": "Inventory item not found"
        }), 404

    data = request.get_json(silent=True)

    try:
        updates = validate_inventory_payload(
            data,
            partial=True
        )
    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    for field, value in updates.items():
        setattr(item, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "Inventory item could not be updated"
        }), 400

    db.session.refresh(item)

    return jsonify({
        "id": item.id,
        "name": item.name,
        "quantity": str(item.quantity),
        "unit": item.unit,
        "user_id": item.user_id,
        "created_at": item.created_at.isoformat() + "Z",
        "updated_at": item.updated_at.isoformat() + "Z"
    }), 200


@inventory_bp.delete("/<int:item_id>")
@require_auth
def delete_inventory_item(item_id):
    item = InventoryItem.query.filter_by(
        id=item_id,
        user_id=g.current_user_id
    ).first()

    if item is None:
        return jsonify({
            "error": "Inventory item not found"
        }), 404

    db.session.delete(item)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "Inventory item could not be deleted"
        }), 400

    return "", 204
