import random
import re
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import String, cast
from fastapi import HTTPException
import models, schemas, printer, category_utils


# --- Locations ---
def generate_unique_location_id(db: Session) -> int:
    while True:
        candidate_id = random.randint(100000, 999999)
        existing = db.query(models.Location).filter(models.Location.id == candidate_id).first()
        if not existing:
            return candidate_id

def get_location(db: Session, location_id: int):
    return db.query(models.Location).filter(models.Location.id == location_id).first()

def get_location_by_qr(db: Session, qr_code: str):
    loc = db.query(models.Location).filter(models.Location.qr_code == qr_code).first()
    if loc:
        return loc

    normalized_id = qr_code.replace("BOX-", "").replace("LOC-", "").strip()
    if normalized_id.isdigit():
        return db.query(models.Location).filter(models.Location.id == int(normalized_id)).first()

    return None

def get_locations(db: Session, skip: int = 0, limit: int = 200):
    return db.query(models.Location).offset(skip).limit(limit).all()

def create_location(db: Session, location: schemas.LocationCreate):
    loc_data = location.model_dump()
    db_location = models.Location(**loc_data)
    db_location.id = generate_unique_location_id(db)

    if not db_location.qr_code:
        prefix = "BOX" if db_location.location_type in ["box", "drawer"] else "LOC"
        db_location.qr_code = f"{prefix}-{db_location.id}"

    db.add(db_location)
    db.commit()
    db.refresh(db_location)
    return db_location

def update_location(db: Session, location_id: int, location: schemas.LocationUpdate):
    db_location = get_location(db, location_id)
    if db_location:
        update_data = location.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_location, key, value)
        db.commit()
        db.refresh(db_location)
    return db_location

def delete_location(db: Session, location_id: int):
    db_location = get_location(db, location_id)
    if db_location:
        printer.delete_label_image(location_id, prefix="loc")
        db.query(models.Item).filter(models.Item.location_id == location_id).update({"location_id": None})
        db.delete(db_location)
        db.commit()
    return db_location


# --- Categories ---
def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "category"

def _ensure_unique_slug(db: Session, base_slug: str, exclude_id: Optional[int] = None) -> str:
    candidate = _slugify(base_slug)
    counter = 1
    while True:
        q = db.query(models.Category).filter(models.Category.slug == candidate)
        if exclude_id is not None:
            q = q.filter(models.Category.id != exclude_id)
        if not q.first():
            return candidate
        counter += 1
        candidate = f"{_slugify(base_slug)}-{counter}"

def get_categories(db: Session):
    return db.query(models.Category).order_by(models.Category.name.asc()).all()

def get_category(db: Session, category_id: int):
    return db.query(models.Category).filter(models.Category.id == category_id).first()

def get_category_by_slug(db: Session, slug: str):
    return db.query(models.Category).filter(models.Category.slug == slug).first()

def create_category(db: Session, category: schemas.CategoryCreate):
    existing_name = db.query(models.Category).filter(models.Category.name == category.name.strip()).first()
    if existing_name:
        raise HTTPException(status_code=400, detail=f"Category '{category.name}' already exists.")

    cat_data = category.model_dump()
    cat_data["name"] = cat_data["name"].strip()
    cat_data["slug"] = _ensure_unique_slug(db, cat_data.get("slug") or cat_data["name"])
    db_cat = models.Category(**cat_data)
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat

def update_category(db: Session, category_id: int, category: schemas.CategoryUpdate):
    db_cat = get_category(db, category_id)
    if not db_cat:
        return None
    update_data = category.model_dump(exclude_unset=True)
    if "name" in update_data and update_data["name"]:
        update_data["name"] = update_data["name"].strip()
        conflict = db.query(models.Category).filter(
            models.Category.name == update_data["name"],
            models.Category.id != category_id
        ).first()
        if conflict:
            raise HTTPException(status_code=400, detail=f"Category '{update_data['name']}' already exists.")
    if "slug" in update_data and update_data["slug"]:
        update_data["slug"] = _ensure_unique_slug(db, update_data["slug"], exclude_id=category_id)

    for key, value in update_data.items():
        setattr(db_cat, key, value)
    db.commit()
    db.refresh(db_cat)
    return db_cat

