<script setup>
import { authFetch } from "../api/auth.js";
import { computed, onMounted, ref } from "vue";

const props = defineProps({ apiBase: { type: String, required: true } });

const logs = ref([]);
const loading = ref(false);
const error = ref("");
const filters = ref({ action: "", status: "", shipment_id: "" });

const actionOptions = [
  "SHIPMENT_SEARCH",
  "DOCUMENT_UPLOAD",
  "DOCUMENT_AUTO_UPLOAD",
  "DOCUMENT_COMPLETENESS_CHECK",
  "DOCUMENT_CONSISTENCY_CHECK",
  "DOCUMENT_REVIEW_APPROVE",
  "DOCUMENT_REVIEW_REJECT",
  "LOGIN",
  "LOGOUT",
];

const total = computed(() => logs.value.length);

function label(value) {
  return String(value || "").replaceAll("_", " ");
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function statusClass(status) {
  const s = String(status || "").toUpperCase();
  if (["SUCCESS", "COMPLETE", "CONSISTENT", "AUTO_APPROVED", "MANUALLY_APPROVED"].includes(s)) return "ok";
  if (["NEEDS_REVIEW", "MISSING_DOCUMENTS", "DISCREPANCY_FOUND", "INSUFFICIENT_DATA"].includes(s)) return "warn";
  if (["ERROR", "REJECTED", "NOT_FOUND"].includes(s)) return "bad";
  return "neutral";
}

function detailsText(details) {
  if (!details || !Object.keys(details).length) return "—";
  return Object.entries(details)
    .filter(([, value]) => value !== null && value !== "" && !(Array.isArray(value) && !value.length))
    .map(([key, value]) => `${label(key)}: ${Array.isArray(value) ? value.join(", ") : value}`)
    .join(" · ");
}

async function loadLogs() {
  loading.value = true;
  error.value = "";
  try {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.value.action) params.set("action", filters.value.action);
    if (filters.value.status) params.set("status", filters.value.status);
    if (filters.value.shipment_id.trim()) params.set("shipment_id", filters.value.shipment_id.trim());

    const response = await authFetch(`${props.apiBase}/api/worker/activity?${params.toString()}`);
    const body = await response.json();
    if (!response.ok || !body.success) throw new Error(body.detail || body.error || "Unable to load activity logs");
    logs.value = body.logs || [];
  } catch (e) {
    error.value = e.message;
    logs.value = [];
  } finally {
    loading.value = false;
  }
}

function clearFilters() {
  filters.value = { action: "", status: "", shipment_id: "" };
  loadLogs();
}

onMounted(loadLogs);
</script>

<template>
  <section class="activity-page">
    <div class="activity-card">
      <div class="activity-heading">
        <div>
          <h2>Activity Log</h2>
          <p>Audit trail for staff shipment, document, review and validation actions.</p>
        </div>
        <button class="refresh-btn" type="button" :disabled="loading" @click="loadLogs">{{ loading ? "Loading…" : "Refresh" }}</button>
      </div>

      <form class="filters" @submit.prevent="loadLogs">
        <label>
          Action
          <select v-model="filters.action">
            <option value="">All actions</option>
            <option v-for="action in actionOptions" :key="action" :value="action">{{ label(action) }}</option>
          </select>
        </label>
        <label>
          Status
          <select v-model="filters.status">
            <option value="">All statuses</option>
            <option value="SUCCESS">Success</option>
            <option value="AUTO_APPROVED">Auto Approved</option>
            <option value="MANUALLY_APPROVED">Manually Approved</option>
            <option value="NEEDS_REVIEW">Needs Review</option>
            <option value="COMPLETE">Complete</option>
            <option value="MISSING_DOCUMENTS">Missing Documents</option>
            <option value="CONSISTENT">Consistent</option>
            <option value="DISCREPANCY_FOUND">Discrepancy Found</option>
            <option value="REJECTED">Rejected</option>
            <option value="NOT_FOUND">Not Found</option>
          </select>
        </label>
        <label>
          Shipment ID
          <input v-model="filters.shipment_id" placeholder="KWE-2026-001234" />
        </label>
        <div class="filter-actions">
          <button class="primary" type="submit" :disabled="loading">Apply</button>
          <button class="secondary" type="button" @click="clearFilters">Clear</button>
        </div>
      </form>

      <div class="summary-row">
        <span>{{ total }} log{{ total === 1 ? "" : "s" }}</span>
        <small>Newest activity first</small>
      </div>

      <div v-if="error" class="error-box">{{ error }}</div>
      <div v-else-if="!loading && !logs.length" class="empty">No activity logs match the selected filters.</div>

      <div v-else class="log-list">
        <article v-for="log in logs" :key="log.id" class="log-row">
          <div class="log-main">
            <div class="log-topline">
              <strong>{{ label(log.action) }}</strong>
              <span class="status" :class="statusClass(log.status)">{{ label(log.status) }}</span>
            </div>
            <div class="meta">
              <span>{{ formatDate(log.created_at) }}</span>
              <span v-if="log.actor_name">User: <b>{{ log.actor_name }}</b></span>
              <span v-if="log.actor_email">Email: <b>{{ log.actor_email }}</b></span>
              <span v-if="log.shipment_id">Shipment: <b>{{ log.shipment_id }}</b></span>
              <span v-if="log.document_id">Document: <b>{{ log.document_id }}</b></span>
              <span v-if="log.latency_ms !== null && log.latency_ms !== undefined">{{ log.latency_ms }} ms</span>
            </div>
            <div class="details">{{ detailsText(log.details) }}</div>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
