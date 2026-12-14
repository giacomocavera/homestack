from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, JSON, Text
from sqlalchemy.orm import relationship, backref
from datetime import datetime, timezone
from database import Base


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    location_type = Column(String, default="box", nullable=False)
    parent_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    description = Column(Text, nullable=True)
    qr_code = Column(String, unique=True, index=True, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    children = relationship(
        "Location",
        backref=backref("parent", remote_side=[id])
    )
    items = relationship("Item", back_populates="location")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    icon = Column(String, default="Tag", nullable=False)
    color = Column(String, default="indigo", nullable=False)
    description = Column(Text, nullable=True)
    default_is_consumable = Column(Boolean, default=False, nullable=False)
    default_usage_unit = Column(String, default="pcs", nullable=False)
    track_usage = Column(Boolean, default=True, nullable=False)
    fields_schema = Column(JSON, default=list, nullable=False)
    ai_instructions = Column(Text, nullable=True)
    label_template = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    items = relationship("Item", back_populates="category")


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(Text, nullable=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    quantity = Column(Integer, default=1)
    usage_unit = Column(String, default="pcs", nullable=False)
    is_consumable = Column(Boolean, default=False)
    qr_code = Column(String, unique=True, index=True, nullable=True)
    source_url = Column(String, nullable=True)
    metadata_fields = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    location = relationship("Location", back_populates="items")
    category = relationship("Category", back_populates="items")
    usage_logs = relationship(
        "ItemUsageLog",
        back_populates="item",
        cascade="all, delete-orphan",
        order_by="ItemUsageLog.created_at.desc()"
    )


class ItemUsageLog(Base):
    __tablename__ = "item_usage_logs"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String, nullable=False)
    quantity_delta = Column(Integer, nullable=False)
    quantity_after = Column(Integer, nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    item = relationship("Item", back_populates="usage_logs")


class Setting(Base):
    __tablename__ = "settings"

    key = Column(String, primary_key=True, index=True)
    value = Column(String, nullable=True)