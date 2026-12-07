from decimal import Decimal, InvalidOperation


class ValidationError(ValueError):
    """Raised when request payload validation fails."""


def validate_inventory_payload(data, *, partial=False):
    """Validate and normalize inventory creation or update data."""

    if not isinstance(data, dict):
        raise ValidationError(
            "A valid JSON object is required"
        )

    if partial and not data:
        raise ValidationError(
            "At least one editable field is required"
        )

    allowed_fields = {"name", "quantity", "unit"}

    if set(data) - allowed_fields:
        raise ValidationError(
            "Only name, quantity, and unit are allowed"
        )

    validated = {}

    if not partial or "name" in data:
        name = data.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Name is required")

        name = name.strip()

        if len(name) > 120:
            raise ValidationError(
                "Name must not exceed 120 characters"
            )

        validated["name"] = name

    if not partial or "unit" in data:
        unit = data.get("unit")

        if not isinstance(unit, str) or not unit.strip():
            raise ValidationError("Unit is required")

        unit = unit.strip()

        if len(unit) > 30:
            raise ValidationError(
                "Unit must not exceed 30 characters"
            )

        validated["unit"] = unit

    if not partial or "quantity" in data:
        quantity = data.get("quantity")

        if isinstance(quantity, bool) or not isinstance(
            quantity, (int, float, str)
        ):
            raise ValidationError(
                "Quantity must be a valid number"
            )

        try:
            quantity = Decimal(str(quantity))
        except (InvalidOperation, ValueError):
            raise ValidationError(
                "Quantity must be a valid number"
            )

        if not quantity.is_finite() or quantity < 0:
            raise ValidationError(
                "Quantity must be finite and nonnegative"
            )

        if quantity > Decimal("99999999.99"):
            raise ValidationError(
                "Quantity exceeds the maximum allowed value"
            )

        if quantity != quantity.quantize(Decimal("0.01")):
            raise ValidationError(
                "Quantity must not exceed two decimal places"
            )

        validated["quantity"] = quantity

    return validated
