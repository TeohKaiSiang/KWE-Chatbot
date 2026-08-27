<script setup>
import { authFetch } from "../api/auth.js";
import Swal from "sweetalert2";
import { onMounted, onUnmounted, reactive, ref } from "vue";

const props = defineProps({
  apiBase: { type: String, required: true },
});

const reviewItems = ref([]);
const reviewLoading = ref(false);
const selectedDocument = ref(null);
const submitting = ref(false);

const pdfUrl = ref("");
const pdfLoading = ref(false);

const approvalForm = reactive({
  shipment_id: "",
  document_type: "COMMERCIAL_INVOICE",
  source_type: "CUSTOMER",
});

const documentTypes = [
  "COMMERCIAL_INVOICE",
  "PACKING_LIST",
  "AIR_WAYBILL",
  "BILL_OF_LADING",
  "CUSTOMS_DECLARATION",
  "PERMIT",
];

const sourceTypes = [
  "CUSTOMER",
  "KWE",
  "CUSTOMS",
  "GOVERNMENT",
  "CARRIER",
];

function notifyError(title) {
  Swal.fire({
    toast: true,
    position: "top-end",
    icon: "error",
    title,
    timer: 2500,
    showConfirmButton: false,
    scrollbarPadding: false,
    heightAuto: false,
  });
}

function clearPdfUrl() {
  if (pdfUrl.value) {
    URL.revokeObjectURL(pdfUrl.value);
    pdfUrl.value = "";
  }
}

async function loadPdf(documentId) {
  clearPdfUrl();

  pdfLoading.value = true;

  try {
    const res = await authFetch(
      `${props.apiBase}/api/worker/documents/${documentId}/file`
    );

    if (!res.ok) {
      const body = await res.json().catch(() => ({}));

      throw new Error(
        body.detail || "Failed to load PDF"
      );
    }

    const blob = await res.blob();

    pdfUrl.value = URL.createObjectURL(blob);
  } catch (error) {
    notifyError(
      error.message || "Failed to load PDF"
    );
  } finally {
    pdfLoading.value = false;
  }
}

async function loadReviewQueue() {
  reviewLoading.value = true;

  try {
    const res = await authFetch(
      `${props.apiBase}/api/worker/review`
    );

    const body = await res.json();

    if (!res.ok) {
      throw new Error(
        body.detail || "Failed to load review queue"
      );
    }

    reviewItems.value = body.documents || [];
  } catch (error) {
    notifyError(
      error.message || "Failed to load review queue"
    );
  } finally {
    reviewLoading.value = false;
  }
}

async function openReview(document) {
  selectedDocument.value = document;

  approvalForm.shipment_id =
    document.shipment_id || "";

  approvalForm.document_type =
    document.document_type ||
    "COMMERCIAL_INVOICE";

  approvalForm.source_type =
    document.source_type ||
    "CUSTOMER";

  await loadPdf(document.id);
}

function closeReview() {
  if (submitting.value) return;

  clearPdfUrl();

  selectedDocument.value = null;
}

async function approveDocument() {
  if (
    !approvalForm.shipment_id ||
    !approvalForm.document_type ||
    !approvalForm.source_type
  ) {
    notifyError(
      "Complete all review fields before approving"
    );

    return;
  }

  submitting.value = true;

  try {
    const res = await authFetch(
      `${props.apiBase}/api/worker/review/${selectedDocument.value.id}/approve`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify(approvalForm),
      }
    );

    const body = await res.json();

    if (!res.ok) {
      throw new Error(
        body.detail ||
        "Failed to approve document"
      );
    }

    clearPdfUrl();

    selectedDocument.value = null;

    await loadReviewQueue();

    Swal.fire({
      icon: "success",
      title: "Document approved",
      timer: 1600,
      showConfirmButton: false,
    });
  } catch (error) {
    notifyError(
      error.message ||
      "Failed to approve document"
    );
  } finally {
    submitting.value = false;
  }
}