def duplicate_category(db: Session, category_id: int):
    src = get_category(db, category_id)
    if not src:
        return None

    base_name = f"{src.name} (Copy)"
    name = base_name
    idx = 2
    while db.query(models.Category).filter(models.Category.name == name).first():
        name = f"{src.name} (Copy {idx})"
        idx += 1

    cloned = models.Category(
        name=name,
        slug=_ensure_unique_slug(db, name),
        icon=src.icon,
        color=src.color,
        description=src.description,
        default_is_consumable=src.default_is_consumable,
        default_usage_unit=src.default_usage_unit,
        track_usage=src.track_usage,
        fields_schema=src.fields_schema,
        ai_instructions=src.ai_instructions,
        label_template=src.label_template,
    )
    db.add(cloned)
    db.commit()
    db.refresh(cloned)
    return cloned

def delete_category(db: Session, category_id: int):
    db_cat = get_category(db, category_id)
    if db_cat:
        db.query(models.Item).filter(models.Item.category_id == category_id).update({"category_id": None})
        db.delete(db_cat)
        db.commit()
    return db_cat


# --- Items ---
def generate_unique_item_id(db: Session) -> int:
    while True:
        candidate_id = random.randint(100000, 999999)
        existing = db.query(models.Item).filter(models.Item.id == candidate_id).first()
        if not existing:
            return candidate_id

def get_item(db: Session, item_id: int):
    return db.query(models.Item).filter(models.Item.id == item_id).first()

def get_item_by_qr(db: Session, qr_code: str):
    item = db.query(models.Item).filter(models.Item.qr_code == qr_code).first()
    if item:
        return item

    normalized_id = qr_code.replace("ITM-", "").strip()
    if normalized_id.isdigit():
        return db.query(models.Item).filter(models.Item.id == int(normalized_id)).first()

    return None

def get_items(db: Session, skip: int = 0, limit: int = 500, category_id: Optional[int] = None):
    q = db.query(models.Item)
    if category_id is not None:
        q = q.filter(models.Item.category_id == category_id)
    return q.offset(skip).limit(limit).all()

def get_items_by_location(db: Session, location_id: int):
    return db.query(models.Item).filter(models.Item.location_id == location_id).all()

def create_item(db: Session, item: schemas.ItemCreate):
    item_data = item.model_dump()
    category = get_category(db, item_data["category_id"]) if item_data.get("category_id") else None

    if item_data.get("metadata_fields"):
        item_data["metadata_fields"] = category_utils.normalize_metadata_for_category(
            item_data["metadata_fields"], category
        )

    db_item = models.Item(**item_data)
    db_item.id = generate_unique_item_id(db)

    if not db_item.qr_code:
        db_item.qr_code = f"ITM-{db_item.id}"

    db.add(db_item)
    db.commit()
    db.refresh(db_item)

    if db_item.quantity > 0:
        initial_log = models.ItemUsageLog(
            item_id=db_item.id,
            action="restock",
            quantity_delta=db_item.quantity,
            quantity_after=db_item.quantity,
            note="Initial stock",
        )
        db.add(initial_log)
        db.commit()

    return db_item

def update_item(db: Session, item_id: int, item: schemas.ItemUpdate):
    db_item = get_item(db, item_id)
    if db_item:
        old_qty = db_item.quantity
        update_data = item.model_dump(exclude_unset=True)
        target_cat_id = update_data.get("category_id", db_item.category_id)
        category = get_category(db, target_cat_id) if target_cat_id else None

        if "metadata_fields" in update_data and update_data["metadata_fields"] is not None:
            update_data["metadata_fields"] = category_utils.normalize_metadata_for_category(
                update_data["metadata_fields"], category
            )

        for key, value in update_data.items():
            setattr(db_item, key, value)

        if "quantity" in update_data and update_data["quantity"] != old_qty:
            delta = update_data["quantity"] - old_qty
            db.add(models.ItemUsageLog(
                item_id=db_item.id,
                action="restock" if delta > 0 else "use",
                quantity_delta=delta,
                quantity_after=db_item.quantity,
                note="Quick quantity update",
            ))

        db.commit()
        db.refresh(db_item)
    return db_item