.activity-page{flex:1;overflow:auto;padding:32px}.activity-card{max-width:1100px;margin:0 auto;background:#fff;border:1px solid #e5e9f0;border-radius:14px;padding:26px;box-shadow:0 4px 16px rgba(15,23,42,.04)}.activity-heading{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;margin-bottom:22px}.activity-heading h2{margin:0 0 5px;font-size:20px}.activity-heading p{margin:0;color:#64748b;font-size:13px}.refresh-btn,.primary,.secondary{border:0;border-radius:8px;padding:10px 14px;font-weight:650;cursor:pointer}.refresh-btn,.secondary{background:#edf5fc;color:#0b5cab}.primary{background:#0b5cab;color:#fff}.filters{display:grid;grid-template-columns:1.15fr 1fr 1.2fr auto;gap:12px;align-items:end;padding:16px;border:1px solid #edf0f4;border-radius:10px;background:#f8fafc}.filters label{display:flex;flex-direction:column;gap:6px;color:#475569;font-size:11px;font-weight:700}.filters input,.filters select{width:100%;box-sizing:border-box;border:1px solid #d9e0e9;border-radius:8px;padding:10px;background:#fff;color:#172033}.filter-actions{display:flex;gap:8px}.summary-row{display:flex;justify-content:space-between;margin:18px 0 10px;color:#475569;font-size:12px}.summary-row small{color:#94a3b8}.log-list{display:flex;flex-direction:column;gap:9px}.log-row{border:1px solid #e7ebf0;border-radius:10px;padding:14px;min-width:0}.log-topline{display:flex;align-items:center;justify-content:space-between;gap:12px}.log-topline strong{color:#27364b;font-size:13px}.status{flex-shrink:0;border-radius:999px;padding:5px 8px;font-size:9px;font-weight:800}.status.ok{background:#ecfdf3;color:#027a48}.status.warn{background:#fff7ed;color:#c2410c}.status.bad{background:#fff1f2;color:#be123c}.status.neutral{background:#f1f5f9;color:#475569}.meta{display:flex;flex-wrap:wrap;gap:8px 14px;margin-top:7px;color:#7b8798;font-size:10px}.meta b{color:#526176}.details{margin-top:8px;color:#526176;font-size:11px;overflow-wrap:anywhere}.empty,.error-box{margin-top:18px;padding:28px;border-radius:10px;text-align:center;font-size:12px}.empty{border:1px dashed #cbd5e1;color:#64748b}.error-box{background:#fff0f0;color:#a23b3b}@media(max-width:800px){.activity-page{padding:18px}.filters{grid-template-columns:1fr}.filter-actions{justify-content:flex-start}.activity-heading{flex-direction:column}.log-topline{align-items:flex-start;flex-direction:column}.status{align-self:flex-start}}
</style>
