<script setup>
import { authFetch } from "../api/auth.js";
import Swal from "sweetalert2";
import { ref } from "vue";

const props = defineProps({
  apiBase: { type: String, required: true },
});

const uploadFiles = ref([]);
const uploading = ref(false);
const fileInput = ref(null);

function handleFileChange(event) {
  uploadFiles.value = Array.from(event.target.files || []);
}

function resetUpload() {
  uploadFiles.value = [];
  if (fileInput.value) fileInput.value.value = "";
}

async function uploadSingleDocument(file) {
  const data = new FormData();
  data.append("file", file);

  const res = await authFetch(`${props.apiBase}/api/worker/documents/auto-upload`, {
    method: "POST",
    body: data,
  });

  let body = {};
  try {
    body = await res.json();
  } catch {
    // Keep a useful fallback when the backend returns a non-JSON error page.
  }

  if (!res.ok) {
    throw new Error(body.detail || `Failed to upload ${file.name}`);
  }

  return body;
}

async function uploadDocument() {
  if (!uploadFiles.value.length) {
    Swal.fire({
      toast: true,
      position: "top-end",
      icon: "error",
      title: "Please select at least one PDF file",
      timer: 2500,
      showConfirmButton: false,
      scrollbarPadding: false,
      heightAuto: false,
    });
    return;
  }

  const invalidFile = uploadFiles.value.find(
    (file) => file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")
  );
  if (invalidFile) {
    Swal.fire({
      icon: "error",
      title: "PDF files only",
      text: `${invalidFile.name} is not a PDF file.`,
      confirmButtonText: "OK",
      scrollbarPadding: false,
      heightAuto: false,
    });
    return;
  }

  uploading.value = true;

  const results = [];
  const errors = [];

  try {
    // Keep compatibility with the existing backend endpoint by uploading each
    // selected PDF through the same auto-upload API.
    for (const file of uploadFiles.value) {
      try {
        const result = await uploadSingleDocument(file);
        results.push({ file, result });
      } catch (error) {
        errors.push({ file, error });
      }
    }

    const reviewItems = results.filter(({ result }) => result.status === "NEEDS_REVIEW");
    const approvedItems = results.filter(({ result }) => result.status !== "NEEDS_REVIEW");

    resetUpload();

    if (errors.length) {
      const failedNames = errors.map(({ file }) => file.name).join(", ");
      await Swal.fire({
        icon: "error",
        title: "Some documents failed to upload",
        html: `<strong>${errors.length}</strong> file(s) failed: ${failedNames}`,
        confirmButtonText: "OK",
        scrollbarPadding: false,
        heightAuto: false,
      });
      return;
    }

    if (reviewItems.length) {
      const reviewNames = reviewItems.map(({ file }) => file.name).join("<br>");
      await Swal.fire({
        icon: "warning",
        title: "Document review required",
        html: `${reviewItems.length} document(s) need manual review.<br><br><strong>Please go to the Document Review page to review them.</strong><br><br>${reviewNames}`,
        confirmButtonText: "OK",
        allowOutsideClick: false,
        allowEscapeKey: false,
        scrollbarPadding: false,
        heightAuto: false,
      });
      return;
    }

    await Swal.fire({
      icon: "success",
      title: approvedItems.length > 1 ? "Documents uploaded successfully" : "Document uploaded successfully",
      text: approvedItems.length > 1 ? `${approvedItems.length} PDFs were processed successfully.` : undefined,
      timer: 1700,
      timerProgressBar: true,
      showConfirmButton: false,
      scrollbarPadding: false,
      heightAuto: false,
    });
  } finally {
    uploading.value = false;
  }
}
</script>

<template>
  <section class="workspace-page">
    <div class="workspace-card">
      <div class="workspace-heading">
        <div>
          <h2>Upload Document</h2>
          <p>Upload one or more PDFs for automatic classification and shipment matching.</p>
        </div>
      </div>

      <form class="workspace-form" @submit.prevent="uploadDocument">
        <label>
          PDF Files
          <input
            ref="fileInput"
            type="file"
            accept="application/pdf,.pdf"
            multiple
            @change="handleFileChange"
          />
        </label>

        <div v-if="uploadFiles.length" class="selected-files">
          <div class="selected-files-title">Selected files ({{ uploadFiles.length }})</div>
          <ul>
            <li v-for="file in uploadFiles" :key="`${file.name}-${file.size}-${file.lastModified}`">
              {{ file.name }}
            </li>
          </ul>
        </div>

        <button class="primary-btn" type="submit" :disabled="uploading">
          {{ uploading ? `Uploading ${uploadFiles.length} file(s)...` : 'Upload PDF' }}
        </button>
      </form>
    </div>
  </section>
</template>

<style scoped>
.workspace-page { height:100%; overflow:auto; padding:32px; box-sizing:border-box; }
.workspace-card { max-width:900px; margin:0 auto; background:#fff; border:1px solid #e5e9f0; border-radius:14px; padding:26px; box-shadow:0 4px 16px rgba(15,23,42,.04); }
.workspace-heading { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:22px; }
.workspace-heading h2 { margin:0 0 5px; font-size:20px; color:#172033; }
.workspace-heading p { margin:0; color:#64748b; font-size:13px; }
.workspace-form { display:flex; flex-direction:column; align-items:flex-start; gap:16px; }
.workspace-form label { display:flex; width:100%; flex-direction:column; gap:7px; color:#344054; font-size:12px; font-weight:600; }
input { width:100%; box-sizing:border-box; border:1px solid #d9e0e9; border-radius:8px; padding:11px 12px; background:#fff; color:#172033; font:inherit; outline:none; }
input:focus { border-color:#0b5cab; box-shadow:0 0 0 3px rgba(11,92,171,.08); }
.primary-btn { border:0; border-radius:8px; padding:11px 16px; background:#0b5cab; color:#fff; font-weight:650; cursor:pointer; }
.primary-btn:disabled { opacity:.55; cursor:not-allowed; }
.selected-files { width:100%; box-sizing:border-box; padding:12px 14px; border:1px solid #e2e8f0; border-radius:8px; background:#f8fafc; color:#475569; }
.selected-files-title { margin-bottom:7px; color:#344054; font-size:12px; font-weight:700; }
.selected-files ul { margin:0; padding-left:20px; }
.selected-files li { margin:4px 0; overflow-wrap:anywhere; font-size:12px; }
@media (max-width:700px) { .workspace-page { padding:18px; } .workspace-card { padding:20px; } }
</style>
