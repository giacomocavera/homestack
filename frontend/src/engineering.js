const SI_PREFIXES = {
  p: 1e-12,
  n: 1e-9,
  u: 1e-6,
  'µ': 1e-6,
  'μ': 1e-6,
  m: 1e-3,
  '': 1,
  k: 1e3,
  K: 1e3,
  M: 1e6,
  G: 1e9,
};

const UNIT_ALIASES = {
  ohm: 'ohm',
  ohms: 'ohm',
  'ω': 'ohm',
  'Ω': 'ohm',
  r: 'ohm',
  farad: 'farad',
  farads: 'farad',
  f: 'farad',
  henry: 'henry',
  henries: 'henry',
  h: 'henry',
  volt: 'volt',
  volts: 'volt',
  v: 'volt',
  ampere: 'ampere',
  amperes: 'ampere',
  amp: 'ampere',
  amps: 'ampere',
  a: 'ampere',
  watt: 'watt',
  watts: 'watt',
  w: 'watt',
  hertz: 'hertz',
  hz: 'hertz',
};

const UNIT_SYMBOLS = {
  ohm: 'Ω',
  farad: 'F',
  henry: 'H',
  volt: 'V',
  ampere: 'A',
  watt: 'W',
  hertz: 'Hz',
  gram: 'g',
  meter: 'm',
  pcs: 'pcs',
};

const SI_SCALE_ORDER = [
  [1e9, 'G'],
  [1e6, 'M'],
  [1e3, 'k'],
  [1, ''],
  [1e-3, 'm'],
  [1e-6, 'µ'],
  [1e-9, 'n'],
  [1e-12, 'p'],
];

export function normalizeUnitName(unitRaw) {
  if (!unitRaw) return '';
  const cleaned = String(unitRaw).trim();
  const lower = cleaned.toLowerCase();
  return UNIT_ALIASES[cleaned] || UNIT_ALIASES[lower] || cleaned;
}

export function parseEngineeringValue(raw) {
  if (raw === null || raw === undefined || raw === '') return { value: null, unit: null };
  if (typeof raw === 'number' && !Number.isNaN(raw)) return { value: raw, unit: null };

  const text = String(raw).trim().replace(',', '.');
  if (!text) return { value: null, unit: null };

  // Notazione RKM: es. 4k7, 4R7, 2u2F
  const rkmMatch = text.match(/^([+-]?\d+)([pnuµμmkKMGRr])(\d+)\s*([a-zA-ZµμΩ]*)$/);
  if (rkmMatch) {
    const [, whole, prefixChar, frac, unitTail] = rkmMatch;
    const numeric = parseFloat(`${whole}.${frac}`);
    let multiplier = 1;
    let inferredUnit = null;
    if (prefixChar === 'R' || prefixChar === 'r') {
      inferredUnit = 'ohm';
    } else {
      multiplier = SI_PREFIXES[prefixChar] ?? 1;
    }
    if (unitTail) {
      inferredUnit = normalizeUnitName(unitTail);
    }
    return { value: Number((numeric * multiplier).toPrecision(12)), unit: inferredUnit };
  }

  const stdMatch = text.match(/^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(.*)$/);
  if (!stdMatch) return { value: null, unit: null };

  const baseNum = parseFloat(stdMatch[1]);
  if (Number.isNaN(baseNum)) return { value: null, unit: null };

  const suffix = stdMatch[2].trim();
  if (!suffix) return { value: baseNum, unit: null };

  if (suffix !== 'm' && suffix !== 'M' && (UNIT_ALIASES[suffix] || UNIT_ALIASES[suffix.toLowerCase()])) {
    return { value: baseNum, unit: normalizeUnitName(suffix) };
  }

  if (suffix.toLowerCase().startsWith('meg')) {
    const rest = suffix.slice(3).trim();
    return {
      value: Number((baseNum * 1e6).toPrecision(12)),
      unit: rest ? normalizeUnitName(rest) : null,
    };
  }

  const firstChar = suffix[0];
  if (Object.prototype.hasOwnProperty.call(SI_PREFIXES, firstChar)) {
    const multiplier = SI_PREFIXES[firstChar];
    const rest = suffix.slice(1).trim();
    const unit = rest ? normalizeUnitName(rest) : null;
    if (!rest || UNIT_ALIASES[rest] || UNIT_ALIASES[rest.toLowerCase()]) {
      return { value: Number((baseNum * multiplier).toPrecision(12)), unit };
    }
  }

  return { value: baseNum, unit: normalizeUnitName(suffix) };
}

export function formatEngineeringValue(value, unit = '') {
  if (value === null || value === undefined || value === '') return '';
  const num = Number(value);
  if (Number.isNaN(num)) return `${value} ${unit}`.trim();

  const canonical = normalizeUnitName(unit);
  const symbol = UNIT_SYMBOLS[canonical] || canonical || unit || '';

  if (num === 0) return `0 ${symbol}`.trim();

  const absNum = Math.abs(num);
  let chosenScale = 1e-12;
  let chosenPrefix = 'p';

  for (const [scale, prefix] of SI_SCALE_ORDER) {
    if (absNum >= scale * 0.999999) {
      chosenScale = scale;
      chosenPrefix = prefix;
      break;
    }
  }

  const scaled = num / chosenScale;
  const formatted = Number(scaled.toPrecision(4)).toString();
  return symbol ? `${formatted} ${chosenPrefix}${symbol}` : `${formatted}${chosenPrefix}`;
}

export function formatFieldDisplay(field, metadataFields) {
  if (!metadataFields || !field) return '';
  const raw = metadataFields[field.key];
  if (raw === null || raw === undefined || raw === '') return '';
  if (field.type === 'engineering') {
    const unitField = field.unit_field || 'unit';
    const unitVal = metadataFields[unitField] || field.unit || '';
    return formatEngineeringValue(raw, unitVal);
  }
  if (field.type === 'boolean') {
    return raw ? 'Sì' : 'No';
  }
  return String(raw);
}

export function renderLabelPreview(category, sampleMetadata = {}) {
  if (!category) return '';
  const template = (category.label_template || '').trim();
  if (!template) return category.name;

  const ctx = { ...sampleMetadata };
  for (const f of category.fields_schema || []) {
    if (f.type === 'engineering') {
      const u = ctx[f.unit_field || 'unit'] || 'ohm';
      const val = ctx[f.key] ?? 10000;
      const formatted = formatEngineeringValue(val, u);
      ctx[`${f.key}_formatted`] = formatted;
      if (f.key === 'value') ctx.value_formatted = formatted;
    } else if (!(f.key in ctx)) {
      ctx[f.key] = f.options?.[0] || f.placeholder?.replace(/^es\.\s*/i, '').split(',')[0] || f.label;
    }
  }

  const rendered = template.replace(/\{([^}]+)\}/g, (_, token) => ctx[token.trim()] ?? '');
  return rendered
    .split('|')
    .map((p) => p.replace(/\s+/g, ' ').trim())
    .filter(Boolean)
    .join(' | ');
}

export const CATEGORY_COLOR_CLASSES = {
  cyan: 'bg-cyan-100 text-cyan-700 border-cyan-200 dark:bg-cyan-950/60 dark:text-cyan-300 dark:border-cyan-800',
  purple: 'bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-950/60 dark:text-purple-300 dark:border-purple-800',
  amber: 'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800',
  emerald: 'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800',
  indigo: 'bg-indigo-100 text-indigo-700 border-indigo-200 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800',
  rose: 'bg-rose-100 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800',
  blue: 'bg-blue-100 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800',
};