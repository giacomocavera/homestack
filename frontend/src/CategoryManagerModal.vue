<script setup>
import { ref, computed } from "vue";
import { api } from "./api";
import { CATEGORY_COLOR_CLASSES, renderLabelPreview } from "./engineering";
import {
  X,
  Plus,
  Trash2,
  Copy,
  Pencil,
  Layers,
  Cpu,
  Disc,
  Wrench,
  Tag,
  Zap,
  Package,
  Sparkles,
  Printer,
  ArrowUp,
  ArrowDown,
  Loader2,
} from "lucide-vue-next";

const props = defineProps({
  show: Boolean,
  categories: Array,
});

const emit = defineEmits(["close", "updated"]);

const ICONS = { Cpu, Disc, Wrench, Tag, Zap, Package, Layers };
const ICON_NAMES = ["Cpu", "Disc", "Wrench", "Tag", "Zap", "Package", "Layers"];
const COLORS = ["cyan", "purple", "amber", "emerald", "indigo", "rose", "blue"];
const FIELD_TYPES = [
  { value: "text", label: "Testo" },
  { value: "number", label: "Numero" },
  { value: "engineering", label: "Valore SI (es. 10k, 100nF)" },
  { value: "select", label: "Lista Opzioni" },
  { value: "boolean", label: "Sì / No" },
  { value: "date", label: "Data" },
];

const isEditing = ref(false);
const editingId = ref(null);
const saving = ref(false);

const form = ref(createEmptyForm());

function createEmptyForm() {
  return {
    name: "",
    icon: "Tag",
    color: "indigo",
    description: "",
    default_is_consumable: true,
    default_usage_unit: "pcs",
    track_usage: true,
    ai_instructions: "",
    label_template: "",
    fields_schema: [],
  };
}

const getIcon = (name) => ICONS[name] || Tag;

const startCreate = () => {
  editingId.value = null;
  form.value = createEmptyForm();
  isEditing.value = true;
};

const startEdit = (cat) => {
  editingId.value = cat.id;
  form.value = {
    name: cat.name,
    icon: cat.icon || "Tag",
    color: cat.color || "indigo",
    description: cat.description || "",
    default_is_consumable: cat.default_is_consumable ?? true,
    default_usage_unit: cat.default_usage_unit || "pcs",
    track_usage: cat.track_usage ?? true,
    ai_instructions: cat.ai_instructions || "",
    label_template: cat.label_template || "",
    fields_schema: (cat.fields_schema || []).map((f) => ({
      ...f,
      _optionsText: Array.isArray(f.options) ? f.options.join(", ") : "",
    })),
  };
  isEditing.value = true;
};

const addField = () => {
  form.value.fields_schema.push({
    key: "",
    label: "",
    type: "text",
    options: [],
    _optionsText: "",
    unit_field: "unit",
    placeholder: "",
    required: false,
    show_on_card: true,
    show_on_label: true,
  });
};

const autoFillKey = (field) => {
  if (!field.key && field.label) {
    field.key = field.label
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_|_$/g, "");
  }
};

const removeField = (idx) => {
  form.value.fields_schema.splice(idx, 1);
};

const moveField = (idx, dir) => {
  const target = idx + dir;
  if (target < 0 || target >= form.value.fields_schema.length) return;
  const arr = form.value.fields_schema;
  [arr[idx], arr[target]] = [arr[target], arr[idx]];
};

const insertPlaceholder = (token) => {
  const current = form.value.label_template || "";
  form.value.label_template = current ? `${current} {${token}}` : `{${token}}`;
};

const availableLabelTokens = computed(() => {
  const tokens = [];
  for (const f of form.value.fields_schema) {
    if (!f.key) continue;
    if (f.type === "engineering") {
      tokens.push(`${f.key}_formatted`);
    } else {
      tokens.push(f.key);
    }
  }
  return tokens;
});

const labelPreviewText = computed(() => renderLabelPreview(form.value));