async function rejectDocument() {
  const result = await Swal.fire({
    title: "Reject this document?",
    input: "text",
    inputLabel: "Reason (optional)",
    inputPlaceholder:
      "Explain why this document is rejected",

    showCancelButton: true,

    confirmButtonText:
      "Reject document",

    cancelButtonText:
      "Cancel",

    reverseButtons: true,

    scrollbarPadding: false,
    heightAuto: false,
  });

  if (!result.isConfirmed) return;

  submitting.value = true;

  try {
    const res = await authFetch(
      `${props.apiBase}/api/worker/review/${selectedDocument.value.id}/reject`,
      {
        method: "POST",

        headers: {
          "Content-Type":
            "application/json",
        },

        body: JSON.stringify({
          reason:
            result.value || null,
        }),
      }
    );

    const body = await res.json();

    if (!res.ok) {
      throw new Error(
        body.detail ||
        "Failed to reject document"
      );
    }

    clearPdfUrl();

    selectedDocument.value = null;

    await loadReviewQueue();

    Swal.fire({
      icon: "success",
      title: "Document rejected",
      timer: 1600,
      showConfirmButton: false,
    });
  } catch (error) {
    notifyError(
      error.message ||
      "Failed to reject document"
    );
  } finally {
    submitting.value = false;
  }
}

onMounted(loadReviewQueue);

onUnmounted(() => {
  clearPdfUrl();
});
</script>

<template>
  <section class="workspace-page">
    <div class="workspace-card">
      <div class="workspace-heading">
        <div>
          <h2>Document Review</h2>
          <p>Open each PDF, verify its details, then approve or reject it.</p>
        </div>
        <button class="secondary-btn" type="button" @click="loadReviewQueue" :disabled="reviewLoading">Refresh</button>
      </div>
      <div v-if="reviewLoading" class="empty-state">Loading review queue...</div>
      <div v-else-if="!reviewItems.length" class="empty-state">No documents currently require review.</div>
      <div v-else class="review-list">
        <div v-for="item in reviewItems" :key="item.id" class="review-card">
          <div class="review-card-heading">
            <strong>{{ item.document_name || item.id }}</strong>
            <span class="status-pill">{{ item.status }}</span>
          </div>
          <p>{{ item.document_type || 'Unknown type' }} · {{ item.source_type || 'Unknown source' }}</p>
          <small>Reason: {{ item.review_reason || 'Manual review required' }}</small>
          <button class="primary-btn review-btn" type="button" @click="openReview(item)">Review PDF</button>
        </div>
      </div>
    </div>
  </section>

  <div v-if="selectedDocument" class="review-modal-backdrop" @click.self="closeReview">
    <section class="review-modal" role="dialog" aria-modal="true" aria-labelledby="review-modal-title">
      <div class="modal-heading">
        <div>
          <h2 id="review-modal-title">Review PDF</h2>
          <p>{{ selectedDocument.document_name }}</p>
        </div>
        <button class="close-btn" type="button" title="Close" @click="closeReview">×</button>
      </div>
      <div v-if="pdfLoading" class="pdf-loading">
        Loading PDF...
      </div>
      <iframe
        v-else-if="pdfUrl"
        class="pdf-preview"
        :src="pdfUrl"
        :title="`Preview of ${selectedDocument.document_name}`"
      ></iframe>
      <div v-else class="pdf-loading">
        Unable to load PDF.
      </div>
      <form class="approval-form" @submit.prevent="approveDocument">
        <label>Shipment ID<input v-model="approvalForm.shipment_id" placeholder="KWE-2026-001234" /></label>
        <label>Document Type<select v-model="approvalForm.document_type"><option v-for="type in documentTypes" :key="type">{{ type }}</option></select></label>
        <label>Source Type<select v-model="approvalForm.source_type"><option v-for="type in sourceTypes" :key="type">{{ type }}</option></select></label>
        <div class="modal-actions">
          <button class="danger-btn" type="button" @click="rejectDocument" :disabled="submitting">Reject</button>
          <button class="primary-btn" type="submit" :disabled="submitting">{{ submitting ? 'Saving...' : 'Approve Document' }}</button>
        </div>
      </form>
    </section>
  </div>
</template>

