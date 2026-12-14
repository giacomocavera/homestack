<script setup>
import { ref, watch } from "vue";
import { api } from "./api";
import { X, Minus, Plus, History, Loader2, ArrowDown, ArrowUp, Clock } from "lucide-vue-next";

const props = defineProps({
  show: Boolean,
  item: Object,
});

const emit = defineEmits(["close", "updated"]);

const action = ref("use");
const amount = ref(1);
const note = ref("");
const logs = ref([]);
const loadingLogs = ref(false);
const submitting = ref(false);

const loadLogs = async () => {
  if (!props.item?.id) return;
  loadingLogs.value = true;
  try {
    const res = await api.getItemUsageLogs(props.item.id);
    logs.value = res.data;
  } catch (err) {
    console.error("Failed to load usage logs:", err);
  } finally {
    loadingLogs.value = false;
  }
};

watch(
  () => [props.show, props.item?.id],
  ([visible]) => {
    if (visible && props.item) {
      action.value = "use";
      amount.value = props.item.usage_unit === "g" ? 50 : 1;
      note.value = "";
      loadLogs();
    }
  }
);

const presets = () => {
  if (props.item?.usage_unit === "g" || props.item?.usage_unit === "ml") {
    return [10, 25, 50, 100, 250];
  }
  return [1, 2, 5, 10, 20];
};

const submitUsage = async () => {
  if (!props.item) return;
  submitting.value = true;
  try {
    const res = await api.recordItemUsage(props.item.id, {
      action: action.value,
      amount: Number(amount.value),
      note: note.value.trim() || null,
    });
    note.value = "";
    await loadLogs();
    emit("updated", res.data.item);
  } catch (err) {
    alert(err.response?.data?.detail || err.message);
  } finally {
    submitting.value = false;
  }
};