const saveCategory = async () => {
  if (!form.value.name.trim()) {
    alert("Il nome della categoria è obbligatorio.");
    return;
  }

  const cleanedFields = form.value.fields_schema
    .filter((f) => f.label.trim() || f.key.trim())
    .map((f) => {
      const key = (f.key || f.label)
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9_]+/g, "_");
      const options =
        f.type === "select" && f._optionsText
          ? f._optionsText
              .split(",")
              .map((o) => o.trim())
              .filter(Boolean)
          : f.options || null;

      return {
        key,
        label: f.label.trim() || key,
        type: f.type || "text",
        options,
        unit: f.unit || null,
        unit_field: f.type === "engineering" ? f.unit_field || "unit" : null,
        required: !!f.required,
        placeholder: f.placeholder || null,
        show_on_card: f.show_on_card ?? true,
        show_on_label: f.show_on_label ?? true,
      };
    });

  const payload = {
    name: form.value.name.trim(),
    icon: form.value.icon,
    color: form.value.color,
    description: form.value.description || null,
    default_is_consumable: form.value.default_is_consumable,
    default_usage_unit: form.value.default_usage_unit || "pcs",
    track_usage: form.value.track_usage,
    ai_instructions: form.value.ai_instructions || null,
    label_template: form.value.label_template || null,
    fields_schema: cleanedFields,
  };

  saving.value = true;
  try {
    if (editingId.value) {
      await api.updateCategory(editingId.value, payload);
    } else {
      await api.createCategory(payload);
    }
    isEditing.value = false;
    emit("updated");
  } catch (err) {
    alert("Errore salvataggio categoria: " + (err.response?.data?.detail || err.message));
  } finally {
    saving.value = false;
  }
};

const handleDuplicate = async (catId) => {
  try {
    await api.duplicateCategory(catId);
    emit("updated");
  } catch (err) {
    alert("Errore duplicazione: " + err.message);
  }
};

const handleDelete = async (cat) => {
  if (!confirm(`Eliminare il template "${cat.name}"? Gli oggetti associati resteranno senza categoria.`)) return;
  try {
    await api.deleteCategory(cat.id);
    emit("updated");
  } catch (err) {
    alert("Errore eliminazione: " + err.message);
  }
};
</script>

