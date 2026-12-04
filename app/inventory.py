from flask import Blueprint, g, jsonify

from app.auth import require_auth


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory-items"
)


@inventory_bp.get("")
@require_auth
def list_inventory_items():
    return jsonify({
        "message": "Authenticated inventory access",
        "user_id": g.current_user_id
    }), 200
