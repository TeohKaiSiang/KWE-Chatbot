<script setup>
import { computed, ref } from "vue";
import Swal from "sweetalert2";
import { authFetch } from "../api/auth.js";

const props = defineProps({ apiBase: { type: String, required: true } });

const query = ref("");
const loading = ref(false);
const error = ref("");
const searchResult = ref(null);
const activeTab = ref("overview");

const completeness = ref(null);
const consistency = ref(null);
const completenessLoading = ref(false);
const consistencyLoading = ref(false);
const checkError = ref("");

const shipment = computed(() => searchResult.value?.data?.shipment || null);
const references = computed(() => searchResult.value?.data?.references || []);
const documents = computed(() => searchResult.value?.data?.documents || []);
const shipmentId = computed(() => shipment.value?.id || "");

function pretty(value) {
  return String(value || "").replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
}
function displayValue(item) {
  if (!item) return "—";
  if (item.currency) return `${item.currency} ${item.value}`;
  if (item.unit) return `${item.value} ${item.unit}`;
  return item.value ?? "—";
}

async function searchShipment() {
  const raw = query.value.trim();
  if (!raw) return;
  loading.value = true;
  error.value = "";
  searchResult.value = null;
  completeness.value = null;
  consistency.value = null;
  activeTab.value = "overview";
  try {
    const res = await authFetch(`${props.apiBase}/api/worker/shipments/search/${encodeURIComponent(raw)}`);
    const body = await res.json();
    if (!res.ok || body.success === false) throw new Error(body.detail || body.error || "Shipment not found");
    searchResult.value = body;
  } catch (e) {
    error.value = e.message || "Shipment search failed";
  } finally {
    loading.value = false;
  }
}

async function loadCompleteness(showAlert = false) {
  if (!shipmentId.value) return;
  completenessLoading.value = true;
  checkError.value = "";
  try {
    const res = await authFetch(`${props.apiBase}/api/worker/shipments/${encodeURIComponent(shipmentId.value)}/document-check`);
    const body = await res.json();
    if (!res.ok || body.success === false) throw new Error(body.detail || body.error || "Document check failed");
    completeness.value = body.data;
    if (showAlert) {
      if (body.data.complete) {
        await Swal.fire({ icon:"success", title:"Documents complete", text:"All required documents are available.", timer:1700, showConfirmButton:false, heightAuto:false, scrollbarPadding:false });
      } else {
        await Swal.fire({ icon:"warning", title:"Missing documents", text:`${body.data.missing_documents?.length || 0} required document(s) are missing.`, confirmButtonText:"OK", heightAuto:false, scrollbarPadding:false });
      }
    }
  } catch (e) { checkError.value = e.message || "Document check failed"; }
  finally { completenessLoading.value = false; }
}

async function loadConsistency(refresh = false, showAlert = false) {
  if (!shipmentId.value) return;
  consistencyLoading.value = true;
  checkError.value = "";
  try {
    const res = await authFetch(`${props.apiBase}/api/worker/shipments/${encodeURIComponent(shipmentId.value)}/consistency-check?refresh=${refresh}`);
    const body = await res.json();
    if (!res.ok || body.success === false) throw new Error(body.detail || body.error || "Consistency check failed");
    consistency.value = body.data;
    if (showAlert && body.data.status === "DISCREPANCY_FOUND") {
      await Swal.fire({ icon:"warning", title:"Document discrepancy found", text:`${body.data.discrepancy_count} conflicting field(s) need staff review.`, confirmButtonText:"OK", heightAuto:false, scrollbarPadding:false });
    }
  } catch (e) { checkError.value = e.message || "Consistency check failed"; }
  finally { consistencyLoading.value = false; }
}

async function selectTab(tab) {
  activeTab.value = tab;
  if (tab === "checks") {
    if (!completeness.value) await loadCompleteness(false);
    if (!consistency.value) await loadConsistency(false, false);
  }
}
</script>

