import re
from typing import Any, Dict, Optional, Tuple
from sqlalchemy.orm import Session
import models

SI_PREFIXES = {
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "µ": 1e-6,
    "μ": 1e-6,
    "m": 1e-3,
    "": 1.0,
    "k": 1e3,
    "K": 1e3,
    "M": 1e6,
    "G": 1e9,
}

UNIT_ALIASES = {
    "ohm": "ohm",
    "ohms": "ohm",
    "ω": "ohm",
    "Ω": "ohm",
    "r": "ohm",
    "farad": "farad",
    "farads": "farad",
    "f": "farad",
    "henry": "henry",
    "henries": "henry",
    "h": "henry",
    "volt": "volt",
    "volts": "volt",
    "v": "volt",
    "ampere": "ampere",
    "amperes": "ampere",
    "amp": "ampere",
    "amps": "ampere",
    "a": "ampere",
    "watt": "watt",
    "watts": "watt",
    "w": "watt",
    "hertz": "hertz",
    "hz": "hertz",
    "gram": "gram",
    "grams": "gram",
    "g": "gram",
    "meter": "meter",
    "meters": "meter",
}

UNIT_SYMBOLS = {
    "ohm": "Ω",
    "farad": "F",
    "henry": "H",
    "volt": "V",
    "ampere": "A",
    "watt": "W",
    "hertz": "Hz",
    "gram": "g",
    "meter": "m",
    "pcs": "pcs",
}

SI_SCALE_ORDER = [
    (1e9, "G"),
    (1e6, "M"),
    (1e3, "k"),
    (1.0, ""),
    (1e-3, "m"),
    (1e-6, "µ"),
    (1e-9, "n"),
    (1e-12, "p"),
]


def normalize_unit_name(unit_raw: Optional[str]) -> str:
    if not unit_raw:
        return ""
    cleaned = unit_raw.strip()
    lower = cleaned.lower()
    if cleaned in UNIT_ALIASES:
        return UNIT_ALIASES[cleaned]
    if lower in UNIT_ALIASES:
        return UNIT_ALIASES[lower]
    return cleaned