<template>
  <div
    v-if="show"
    class="fixed inset-0 bg-black/60 backdrop-blur-xs flex items-center justify-center p-3 sm:p-4 z-50 overflow-y-auto"
  >
    <div class="bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-3xl w-full p-4 sm:p-6 space-y-4 my-auto max-h-[92vh] overflow-y-auto border dark:border-gray-800 transition-colors">
      <div class="flex justify-between items-center border-b border-gray-100 dark:border-gray-800 pb-3">
        <div class="flex items-center gap-2">
          <Layers class="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
          <h3 class="text-base sm:text-lg font-bold text-gray-900 dark:text-gray-100">
            {{ isEditing ? (editingId ? "Modifica Template Categoria" : "Nuovo Template Categoria") : "Template & Categorie Modulari" }}
          </h3>
        </div>
        <button @click="isEditing ? (isEditing = false) : emit('close')" class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-pointer">
          <X class="w-5 h-5" />
        </button>
      </div>

      <div v-if="!isEditing" class="space-y-3">
        <div class="flex items-center justify-between gap-2">
          <p class="text-xs text-gray-500 dark:text-gray-400">
            Definisci categorie personalizzate con attributi specifici, istruzioni AI ed etichette su misura.
          </p>
          <button
            @click="startCreate"
            class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg flex items-center gap-1.5 shrink-0 cursor-pointer transition"
          >
            <Plus class="w-3.5 h-3.5" />
            <span>Nuovo Template</span>
          </button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div
            v-for="cat in categories"
            :key="cat.id"
            class="border border-gray-200 dark:border-gray-800 rounded-xl p-3.5 bg-gray-50/50 dark:bg-gray-800/40 flex flex-col justify-between gap-3"
          >
            <div>
              <div class="flex items-start justify-between gap-2">
                <div class="flex items-center gap-2.5">
                  <div class="p-2 rounded-lg border" :class="CATEGORY_COLOR_CLASSES[cat.color] || CATEGORY_COLOR_CLASSES.indigo">
                    <component :is="getIcon(cat.icon)" class="w-4 h-4" />
                  </div>
                  <div>
                    <h4 class="text-sm font-bold text-gray-900 dark:text-gray-100">{{ cat.name }}</h4>
                    <span class="text-[10px] text-gray-400 font-mono">
                      {{ (cat.fields_schema || []).length }} attributi • unit: {{ cat.default_usage_unit }}
                    </span>
                  </div>
                </div>
                <div class="flex items-center gap-1">
                  <button @click="handleDuplicate(cat.id)" class="p-1 text-gray-400 hover:text-indigo-600 cursor-pointer" title="Clona template">
                    <Copy class="w-3.5 h-3.5" />
                  </button>
                  <button @click="startEdit(cat)" class="p-1 text-gray-400 hover:text-blue-600 cursor-pointer" title="Modifica template">
                    <Pencil class="w-3.5 h-3.5" />
                  </button>
                  <button @click="handleDelete(cat)" class="p-1 text-gray-400 hover:text-red-600 cursor-pointer" title="Elimina template">
                    <Trash2 class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <p v-if="cat.description" class="text-xs text-gray-500 dark:text-gray-400 mt-2 line-clamp-2">
                {{ cat.description }}
              </p>

              <div class="flex flex-wrap gap-1 mt-2.5">
                <span
                  v-for="field in (cat.fields_schema || [])"
                  :key="field.key"
                  class="text-[10px] bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 text-gray-600 dark:text-gray-300 px-1.5 py-0.5 rounded"
                >
                  {{ field.label }}
                </span>
              </div>
            </div>

            <div v-if="cat.label_template" class="text-[10px] font-mono bg-white dark:bg-gray-900 border border-gray-100 dark:border-gray-800 px-2 py-1 rounded text-gray-500 truncate">
              Etichetta: {{ cat.label_template }}
            </div>
          </div>
        </div>
      </div>

      <div v-else class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold text-gray-600 dark:text-gray-400 mb-1">Nome Categoria *</label>
            <input
              v-model="form.name"
              placeholder="es. Elettronica, Vernici, Batterie..."
              class="w-full text-xs sm:text-sm border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 rounded-lg p-2 outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label class="block text-xs font-semibold text-gray-600 dark:text-gray-400 mb-1">Unità Predefinita</label>
            <input
              v-model="form.default_usage_unit"
              placeholder="pcs, g, ml, m..."
              class="w-full text-xs sm:text-sm border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 rounded-lg p-2 outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-gray-600 dark:text-gray-400 mb-1">Icona</label>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="iconName in ICON_NAMES"
                :key="iconName"
                type="button"
                @click="form.icon = iconName"
                class="p-2 rounded-lg border cursor-pointer transition"
                :class="form.icon === iconName ? 'border-indigo-600 bg-indigo-50 dark:bg-indigo-950 text-indigo-600' : 'border-gray-200 dark:border-gray-700 text-gray-500'"
              >
                <component :is="getIcon(iconName)" class="w-4 h-4" />
              </button>
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-gray-600 dark:text-gray-400 mb-1">Colore Badge</label>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="color in COLORS"
                :key="color"
                type="button"
                @click="form.color = color"
                class="px-2.5 py-1.5 rounded-lg border text-[11px] font-semibold capitalize cursor-pointer transition"
                :class="[CATEGORY_COLOR_CLASSES[color], form.color === color ? 'ring-2 ring-indigo-500' : 'opacity-70']"
              >
                {{ color }}
              </button>
            </div>
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-gray-600 dark:text-gray-400 mb-1">Descrizione</label>
          <input
            v-model="form.description"
            placeholder="Breve descrizione di cosa contiene questa categoria"
            class="w-full text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 rounded-lg p-2 outline-none"
          />
        </div>

        <div class="flex flex-wrap gap-4">
          <label class="flex items-center gap-2 text-xs text-gray-700 dark:text-gray-300 cursor-pointer">
            <input type="checkbox" v-model="form.default_is_consumable" class="rounded text-indigo-600" />
            <span>Consumabile di default</span>
          </label>
          <label class="flex items-center gap-2 text-xs text-gray-700 dark:text-gray-300 cursor-pointer">
            <input type="checkbox" v-model="form.track_usage" class="rounded text-indigo-600" />
            <span>Abilita Uso / Scalatura e storico</span>
          </label>
        </div>

        <div class="border border-gray-200 dark:border-gray-800 rounded-xl p-3 bg-gray-50/60 dark:bg-gray-800/30 space-y-2.5">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-gray-800 dark:text-gray-200">Attributi Specifici della Categoria</span>
            <button
              type="button"
              @click="addField"
              class="px-2.5 py-1 bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-100 rounded-lg text-xs font-semibold flex items-center gap-1 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" /> Aggiungi Attributo
            </button>
          </div>

          <div v-if="form.fields_schema.length === 0" class="text-xs text-gray-400 text-center py-3">
            Nessun attributo definito. Clicca "Aggiungi Attributo" per personalizzare il form.
          </div>

          <div
            v-for="(field, idx) in form.fields_schema"
            :key="idx"
            class="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-lg p-2.5 space-y-2"
          >
            <div class="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
              <input
                v-model="field.label"
                @blur="autoFillKey(field)"
                placeholder="Etichetta (es. Valore)"
                class="sm:col-span-4 text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              />
              <input
                v-model="field.key"
                placeholder="chiave_db (es. value)"
                class="sm:col-span-3 text-xs font-mono border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              />
              <select
                v-model="field.type"
                class="sm:col-span-4 text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              >
                <option v-for="ft in FIELD_TYPES" :key="ft.value" :value="ft.value">{{ ft.label }}</option>
              </select>
              <div class="sm:col-span-1 flex items-center justify-end gap-0.5">
                <button type="button" @click="moveField(idx, -1)" class="p-1 text-gray-400 hover:text-gray-700 cursor-pointer"><ArrowUp class="w-3 h-3" /></button>
                <button type="button" @click="moveField(idx, 1)" class="p-1 text-gray-400 hover:text-gray-700 cursor-pointer"><ArrowDown class="w-3 h-3" /></button>
                <button type="button" @click="removeField(idx)" class="p-1 text-gray-400 hover:text-red-600 cursor-pointer"><Trash2 class="w-3 h-3" /></button>
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input
                v-if="field.type === 'select'"
                v-model="field._optionsText"
                placeholder="Opzioni separate da virgola (es. Resistor, Capacitor, IC)"
                class="text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              />
              <input
                v-else-if="field.type === 'engineering'"
                v-model="field.unit_field"
                placeholder="Campo unità collegato (default: unit)"
                class="text-xs font-mono border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              />
              <input
                v-model="field.placeholder"
                placeholder="Placeholder (es. 10k, 100nF)"
                class="text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded p-1.5 outline-none"
              />
            </div>

            <div class="flex gap-4 text-[11px] text-gray-600 dark:text-gray-400">
              <label class="flex items-center gap-1 cursor-pointer">
                <input type="checkbox" v-model="field.show_on_card" /> Mostra su Card
              </label>
              <label class="flex items-center gap-1 cursor-pointer">
                <input type="checkbox" v-model="field.show_on_label" /> Mostra su Etichetta
              </label>
            </div>
          </div>
        </div>

        <div class="border border-gray-200 dark:border-gray-800 rounded-xl p-3 space-y-2">
          <label class="flex items-center gap-1.5 text-xs font-bold text-gray-800 dark:text-gray-200">
            <Printer class="w-3.5 h-3.5 text-indigo-600" />
            <span>Template Sottotitolo Etichetta Personalizzata</span>
          </label>
          <input
            v-model="form.label_template"
            placeholder="es. {component_type} {value_formatted} | {package}"
            class="w-full text-xs font-mono border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded-lg p-2 outline-none"
          />
          <div class="flex flex-wrap items-center gap-1">
            <span class="text-[10px] text-gray-400">Variabili:</span>
            <button
              v-for="tok in availableLabelTokens"
              :key="tok"
              type="button"
              @click="insertPlaceholder(tok)"
              class="text-[10px] font-mono bg-gray-100 dark:bg-gray-800 hover:bg-indigo-100 dark:hover:bg-indigo-900 px-1.5 py-0.5 rounded cursor-pointer"
            >
              &#123;{{ tok }}&#125;
            </button>
          </div>
          <div v-if="labelPreviewText" class="text-[11px] bg-gray-50 dark:bg-gray-800/60 px-2.5 py-1.5 rounded border border-gray-100 dark:border-gray-800">
            <span class="text-gray-400">Anteprima etichetta: </span>
            <strong class="text-gray-800 dark:text-gray-200">{{ labelPreviewText }}</strong>
          </div>
        </div>

        <div>
          <label class="flex items-center gap-1.5 text-xs font-bold text-gray-800 dark:text-gray-200 mb-1">
            <Sparkles class="w-3.5 h-3.5 text-indigo-600" />
            <span>Istruzioni AI (Gemini)</span>
          </label>
          <textarea
            v-model="form.ai_instructions"
            rows="2"
            placeholder="Spiega all'AI come estrarre e formattare gli attributi di questa categoria dalle foto..."
            class="w-full text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 rounded-lg p-2 outline-none"
          ></textarea>
        </div>

        <div class="flex justify-end gap-2 pt-2 border-t border-gray-100 dark:border-gray-800">
          <button @click="isEditing = false" class="px-3 py-2 text-xs text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg cursor-pointer">
            Indietro
          </button>
          <button
            @click="saveCategory"
            :disabled="saving"
            class="px-4 py-2 text-xs bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-lg flex items-center gap-1.5 cursor-pointer"
          >
            <Loader2 v-if="saving" class="w-3.5 h-3.5 animate-spin" />
            <span>{{ editingId ? "Aggiorna Template" : "Crea Template" }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>