<style scoped>
.workspace-page { height:100%; overflow:auto; padding:32px; box-sizing:border-box; }
.workspace-card { width:100%; max-width:900px; min-width:0; box-sizing:border-box; margin:0 auto; background:#fff; border:1px solid #e5e9f0; border-radius:14px; padding:26px; box-shadow:0 4px 16px rgba(15,23,42,.04); }
.workspace-heading { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:22px; }
.workspace-heading h2 { margin:0 0 5px; font-size:20px; color:#172033; }
.workspace-heading p { margin:0; color:#64748b; font-size:13px; }
.secondary-btn,.primary-btn,.danger-btn { border:0; border-radius:8px; padding:10px 14px; font-weight:650; cursor:pointer; }
.secondary-btn { background:#edf5fc; color:#0b5cab; }
.primary-btn { background:#0b5cab; color:#fff; }
.danger-btn { background:#fff1f2; color:#be123c; }
.secondary-btn:disabled,.primary-btn:disabled,.danger-btn:disabled { opacity:.55; cursor:not-allowed; }
.empty-state { padding:34px; border:1px dashed #cbd5e1; border-radius:10px; text-align:center; color:#64748b; }
.review-list { display:flex; flex-direction:column; gap:10px; }
.review-card { min-width:0; padding:15px; border:1px solid #e5e9f0; border-radius:10px; overflow:hidden; }
.review-card-heading { display:flex; min-width:0; align-items:flex-start; justify-content:space-between; gap:12px; }
.review-card-heading strong { min-width:0; flex:1; overflow-wrap:anywhere; word-break:break-word; }
.review-card p { margin:7px 0 4px; color:#475569; font-size:13px; }
.review-card small { color:#94a3b8; }
.status-pill { flex:0 0 auto; max-width:100%; box-sizing:border-box; padding:4px 8px; border-radius:999px; background:#fff7ed; color:#c2410c; font-size:10px; font-weight:700; white-space:normal; overflow-wrap:anywhere; text-align:center; }
.review-btn { display:block; margin-top:14px; }
.review-modal-backdrop { position:fixed; inset:0; z-index:20; display:flex; align-items:center; justify-content:center; padding:24px; background:rgba(15,23,42,.58); }
.review-modal { width:min(100%,980px); max-height:calc(100vh - 48px); overflow:auto; padding:22px; border-radius:14px; background:#fff; box-shadow:0 20px 60px rgba(15,23,42,.25); box-sizing:border-box; }
.modal-heading { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:16px; }
.modal-heading h2 { margin:0 0 5px; color:#172033; font-size:20px; }
.modal-heading p { margin:0; color:#64748b; font-size:13px; }
.close-btn { width:34px; height:34px; border:0; border-radius:8px; background:#f3f6fa; color:#475569; font-size:22px; cursor:pointer; }
.pdf-loading { display: flex; align-items: center; justify-content: center; width: 100%; height: 430px; border: 1px solid #d9e0e9; border-radius: 8px; background: #f8fafc; color: #64748b; font-size: 13px;}
.pdf-preview { display:block; width:100%; height:430px; border:1px solid #d9e0e9; border-radius:8px; background:#f8fafc; }
.approval-form { display:grid; grid-template-columns:1fr 1fr 1fr; gap:14px; margin-top:18px; }
.approval-form label { display:flex; flex-direction:column; gap:7px; color:#344054; font-size:12px; font-weight:600; }
input,select { width:100%; box-sizing:border-box; border:1px solid #d9e0e9; border-radius:8px; padding:10px 11px; background:#fff; color:#172033; font:inherit; outline:none; }
input:focus,select:focus { border-color:#0b5cab; box-shadow:0 0 0 3px rgba(11,92,171,.08); }
.modal-actions { grid-column:1 / -1; display:flex; justify-content:flex-end; gap:10px; }
@media (max-width:700px) { .workspace-page { padding:18px; } .workspace-card,.review-modal { padding:18px; } .workspace-heading { flex-wrap:wrap; } .review-card-heading { flex-direction:column; gap:8px; } .status-pill { align-self:flex-start; } .approval-form { grid-template-columns:1fr; } .pdf-preview { height:360px; } .modal-actions { grid-column:auto; justify-content:stretch; } .modal-actions button { flex:1; } }
</style>
