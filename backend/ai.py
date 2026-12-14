import os
import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List, Optional
from sqlalchemy.orm import Session
import crud, category_utils
from database import SessionLocal

AVAILABLE_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-flash-lite-latest"
]


class MetadataField(BaseModel):
    key: str = Field(description="The exact attribute key name, e.g. 'component_type', 'value', 'unit', 'package', 'brand'.")
    value: str = Field(description="The attribute value as string (for SI engineering values use numeric base value, e.g. '10000' or '0.000001').")


class AIItemExtraction(BaseModel):
    name: str = Field(
        description="A short, concise, generic name (2 to 4 words maximum). Never include package sizes, voltages, resistances, capacitances, or part numbers here."
    )
    description: str = Field(description="A brief description of what the item is and its potential use.")
    quantity: int = Field(description="Estimated quantity. 1 for unique items, or estimated count / net grams for bulk items.")
    is_consumable: bool = Field(description="True if consumable or bulk components.")
    usage_unit: str = Field(description="Unit for quantity tracking, e.g. 'pcs', 'g', 'm', 'ml'.")
    suggested_category_slug: Optional[str] = Field(
        default=None,
        description="The slug of the matching category from the provided list, or null if none matches."
    )
    metadata_fields: List[MetadataField] = Field(description="All technical specifications and category attributes must be placed here.")


def get_gemini_client_and_model(db: Session = None):
    api_key = ""
    model_name = ""

    if db is not None:
        try:
            api_key = crud.get_setting_value(db, "gemini_api_key")
            model_name = crud.get_setting_value(db, "gemini_model")
        except Exception:
            pass

    api_key = api_key or os.getenv("GEMINI_API_KEY", "")
    model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not api_key:
        raise ValueError("Gemini API key is not configured. Please set it in Settings.")

    client = genai.Client(api_key=api_key)
    return client, model_name


def _build_category_prompt_section(categories, selected_category=None) -> str:
    if selected_category:
        schema_desc = json.dumps(selected_category.fields_schema or [], ensure_ascii=False)
        extra_rules = selected_category.ai_instructions or ""
        return f"""
        TARGET CATEGORY: '{selected_category.name}' (slug: '{selected_category.slug}')
        Default usage_unit: '{selected_category.default_usage_unit}'
        Default is_consumable: {selected_category.default_is_consumable}
        Category custom extraction rules: {extra_rules}
        REQUIRED ATTRIBUTE KEYS FOR metadata_fields:
        {schema_desc}

        You MUST set 'suggested_category_slug' to '{selected_category.slug}'.
        Extract values using the EXACT 'key' names defined in REQUIRED ATTRIBUTE KEYS above whenever applicable.
        For fields with type 'engineering', store the pure base SI numeric value in that key (e.g. 10k ohm -> '10000', 1uF -> '0.000001') and the canonical unit ('ohm', 'farad', 'henry', 'volt', 'ampere', 'watt', 'hertz') in its paired unit field.
        """

    if not categories:
        return "No predefined categories available. Set 'suggested_category_slug' to null."

    cat_summaries = []
    for cat in categories:
        keys = [f.get("key") for f in (cat.fields_schema or []) if f.get("key")]
        cat_summaries.append({
            "slug": cat.slug,
            "name": cat.name,
            "description": cat.description,
            "usage_unit": cat.default_usage_unit,
            "expected_keys": keys,
            "rules": cat.ai_instructions or ""
        })

    return f"""
    AVAILABLE CATEGORIES:
    {json.dumps(cat_summaries, ensure_ascii=False)}

    If the item clearly belongs to one of the available categories, set 'suggested_category_slug' to that category's 'slug', use its 'usage_unit', follow its 'rules', and populate 'metadata_fields' using its exact 'expected_keys'.
    For any 'engineering' value (like resistor/capacitor values), ALWAYS store the numeric base SI value (e.g. '10000' with unit 'ohm', or '0.000001' with unit 'farad') as separate attributes, NOT in 'name'.
    If none fits, set 'suggested_category_slug' to null and extract useful generic attributes.
    """


def analyze_image_with_gemini(*args, **kwargs) -> dict:
    db = kwargs.get("db")
    image_bytes = kwargs.get("image_bytes")
    mime_type = kwargs.get("mime_type")
    category_id = kwargs.get("category_id")

    if args:
        if isinstance(args[0], bytes):
            image_bytes = args[0]
            if len(args) > 1:
                mime_type = args[1]
            if len(args) > 2:
                db = args[2]
        else:
            db = args[0]
            if len(args) > 1:
                image_bytes = args[1]
            if len(args) > 2:
                mime_type = args[2]

    if not image_bytes or not mime_type:
        raise ValueError("Both image_bytes and mime_type are required.")

    close_db_session = False
    if db is None:
        db = SessionLocal()
        close_db_session = True

    try:
        client, model_name = get_gemini_client_and_model(db)

        all_categories = crud.get_categories(db)
        selected_category = crud.get_category(db, category_id) if category_id else None
        category_prompt = _build_category_prompt_section(all_categories, selected_category)

        prompt = f"""
        You are an expert warehouse manager for an engineering and maker workspace.
        Analyze the provided image of an item.
        Identify the item and extract all useful information to catalog it in an inventory system.
        Pay attention to brands, part numbers, text printed on packaging, color codes, SMD markings, and object type.

        IMPORTANT NAMING RULE:
        Keep the 'name' field strictly short and generic (e.g. 'Ceramic Capacitor', 'Metal Film Resistor', 'PLA Filament', 'Hex Screw').
        Move ALL specific parameters, values, voltages, chipsets, materials, or dimensions into 'metadata_fields'.

        {category_prompt}

        Ignore codes that are not useful for identifying or sourcing the item.
        Do NOT extract or store:
        - Barcodes (EAN, UPC, GTIN, QR codes, etc.)
        """

        response = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AIItemExtraction,
                temperature=0.2,
            ),
        )

        extracted_data = AIItemExtraction.model_validate_json(response.text)

        matched_category = selected_category
        if not matched_category and extracted_data.suggested_category_slug:
            matched_category = crud.get_category_by_slug(db, extracted_data.suggested_category_slug)

        flat_metadata = {field.key: field.value for field in extracted_data.metadata_fields}
        normalized_metadata = category_utils.normalize_metadata_for_category(flat_metadata, matched_category)

        result_dict = extracted_data.model_dump()
        result_dict["metadata_fields"] = normalized_metadata
        result_dict["suggested_category_id"] = matched_category.id if matched_category else None
        if matched_category and not result_dict.get("usage_unit"):
            result_dict["usage_unit"] = matched_category.default_usage_unit

        return result_dict

    finally:
        if close_db_session and db is not None:
            db.close()