const formatDate = (iso) => {
  if (!iso) return "";
  return new Date(iso).toLocaleString("it-IT", {
    day: "2-digit",
    month: "2-digit",
    year: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};
</script>

<template>
  <div
    v-if="show && item"
    class="fixed inset-0 bg-black/60 backdrop-blur-xs flex items-center justify-center p-3 sm:p-4 z-50 overflow-y-auto"
  >
    <div class="bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-md w-full p-4 sm:p-6 space-y-4 my-auto max-h-[92vh] overflow-y-auto border dark:border-gray-800 transition-colors">
      <div class="flex justify-between items-start">
        <div>
          <span class="text-[11px] font-mono text-indigo-600 dark:text-indigo-400 font-semibold">
            {{ item.qr_code }}
          </span>
          <h3 class="text-base sm:text-lg font-bold text-gray-900 dark:text-gray-100">
            Uso & Ciclo di Vita: {{ item.name }}
          </h3>
          <p class="text-xs text-gray-500 dark:text-gray-400">
            Disponibilità attuale:
            <strong class="text-gray-900 dark:text-gray-100">{{ item.quantity }} {{ item.usage_unit || "pcs" }}</strong>
          </p>
        </div>
        <button @click="emit('close')" class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-pointer">
          <X class="w-5 h-5" />
        </button>
      </div>

      <div class="grid grid-cols-3 gap-1.5 bg-gray-100 dark:bg-gray-800 p-1 rounded-xl">
        <button
          @click="action = 'use'"
          class="py-1.5 text-xs font-semibold rounded-lg flex items-center justify-center gap-1 cursor-pointer transition"
          :class="action === 'use' ? 'bg-white dark:bg-gray-900 text-rose-600 shadow-xs' : 'text-gray-500'"
        >
          <Minus class="w-3.5 h-3.5" /> Usa / Scala
        </button>
        <button
          @click="action = 'restock'"
          class="py-1.5 text-xs font-semibold rounded-lg flex items-center justify-center gap-1 cursor-pointer transition"
          :class="action === 'restock' ? 'bg-white dark:bg-gray-900 text-emerald-600 shadow-xs' : 'text-gray-500'"
        >
          <Plus class="w-3.5 h-3.5" /> Rifornisci
        </button>
        <button
          @click="action = 'adjust'"
          class="py-1.5 text-xs font-semibold rounded-lg flex items-center justify-center gap-1 cursor-pointer transition"
          :class="action === 'adjust' ? 'bg-white dark:bg-gray-900 text-indigo-600 shadow-xs' : 'text-gray-500'"
        >
          Imposta
        </button>
      </div>

      <div class="space-y-2.5 bg-gray-50 dark:bg-gray-800/40 p-3 rounded-xl border border-gray-100 dark:border-gray-800">
        <div class="flex items-center gap-2">
          <div class="flex-1">
            <label class="block text-[11px] font-semibold text-gray-500 mb-1">
              {{ action === 'use' ? 'Quantità usata' : action === 'restock' ? 'Quantità aggiunta' : 'Nuova quantità totale' }} ({{ item.usage_unit || 'pcs' }})
            </label>
            <input
              v-model.number="amount"
              type="number"
              min="0"
              class="w-full text-sm font-bold border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 rounded-lg p-2 outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="p in presets()"
            :key="p"
            type="button"
            @click="amount = p"
            class="px-2.5 py-1 text-[11px] font-semibold rounded-md border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 hover:border-indigo-500 cursor-pointer"
          >
            {{ p }} {{ item.usage_unit || 'pcs' }}
          </button>
        </div>

        <div>
          <label class="block text-[11px] font-semibold text-gray-500 mb-1">Nota / Progetto (opzionale)</label>
          <input
            v-model="note"
            placeholder="es. Usato per scheda sensori v2 / Acquisto Mouser"
            class="w-full text-xs border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 rounded-lg p-2 outline-none"
          />
        </div>

        <button
          @click="submitUsage"
          :disabled="submitting"
          class="w-full py-2 text-xs font-bold text-white rounded-lg flex items-center justify-center gap-1.5 cursor-pointer transition"
          :class="action === 'use' ? 'bg-rose-600 hover:bg-rose-700' : action === 'restock' ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-indigo-600 hover:bg-indigo-700'"
        >
          <Loader2 v-if="submitting" class="w-3.5 h-3.5 animate-spin" />
          <span>
            {{ action === 'use' ? `Scala ${amount} ${item.usage_unit || 'pcs'}` : action === 'restock' ? `Aggiungi ${amount} ${item.usage_unit || 'pcs'}` : `Imposta a ${amount} ${item.usage_unit || 'pcs'}` }}
          </span>
        </button>
      </div>

      <div class="border-t border-gray-100 dark:border-gray-800 pt-3">
        <h4 class="text-xs font-bold text-gray-700 dark:text-gray-300 flex items-center gap-1.5 mb-2">
          <History class="w-3.5 h-3.5 text-indigo-600" />
          <span>Storico Utilizzi & Movimenti</span>
        </h4>

        <div v-if="loadingLogs" class="text-xs text-gray-400 text-center py-4">Caricamento storico...</div>
        <div v-else-if="logs.length === 0" class="text-xs text-gray-400 text-center py-4">
          Nessun movimento registrato finora.
        </div>
        <div v-else class="space-y-1.5 max-h-48 overflow-y-auto pr-1">
          <div
            v-for="log in logs"
            :key="log.id"
            class="flex items-center justify-between text-xs p-2 rounded-lg bg-gray-50 dark:bg-gray-800/50 border border-gray-100 dark:border-gray-800"
          >
            <div class="flex items-start gap-2 min-w-0">
              <span
                class="p-1 rounded-md shrink-0 mt-0.5"
                :class="log.quantity_delta < 0 ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300' : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'"
              >
                <ArrowDown v-if="log.quantity_delta < 0" class="w-3 h-3" />
                <ArrowUp v-else class="w-3 h-3" />
              </span>
              <div class="min-w-0">
                <p class="font-semibold text-gray-800 dark:text-gray-200 truncate">
                  {{ log.quantity_delta > 0 ? `+${log.quantity_delta}` : log.quantity_delta }} {{ item.usage_unit || 'pcs' }}
                  <span class="text-gray-400 font-normal">→ {{ log.quantity_after }}</span>
                </p>
                <p v-if="log.note" class="text-[11px] text-gray-500 dark:text-gray-400 truncate">{{ log.note }}</p>
              </div>
            </div>
            <span class="text-[10px] text-gray-400 shrink-0 flex items-center gap-0.5">
              <Clock class="w-2.5 h-2.5" /> {{ formatDate(log.created_at) }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>