def delete_item(db: Session, item_id: int):
    db_item = get_item(db, item_id)
    if db_item:
        printer.delete_label_image(item_id, prefix="item")
        db.delete(db_item)
        db.commit()
    return db_item

def search_items(db: Session, query: str, category_id: Optional[int] = None):
    search_term = f"%{query}%"
    base_q = db.query(models.Item)
    if category_id is not None:
        base_q = base_q.filter(models.Item.category_id == category_id)

    text_matches = base_q.filter(
        models.Item.name.ilike(search_term) |
        models.Item.description.ilike(search_term) |
        models.Item.qr_code.ilike(search_term) |
        cast(models.Item.metadata_fields, String).ilike(search_term)
    ).all()

    parsed_num, parsed_unit = category_utils.parse_engineering_value(query)
    if parsed_num is None:
        return text_matches

    matched_ids = {item.id for item in text_matches}
    all_candidates = base_q.all()
    for item in all_candidates:
        if item.id in matched_ids or not item.metadata_fields:
            continue
        raw_val = item.metadata_fields.get("value")
        if raw_val is None:
            continue
        try:
            item_num = float(raw_val)
        except (ValueError, TypeError):
            continue

        tolerance = max(abs(parsed_num) * 1e-6, 1e-15)
        if abs(item_num - parsed_num) <= tolerance:
            if parsed_unit:
                item_unit = category_utils.normalize_unit_name(str(item.metadata_fields.get("unit", "")))
                if item_unit and item_unit != parsed_unit:
                    continue
            text_matches.append(item)
            matched_ids.add(item.id)

    return text_matches


# --- Item Lifecycle / Usage Logs ---
def record_item_usage(db: Session, item_id: int, usage: schemas.ItemUsageCreate):
    db_item = get_item(db, item_id)
    if not db_item:
        return None

    action = usage.action.lower().strip()
    if action not in ("use", "restock", "adjust"):
        raise HTTPException(status_code=400, detail="Invalid action. Must be 'use', 'restock', or 'adjust'.")

    if usage.amount < 0:
        raise HTTPException(status_code=400, detail="Amount must be a non-negative integer.")

    old_qty = db_item.quantity or 0
    if action == "use":
        if usage.amount == 0:
            raise HTTPException(status_code=400, detail="Usage amount must be greater than 0.")
        if usage.amount > old_qty:
            raise HTTPException(
                status_code=400,
                detail=f"Stock insufficiente (disponibile: {old_qty} {db_item.usage_unit or 'pcs'})."
            )
        new_qty = old_qty - usage.amount
        delta = -usage.amount
    elif action == "restock":
        if usage.amount == 0:
            raise HTTPException(status_code=400, detail="Restock amount must be greater than 0.")
        new_qty = old_qty + usage.amount
        delta = usage.amount
    else:
        new_qty = usage.amount
        delta = new_qty - old_qty

    db_item.quantity = new_qty
    log = models.ItemUsageLog(
        item_id=db_item.id,
        action=action,
        quantity_delta=delta,
        quantity_after=new_qty,
        note=usage.note.strip() if usage.note else None,
    )
    db.add(log)
    db.commit()
    db.refresh(db_item)
    db.refresh(log)
    return {"item": db_item, "log": log}

def get_item_usage_logs(db: Session, item_id: int, limit: int = 50):
    return (
        db.query(models.ItemUsageLog)
        .filter(models.ItemUsageLog.item_id == item_id)
        .order_by(models.ItemUsageLog.created_at.desc(), models.ItemUsageLog.id.desc())
        .limit(limit)
        .all()
    )


# --- Settings ---
def get_setting_value(db: Session, key: str, default: str = "") -> str:
    setting = db.query(models.Setting).filter(models.Setting.key == key).first()
    return setting.value if setting and setting.value else default

def set_setting_value(db: Session, key: str, value: str):
    setting = db.query(models.Setting).filter(models.Setting.key == key).first()
    if not setting:
        setting = models.Setting(key=key, value=value)
        db.add(setting)
    else:
        setting.value = value
    db.commit()
    db.refresh(setting)
    return setting