def parse_engineering_value(raw: Any) -> Tuple[Optional[float], Optional[str]]:
    """
    Converte stringhe come '10k', '4k7', '100nF', '1uF', '10000 ohm', '0.000001'
    in (valore_float_SI, unita_canonica_o_None).
    """
    if raw is None or raw == "":
        return None, None
    if isinstance(raw, (int, float)):
        return float(raw), None

    text = str(raw).strip().replace(",", ".")
    if not text:
        return None, None

    # Notazione RKM: es. 4k7, 4R7, 2u2F, 1n5
    rkm_match = re.match(r"^([+-]?\d+)([pnuµμmkKMGRr])(\d+)\s*([a-zA-ZµμΩ]*)$", text)
    if rkm_match:
        whole, prefix_char, frac, unit_tail = rkm_match.groups()
        numeric = float(f"{whole}.{frac}")
        inferred_unit = None
        if prefix_char in ("R", "r"):
            multiplier = 1.0
            inferred_unit = "ohm"
        else:
            multiplier = SI_PREFIXES.get(prefix_char, 1.0)
        if unit_tail:
            u = normalize_unit_name(unit_tail)
            if u:
                inferred_unit = u
        return numeric * multiplier, inferred_unit

    # Notazione standard: <numero><spazio opzionale><prefisso + unità opzionali>
    std_match = re.match(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(.*)$", text)
    if not std_match:
        return None, None

    num_str, suffix = std_match.groups()
    try:
        base_num = float(num_str)
    except ValueError:
        return None, None

    suffix = suffix.strip()
    if not suffix:
        return base_num, None

    if suffix not in ("m", "M") and (suffix in UNIT_ALIASES or suffix.lower() in UNIT_ALIASES):
        return base_num, normalize_unit_name(suffix)

    if suffix.lower().startswith("meg"):
        rest = suffix[3:].strip()
        unit = normalize_unit_name(rest) if rest else None
        return base_num * 1e6, unit

    first_char = suffix[0]
    if first_char in SI_PREFIXES:
        multiplier = SI_PREFIXES[first_char]
        rest = suffix[1:].strip()
        unit = normalize_unit_name(rest) if rest else None
        if not rest or rest in UNIT_ALIASES or rest.lower() in UNIT_ALIASES:
            return base_num * multiplier, unit

    return base_num, normalize_unit_name(suffix)


def format_engineering_value(value: Any, unit: str = "") -> str:
    if value is None or value == "":
        return ""
    try:
        num = float(value)
    except (ValueError, TypeError):
        return f"{value} {unit}".strip()

    canonical_unit = normalize_unit_name(unit)
    symbol = UNIT_SYMBOLS.get(canonical_unit, canonical_unit or unit)

    if num == 0:
        return f"0 {symbol}".strip()

    abs_num = abs(num)
    chosen_scale = 1e-12
    chosen_prefix = "p"

    for scale, prefix in SI_SCALE_ORDER:
        if abs_num >= scale * 0.999999:
            chosen_scale = scale
            chosen_prefix = prefix
            break

    scaled = num / chosen_scale
    formatted_num = f"{scaled:.4g}"
    if "e" not in formatted_num and "." in formatted_num:
        formatted_num = formatted_num.rstrip("0").rstrip(".")

    if symbol:
        return f"{formatted_num} {chosen_prefix}{symbol}"
    return f"{formatted_num}{chosen_prefix}"


def clean_numeric_value(num: float) -> Any:
    if num.is_integer():
        return int(num)
    return float(f"{num:.12g}")


def normalize_metadata_for_category(metadata: Optional[Dict[str, Any]], category: Optional[models.Category]) -> Dict[str, Any]:
    if not metadata:
        return {}

    normalized = dict(metadata)
    if not category or not category.fields_schema:
        return normalized

    for field in category.fields_schema:
        key = field.get("key")
        ftype = field.get("type", "text")
        if not key or key not in normalized:
            continue

        raw_val = normalized[key]
        if raw_val is None or raw_val == "":
            continue

        if ftype == "engineering":
            parsed_num, parsed_unit = parse_engineering_value(raw_val)
            if parsed_num is not None:
                normalized[key] = clean_numeric_value(parsed_num)
                unit_field = field.get("unit_field") or "unit"
                if parsed_unit and not normalized.get(unit_field):
                    normalized[unit_field] = parsed_unit
                elif normalized.get(unit_field):
                    normalized[unit_field] = normalize_unit_name(str(normalized[unit_field]))
        elif ftype == "number":
            try:
                num_val = float(str(raw_val).replace(",", "."))
                normalized[key] = clean_numeric_value(num_val)
            except (ValueError, TypeError):
                pass
        elif ftype == "boolean":
            if isinstance(raw_val, str):
                normalized[key] = raw_val.strip().lower() in ("true", "1", "yes", "si", "sì")
            else:
                normalized[key] = bool(raw_val)

    return normalized


def build_formatted_context(item: models.Item, category: Optional[models.Category]) -> Dict[str, str]:
    meta = item.metadata_fields or {}
    ctx: Dict[str, str] = {
        "name": item.name or "",
        "qr_code": item.qr_code or "",
        "qty": str(item.quantity),
        "quantity": str(item.quantity),
        "unit": item.usage_unit or "pcs",
        "usage_unit": item.usage_unit or "pcs",
    }

    for k, v in meta.items():
        if v is None:
            ctx[k] = ""
        elif isinstance(v, bool):
            ctx[k] = "Yes" if v else "No"
        else:
            ctx[k] = str(v)

    if category and category.fields_schema:
        for field in category.fields_schema:
            key = field.get("key")
            if not key:
                continue
            if field.get("type") == "engineering":
                unit_field = field.get("unit_field") or "unit"
                unit_val = str(meta.get(unit_field, field.get("unit") or ""))
                formatted = format_engineering_value(meta.get(key), unit_val)
                ctx[f"{key}_formatted"] = formatted
                if key == "value":
                    ctx["value_formatted"] = formatted

    if "value_formatted" not in ctx and "value" in meta:
        ctx["value_formatted"] = format_engineering_value(meta.get("value"), str(meta.get("unit", "")))

    return ctx


def render_label_fields(item: models.Item, category: Optional[models.Category]) -> Tuple[str, str, str]:
    """
    Restituisce (titolo, sottotitolo, riga_extra) personalizzati per la categoria.
    """
    title = item.name
    usage_unit = item.usage_unit or "pcs"
    extra_line = f"Qty: {item.quantity} {usage_unit}"

    if not category:
        return title, extra_line, ""

    ctx = build_formatted_context(item, category)
    template = (category.label_template or "").strip()

    subtitle = ""
    if template:
        def repl(match):
            token = match.group(1).strip()
            return ctx.get(token, "")

        rendered = re.sub(r"\{([^}]+)\}", repl, template)
        parts = [p.strip() for p in rendered.split("|")]
        parts = [re.sub(r"\s+", " ", p).strip() for p in parts if re.sub(r"\s+", "", p)]
        subtitle = " | ".join(parts)

    if not subtitle and category.fields_schema:
        parts = []
        for field in category.fields_schema:
            if not field.get("show_on_label", False):
                continue
            key = field.get("key")
            if not key:
                continue
            if field.get("type") == "engineering":
                val = ctx.get(f"{key}_formatted", "")
            else:
                val = ctx.get(key, "")
            if val:
                parts.append(val)
        subtitle = " | ".join(parts[:3])

    if not subtitle:
        subtitle = category.name

    return title, subtitle, extra_line


DEFAULT_CATEGORIES = [
    {
        "name": "Elettronica",
        "slug": "electronics",
        "icon": "Cpu",
        "color": "cyan",
        "description": "Componenti elettronici (resistenze, condensatori, IC, moduli) con notazione ingegneristica SI.",
        "default_is_consumable": True,
        "default_usage_unit": "pcs",
        "track_usage": True,
        "label_template": "{component_type} {value_formatted} | {package} {rating}",
        "ai_instructions": (
            "Identify the electronic component precisely. "
            "Set 'component_type' to one of the standard types (Resistor, Capacitor, Inductor, Diode, LED, Transistor, MOSFET, IC / MCU, Crystal / Oscillator, Connector, Sensor, Module, Other). "
            "For 'value', ALWAYS output the numeric base SI value (e.g. a 10k resistor -> value: '10000', unit: 'ohm'; a 100nF capacitor -> value: '0.0000001', unit: 'farad'; a 1uF capacitor -> value: '0.000001', unit: 'farad'; a 4.7uH inductor -> value: '0.0000047', unit: 'henry'). "
            "Decode SMD codes like '103' (10000 ohm) or '104' (0.0000001 farad) and resistor color bands. "
            "Extract package/footprint (e.g. 0805, 0603, THT, TO-220, DIP-8), tolerance (e.g. ±1%, ±5%), voltage/power rating, and MPN if printed."
        ),
        "fields_schema": [
            {
                "key": "component_type",
                "label": "Tipo Componente",
                "type": "select",
                "options": [
                    "Resistor", "Capacitor", "Inductor", "Diode", "LED",
                    "Transistor", "MOSFET", "IC / MCU", "Crystal / Oscillator",
                    "Fuse", "Relay", "Switch", "Connector", "Sensor", "Module", "Other"
                ],
                "required": True,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "value",
                "label": "Valore (SI / es. 10k, 100nF)",
                "type": "engineering",
                "unit_field": "unit",
                "placeholder": "es. 10k, 4k7, 100nF, 1uF",
                "required": False,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "unit",
                "label": "Unità di misura",
                "type": "select",
                "options": ["ohm", "farad", "henry", "volt", "ampere", "watt", "hertz", "pcs"],
                "required": False,
                "show_on_card": False,
                "show_on_label": False,
            },
            {
                "key": "package",
                "label": "Package / Formato",
                "type": "text",
                "placeholder": "es. THT, 0805, 0603, TO-220, DIP-8",
                "required": False,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "tolerance",
                "label": "Tolleranza",
                "type": "text",
                "placeholder": "es. ±1%, ±5%, ±10%",
                "required": False,
                "show_on_card": True,
                "show_on_label": False,
            },
            {
                "key": "rating",
                "label": "Rating (V / W / A)",
                "type": "text",
                "placeholder": "es. 50V, 0.25W",
                "required": False,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "mpn",
                "label": "MPN / Sigla",
                "type": "text",
                "placeholder": "es. NE555P, 1N4148",
                "required": False,
                "show_on_card": False,
                "show_on_label": False,
            },
        ],
    },
    {
        "name": "Filamenti 3D",
        "slug": "filaments",
        "icon": "Disc",
        "color": "purple",
        "description": "Bobine e resine per stampa 3D con tracciamento grammi consumati.",
        "default_is_consumable": True,
        "default_usage_unit": "g",
        "track_usage": True,
        "label_template": "{material} {color} | {brand} {diameter}",
        "ai_instructions": (
            "Analyze the 3D printer filament spool or resin bottle. "
            "Extract 'material' (PLA, PLA+, PETG, ABS, ASA, TPU, PA, Resin), 'color', 'brand', 'diameter' (1.75mm or 2.85mm), 'nozzle_temp', and 'bed_temp'. "
            "Set 'quantity' to the net weight in grams if visible (e.g. 1000 for 1kg spool)."
        ),
        "fields_schema": [
            {
                "key": "material",
                "label": "Materiale",
                "type": "select",
                "options": ["PLA", "PLA+", "PETG", "ABS", "ASA", "TPU", "PA / Nylon", "PC", "Resin", "Other"],
                "required": True,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "color",
                "label": "Colore",
                "type": "text",
                "placeholder": "es. Matte Black, Bianco",
                "required": False,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "brand",
                "label": "Marca",
                "type": "text",
                "placeholder": "es. Bambu Lab, eSUN, Prusament",
                "required": False,
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "diameter",
                "label": "Diametro",
                "type": "select",
                "options": ["1.75mm", "2.85mm", "N/A"],
                "required": False,
                "show_on_card": False,
                "show_on_label": True,
            },
            {
                "key": "nozzle_temp",
                "label": "Temp. Ugello",
                "type": "text",
                "placeholder": "es. 200-220°C",
                "required": False,
                "show_on_card": True,
                "show_on_label": False,
            },
            {
                "key": "bed_temp",
                "label": "Temp. Piatto",
                "type": "text",
                "placeholder": "es. 60°C",
                "required": False,
                "show_on_card": False,
                "show_on_label": False,
            },
        ],
    },
    {
        "name": "Cibo / Dispensa",
        "slug": "food",
        "icon": "Package",
        "color": "amber",
        "description": "Alimenti, scorte dispensa e congelatore con data di scadenza.",
        "default_is_consumable": True,
        "default_usage_unit": "pcs",
        "track_usage": True,
        "label_template": "{brand} | Scad: {expiry_date}",
        "ai_instructions": (
            "Identify the food or pantry item, its brand, net weight/volume (e.g. '500g', '1L'), "
            "storage type ('Ambient', 'Fridge', 'Freezer'), and expiration date formatted as YYYY-MM-DD if visible."
        ),
        "fields_schema": [
            {
                "key": "brand",
                "label": "Marca",
                "type": "text",
                "placeholder": "es. Barilla, Mutti",
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "expiry_date",
                "label": "Scadenza",
                "type": "date",
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "net_weight",
                "label": "Peso / Volume",
                "type": "text",
                "placeholder": "es. 500g, 1L",
                "show_on_card": True,
                "show_on_label": False,
            },
            {
                "key": "storage",
                "label": "Conservazione",
                "type": "select",
                "options": ["Ambient", "Fridge", "Freezer"],
                "show_on_card": True,
                "show_on_label": False,
            },
            {
                "key": "opened",
                "label": "Aperto",
                "type": "boolean",
                "show_on_card": True,
                "show_on_label": False,
            },
        ],
    },
    {
        "name": "Ferramenta / Viteria",
        "slug": "hardware",
        "icon": "Wrench",
        "color": "emerald",
        "description": "Viti, bulloni, dadi, rondelle, inserti filettati e minuteria meccanica.",
        "default_is_consumable": True,
        "default_usage_unit": "pcs",
        "track_usage": True,
        "label_template": "{thread_size}x{length_mm}mm {head_type} | {material}",
        "ai_instructions": (
            "Identify the mechanical fastener: fastener_type (Screw, Bolt, Nut, Washer, Insert, Bearing, Other), "
            "metric thread_size (e.g. M2, M3, M4, M5), length_mm as a number, head_type (Hex Socket, Phillips, Countersunk, Button, Pan), and material."
        ),
        "fields_schema": [
            {
                "key": "fastener_type",
                "label": "Tipo",
                "type": "select",
                "options": ["Screw", "Bolt", "Nut", "Washer", "Heat Insert", "Bearing", "Spacer", "Other"],
                "show_on_card": True,
                "show_on_label": False,
            },
            {
                "key": "thread_size",
                "label": "Filetto / Misura",
                "type": "text",
                "placeholder": "es. M3, M4, 608ZZ",
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "length_mm",
                "label": "Lunghezza (mm)",
                "type": "number",
                "placeholder": "es. 12",
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "head_type",
                "label": "Testa / Impronta",
                "type": "select",
                "options": ["Hex Socket", "Countersunk", "Button", "Pan", "Phillips", "Hex", "N/A"],
                "show_on_card": True,
                "show_on_label": True,
            },
            {
                "key": "material",
                "label": "Materiale",
                "type": "select",
                "options": ["Stainless A2", "Black Oxide", "Zinc Plated", "Brass", "Nylon", "Aluminum", "Steel"],
                "show_on_card": True,
                "show_on_label": True,
            },
        ],
    },
]


def seed_default_categories(db: Session):
    seeded = db.query(models.Setting).filter(models.Setting.key == "categories_seeded").first()
    if seeded and seeded.value == "true":
        return

    for cat_data in DEFAULT_CATEGORIES:
        existing = db.query(models.Category).filter(models.Category.slug == cat_data["slug"]).first()
        if not existing:
            db.add(models.Category(**cat_data))

    if not seeded:
        db.add(models.Setting(key="categories_seeded", value="true"))
    else:
        seeded.value = "true"
    db.commit()