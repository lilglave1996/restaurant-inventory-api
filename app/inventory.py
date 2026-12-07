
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
