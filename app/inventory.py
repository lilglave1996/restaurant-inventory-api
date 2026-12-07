from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.auth import require_auth
from app.extensions import db
from app.models import InventoryItem, User


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory-items"
)


@inventory_bp.get("")
@require_auth
def list_inventory_items():
    items = db.session.execute(
        db.select(InventoryItem).where(
            InventoryItem.user_id == g.current_user_id
        )
    ).scalars().all()

    return jsonify([
        {
            "id": item.id,
            "name": item.name,
            "quantity": str(item.quantity),
            "unit": item.unit,
            "user_id": item.user_id,
            "created_at": item.created_at.isoformat() + "Z",
            "updated_at": item.updated_at.isoformat() + "Z"
        }
        for item in items
    ]), 200


@inventory_bp.post("")
@require_auth
def create_inventory_item():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    allowed_fields = {"name", "quantity", "unit"}

    if set(data) - allowed_fields:
        return jsonify({
            "error": "Only name, quantity, and unit are allowed"
        }), 400

    name = data.get("name")
    quantity = data.get("quantity")
    unit = data.get("unit")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Name is required"}), 400

    name = name.strip()

    if len(name) > 120:
        return jsonify({
            "error": "Name must not exceed 120 characters"
        }), 400

    if not isinstance(unit, str) or not unit.strip():
        return jsonify({"error": "Unit is required"}), 400

    unit = unit.strip()

    if len(unit) > 30:
        return jsonify({
            "error": "Unit must not exceed 30 characters"
        }), 400

    if isinstance(quantity, bool) or not isinstance(
        quantity, (int, float, str)
    ):
        return jsonify({
            "error": "Quantity must be a valid number"
        }), 400

    try:
        quantity = Decimal(str(quantity))
    except (InvalidOperation, ValueError):
        return jsonify({
            "error": "Quantity must be a valid number"
        }), 400

    if not quantity.is_finite() or quantity < 0:
        return jsonify({
            "error": "Quantity must be finite and nonnegative"
        }), 400

    if quantity > Decimal("99999999.99"):
        return jsonify({
            "error": "Quantity exceeds the maximum allowed value"
        }), 400

    if quantity != quantity.quantize(Decimal("0.01")):
        return jsonify({
            "error": "Quantity must not exceed two decimal places"
        }), 400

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

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    if not data:
        return jsonify({
            "error": "At least one editable field is required"
        }), 400

    allowed_fields = {"name", "quantity", "unit"}

    if set(data) - allowed_fields:
        return jsonify({
            "error": "Only name, quantity, and unit are allowed"
        }), 400

    updates = {}

    if "name" in data:
        name = data["name"]

        if not isinstance(name, str) or not name.strip():
            return jsonify({
                "error": "Name is required"
            }), 400

        name = name.strip()

        if len(name) > 120:
            return jsonify({
                "error": "Name must not exceed 120 characters"
            }), 400

        updates["name"] = name

    if "unit" in data:
        unit = data["unit"]

        if not isinstance(unit, str) or not unit.strip():
            return jsonify({
                "error": "Unit is required"
            }), 400

        unit = unit.strip()

        if len(unit) > 30:
            return jsonify({
                "error": "Unit must not exceed 30 characters"
            }), 400

        updates["unit"] = unit

    if "quantity" in data:
        quantity = data["quantity"]

        if isinstance(quantity, bool) or not isinstance(
            quantity, (int, float, str)
        ):
            return jsonify({
                "error": "Quantity must be a valid number"
            }), 400

        try:
            quantity = Decimal(str(quantity))
        except (InvalidOperation, ValueError):
            return jsonify({
                "error": "Quantity must be a valid number"
            }), 400

        if not quantity.is_finite() or quantity < 0:
            return jsonify({
                "error": "Quantity must be finite and nonnegative"
            }), 400

        if quantity > Decimal("99999999.99"):
            return jsonify({
                "error": "Quantity exceeds the maximum allowed value"
            }), 400

        if quantity != quantity.quantize(Decimal("0.01")):
            return jsonify({
                "error": "Quantity must not exceed two decimal places"
            }), 400

        updates["quantity"] = quantity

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