<template>
  <section class="workspace-page">
    <div class="workspace-card">
      <div class="heading">
        <div>
          <h2>Shipments</h2>
          <p>Search once, then review shipment details, documents and validation checks.</p>
        </div>
      </div>

      <form class="search-row" @submit.prevent="searchShipment">
        <input v-model="query" placeholder="Shipment ID, AWB, B/L, PO or invoice reference" :disabled="loading" />
        <button class="primary" type="submit" :disabled="loading || !query.trim()">{{ loading ? "Searching…" : "Search" }}</button>
      </form>
      <div v-if="error" class="error-box">{{ error }}</div>

      <template v-if="shipment">
        <div class="shipment-hero">
          <div>
            <div class="eyebrow">Shipment</div>
            <h3>{{ shipment.id }}</h3>
            <p>{{ shipment.customer_name }}</p>
          </div>
          <span class="status-pill">{{ shipment.status }}</span>
        </div>

        <nav class="tabs" aria-label="Shipment details">
          <button :class="{active:activeTab==='overview'}" @click="selectTab('overview')">Overview</button>
          <button :class="{active:activeTab==='documents'}" @click="selectTab('documents')">Documents <span>{{ documents.length }}</span></button>
          <button :class="{active:activeTab==='checks'}" @click="selectTab('checks')">Checks</button>
        </nav>

        <div v-if="activeTab === 'overview'" class="tab-panel">
          <div class="stats">
            <div><span>Transport</span><strong>{{ shipment.transport_mode || "—" }}</strong></div>
            <div><span>Direction</span><strong>{{ shipment.shipment_direction || "—" }}</strong></div>
            <div><span>Origin</span><strong>{{ shipment.origin || "—" }}</strong></div>
            <div><span>Destination</span><strong>{{ shipment.destination || "—" }}</strong></div>
          </div>
          <div class="section">
            <h4>Related References</h4>
            <div v-if="references.length" class="chips">
              <span v-for="r in references" :key="`${r.type}-${r.value}`" class="chip"><b>{{ r.type }}</b>{{ r.value }}</span>
            </div>
            <p v-else class="empty">No related references found.</p>
          </div>
        </div>

        <div v-else-if="activeTab === 'documents'" class="tab-panel">
          <div class="section-title"><div><h4>Shipment Documents</h4><p>Documents currently linked to this shipment.</p></div></div>
          <div v-if="documents.length" class="doc-list">
            <div v-for="doc in documents" :key="doc.id" class="doc-row">
              <div class="doc-main"><strong>{{ pretty(doc.type) }}</strong><span>{{ doc.name || doc.filename || doc.id }}</span></div>
              <span class="doc-status">{{ pretty(doc.status) }}</span>
            </div>
          </div>
          <div v-else class="empty-card">No documents are linked to this shipment yet.</div>
        </div>

        <div v-else class="tab-panel">
          <div v-if="checkError" class="error-box">{{ checkError }}</div>

          <article class="check-card">
            <div class="check-head">
              <div><h4>Document Completeness</h4><p>Required documents compared with available documents.</p></div>
              <span v-if="completeness" class="check-pill" :class="completeness.complete ? 'ok' : 'warn'">{{ completeness.complete ? "Complete" : "Missing Documents" }}</span>
            </div>
            <div v-if="completenessLoading" class="loading">Checking documents…</div>
            <template v-else-if="completeness">
              <div class="mini-stats">
                <div><span>Required</span><strong>{{ completeness.required_documents?.length || 0 }}</strong></div>
                <div><span>Available</span><strong>{{ completeness.available_documents?.length || 0 }}</strong></div>
                <div><span>Missing</span><strong>{{ completeness.missing_documents?.length || 0 }}</strong></div>
              </div>
              <div class="check-columns">
                <div><h5>Available</h5><span v-for="d in completeness.available_documents" :key="d" class="line ok-text">✓ {{ pretty(d) }}</span></div>
                <div><h5>Missing</h5><span v-for="d in completeness.missing_documents" :key="d" class="line warn-text">! {{ pretty(d) }}</span><span v-if="!completeness.missing_documents?.length" class="line muted">None</span></div>
              </div>
              <button class="secondary" @click="loadCompleteness(true)">Run Again</button>
            </template>
          </article>

          <article class="check-card">
            <div class="check-head">
              <div><h4>Document Consistency</h4><p>Compare approved PDFs for conflicting logistics fields.</p></div>
              <span v-if="consistency" class="check-pill" :class="consistency.status === 'CONSISTENT' ? 'ok' : consistency.status === 'DISCREPANCY_FOUND' ? 'warn' : 'muted'">{{ pretty(consistency.status) }}</span>
            </div>
            <div v-if="consistencyLoading" class="loading">Comparing documents…</div>
            <template v-else-if="consistency">
              <div class="mini-stats">
                <div><span>Documents checked</span><strong>{{ consistency.documents_checked }}</strong></div>
                <div><span>Comparable fields</span><strong>{{ consistency.comparable_fields }}</strong></div>
                <div><span>Discrepancies</span><strong>{{ consistency.discrepancy_count }}</strong></div>
              </div>
              <p v-if="consistency.message" class="info">{{ consistency.message }}</p>
              <div v-if="consistency.discrepancies?.length" class="differences">
                <div v-for="item in consistency.discrepancies" :key="item.field" class="difference">
                  <h5>{{ pretty(item.field) }}</h5>
                  <div v-for="v in item.values" :key="`${item.field}-${v.document_id}`" class="difference-row">
                    <div><strong>{{ pretty(v.document_type) }}</strong><span>{{ v.document_name }}</span></div>
                    <b>{{ displayValue(v) }}</b>
                  </div>
                </div>
              </div>
              <div v-if="consistency.consistent_fields?.length" class="section">
                <h5>Consistent fields</h5>
                <div class="consistent-grid">
                  <div v-for="item in consistency.consistent_fields" :key="item.field"><span>{{ pretty(item.field) }}</span><strong>{{ displayValue(item.values?.[0]) }}</strong></div>
                </div>
              </div>
              <button class="secondary" @click="loadConsistency(true, true)">Re-extract &amp; Check Again</button>
            </template>
          </article>
        </div>
      </template>

      <div v-else-if="!loading && !error" class="start-state">
        <div class="start-icon">⌕</div>
        <h3>Search for a shipment</h3>
        <p>Use a KWE shipment ID or any linked reference to open the complete shipment workspace.</p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.workspace-page{flex:1;overflow:auto;padding:28px}.workspace-card{max-width:1040px;margin:0 auto;background:#fff;border:1px solid #e4e9f0;border-radius:14px;padding:24px;box-shadow:0 6px 24px rgba(30,55,90,.06)}.heading h2{margin:0 0 5px;font-size:22px}.heading p,.shipment-hero p,.section-title p,.check-head p,.start-state p{margin:0;color:#6b778c;font-size:13px}.search-row{display:flex;gap:10px;margin-top:20px}.search-row input{flex:1;min-width:0;border:1px solid #d9e0e9;border-radius:8px;padding:11px 12px;font:inherit;outline:none}.search-row input:focus{border-color:#0b5cab;box-shadow:0 0 0 3px rgba(11,92,171,.08)}.primary,.secondary{border:0;border-radius:8px;padding:11px 16px;font-weight:650;cursor:pointer}.primary{background:#0b5cab;color:#fff}.secondary{margin-top:16px;background:#eef4fa;color:#0b5cab}.primary:disabled,.secondary:disabled{opacity:.55;cursor:not-allowed}.error-box{margin-top:14px;padding:11px 12px;border-radius:9px;background:#fff0f0;color:#a23b3b;font-size:12px}.shipment-hero{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;margin-top:22px;padding:18px;background:#f8fafc;border:1px solid #edf0f4;border-radius:12px}.shipment-hero h3{margin:3px 0;font-size:18px}.eyebrow{font-size:10px;font-weight:800;letter-spacing:.08em;color:#8994a5;text-transform:uppercase}.status-pill,.check-pill{flex-shrink:0;border-radius:999px;padding:6px 10px;background:#edf5fc;color:#0b5cab;font-size:11px;font-weight:800}.tabs{display:flex;gap:4px;margin-top:20px;border-bottom:1px solid #e6ebf1}.tabs button{border:0;background:transparent;padding:11px 14px;color:#6b778c;font-weight:650;cursor:pointer;border-bottom:2px solid transparent}.tabs button.active{color:#0b5cab;border-bottom-color:#0b5cab}.tabs span{margin-left:4px;padding:2px 6px;border-radius:999px;background:#eef2f7;font-size:10px}.tab-panel{padding-top:20px}.stats,.mini-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.stats>div,.mini-stats>div{display:flex;flex-direction:column;gap:5px;padding:13px;background:#f7f9fc;border:1px solid #edf0f4;border-radius:10px}.stats span,.mini-stats span{font-size:11px;color:#788497}.stats strong,.mini-stats strong{font-size:13px;color:#27364b;overflow-wrap:anywhere}.section{margin-top:22px}.section h4,.section h5,.section-title h4,.check-head h4{margin:0 0 6px;color:#27364b}.chips{display:flex;flex-wrap:wrap;gap:8px}.chip{display:flex;gap:5px;max-width:100%;padding:6px 9px;border:1px solid #dce6f0;background:#f5f9fc;border-radius:999px;font-size:11px;color:#49627a;overflow-wrap:anywhere}.doc-list{display:flex;flex-direction:column;gap:8px;margin-top:14px}.doc-row{display:flex;justify-content:space-between;gap:14px;align-items:flex-start;padding:12px;border:1px solid #e7ebf0;border-radius:9px}.doc-main{display:flex;flex-direction:column;gap:3px;min-width:0}.doc-main strong{font-size:12px;color:#34445a}.doc-main span{font-size:11px;color:#7b8798;overflow-wrap:anywhere}.doc-status{flex-shrink:0;padding:5px 8px;border-radius:999px;background:#eef3f8;color:#4b6075;font-size:10px;font-weight:800}.check-card{padding:18px;border:1px solid #e4e9f0;border-radius:12px;margin-bottom:16px}.check-head{display:flex;justify-content:space-between;gap:16px;align-items:flex-start}.check-pill.ok{background:#eaf8ef;color:#277448}.check-pill.warn{background:#fff4df;color:#9a6515}.check-pill.muted{background:#eef2f6;color:#64748b}.mini-stats{grid-template-columns:repeat(3,minmax(0,1fr));margin-top:16px}.check-columns{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px}.check-columns>div{padding:12px;background:#fafbfc;border:1px solid #edf0f4;border-radius:9px}.check-columns h5,.difference h5{margin:0 0 8px}.line{display:block;font-size:12px;margin:5px 0}.ok-text{color:#277448}.warn-text{color:#a36516}.muted,.empty{color:#8490a2}.info{margin:14px 0 0;padding:10px 12px;border-radius:8px;background:#f5f8fb;color:#53657a;font-size:12px}.differences{margin-top:16px}.difference{padding:13px;border:1px solid #f0d9b0;background:#fffaf1;border-radius:9px;margin-bottom:9px}.difference-row{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-top:1px solid #f3e7d2}.difference-row>div{display:flex;flex-direction:column;min-width:0}.difference-row span{font-size:11px;color:#7d8795;overflow-wrap:anywhere}.difference-row b{font-size:12px;flex-shrink:0}.consistent-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.consistent-grid>div{display:flex;justify-content:space-between;gap:10px;padding:9px 10px;background:#f5faf7;border-radius:8px;font-size:11px}.loading,.empty-card{margin-top:14px;padding:14px;border-radius:9px;background:#f7f9fc;color:#6b778c;font-size:12px}.start-state{text-align:center;padding:70px 20px;color:#65748a}.start-state h3{margin:10px 0 6px;color:#34445a}.start-icon{font-size:30px;color:#0b5cab}@media(max-width:700px){.workspace-page{padding:16px}.search-row{flex-direction:column}.shipment-hero,.check-head,.doc-row,.difference-row{flex-direction:column}.stats,.mini-stats,.check-columns,.consistent-grid{grid-template-columns:1fr}.status-pill,.check-pill,.doc-status{align-self:flex-start}.tabs{overflow-x:auto}.tabs button{white-space:nowrap}}
</style>
