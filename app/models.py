from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(254), nullable=False, unique=True)

    password_hash = db.Column(db.String(255), nullable=False)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now()
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user",
        server_default="user"
    )
    inventory_items = db.relationship("InventoryItem", back_populates="user")


class InventoryItem(db.Model):
    __tablename__ = "inventory_items"

    __table_args__ = (
        db.CheckConstraint(
            "quantity >= 0",
            name="ck_inventory_items_quantity_nonnegative"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)

    quantity = db.Column(db.Numeric(10, 2), nullable=False)

    unit = db.Column(db.String(30), nullable=False)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now()
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now(),
        onupdate=db.func.now()
    )
    user = db.relationship("User", back_populates="inventory_items")
