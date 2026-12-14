from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class LocationBase(BaseModel):
    name: str
    location_type: str = "box"
    description: Optional[str] = None
    parent_id: Optional[int] = None
    qr_code: Optional[str] = None

class LocationCreate(LocationBase):
    pass

class LocationUpdate(BaseModel):
    name: Optional[str] = None
    location_type: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[int] = None
    qr_code: Optional[str] = None

class Location(LocationBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class CategoryFieldSchema(BaseModel):
    key: str
    label: str
    type: str = "text"
    options: Optional[List[str]] = None
    unit: Optional[str] = None
    unit_field: Optional[str] = None
    required: bool = False
    placeholder: Optional[str] = None
    show_on_card: bool = True
    show_on_label: bool = True


class CategoryBase(BaseModel):
    name: str
    slug: Optional[str] = None
    icon: str = "Tag"
    color: str = "indigo"
    description: Optional[str] = None
    default_is_consumable: bool = False
    default_usage_unit: str = "pcs"
    track_usage: bool = True
    fields_schema: List[CategoryFieldSchema] = []
    ai_instructions: Optional[str] = None
    label_template: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    default_is_consumable: Optional[bool] = None
    default_usage_unit: Optional[str] = None
    track_usage: Optional[bool] = None
    fields_schema: Optional[List[CategoryFieldSchema]] = None
    ai_instructions: Optional[str] = None
    label_template: Optional[str] = None

class Category(CategoryBase):
    id: int
    slug: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    location_id: Optional[int] = None
    category_id: Optional[int] = None
    quantity: int = 1
    usage_unit: str = "pcs"
    is_consumable: bool = False
    qr_code: Optional[str] = None
    source_url: Optional[str] = None
    metadata_fields: Optional[Dict[str, Any]] = None

class ItemCreate(ItemBase):
    pass

class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location_id: Optional[int] = None
    category_id: Optional[int] = None
    quantity: Optional[int] = None
    usage_unit: Optional[str] = None
    is_consumable: Optional[bool] = None
    qr_code: Optional[str] = None
    source_url: Optional[str] = None
    metadata_fields: Optional[Dict[str, Any]] = None

class Item(ItemBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ItemUsageCreate(BaseModel):
    action: str = "use"
    amount: int
    note: Optional[str] = None


class ItemUsageLog(BaseModel):
    id: int
    item_id: int
    action: str
    quantity_delta: int
    quantity_after: int
    note: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ItemUsageResponse(BaseModel):
    item: Item
    log: ItemUsageLog


class SettingsUpdate(BaseModel):
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None

    print_enabled: Optional[bool] = None
    printer_transport: Optional[str] = None
    printer_language: Optional[str] = None
    label_width: Optional[int] = None
    label_height: Optional[int] = None
    printer_ip: Optional[str] = None
    printer_ble_name_prefix: Optional[str] = None

class SettingsResponse(BaseModel):
    gemini_api_key: str
    gemini_model: str
    available_models: List[str]

    print_enabled: bool
    printer_transport: str
    printer_language: str
    label_width: int
    label_height: int
    printer_ip: str
    printer_ble_name_prefix: str