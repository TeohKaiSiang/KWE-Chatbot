<script setup>
import Swal from "sweetalert2";
import { computed, onMounted, reactive, ref } from "vue";

import AppHeader from "./components/layout/AppHeader.vue";
import AppSidebar from "./components/layout/AppSidebar.vue";
import ChatWindow from "./components/ChatWindow.vue";
import ChatInput from "./components/ChatInput.vue";
import Upload from "./components/Upload.vue";
import ActivityLog from "./components/ActivityLog.vue";

import AuthPage from "./pages/AuthPage.vue";
import ShipmentWorkspacePage from "./pages/ShipmentWorkspacePage.vue";
import DocumentReviewPage from "./pages/DocumentReviewPage.vue";

import {
  createSession,
  deleteSession,
  fetchDefaultSession,
  fetchHistory,
  fetchSessions,
  streamCustomerChat,
  streamWorkerChat,
} from "./api/chat.js";
import { clearAuthSession, getMe, logout } from "./api/auth.js";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
const path = window.location.pathname.toLowerCase().replace(/\/$/, "") || "/customer";
const page = ref(["/customer", "/staff", "/login", "/register"].includes(path) ? path : "/customer");

const isStaff = computed(() => page.value === "/staff");
const isAuthPage = computed(() => page.value === "/login" || page.value === "/register");
const interfaceMode = computed(() => (isStaff.value ? "worker" : "customer"));
const interfaceTitle = computed(() => (isStaff.value ? "KWE Staff Assistant" : "KWE Customer Assistant"));
const interfaceDescription = computed(() =>
  isStaff.value
    ? "Internal shipment operations, documents and compliance"
    : "Shipment status and customer document support"
);

const messages = ref([]);
const sessions = ref([]);
const sessionId = ref(null);
const sending = ref(false);
const isConnected = ref(false);
const connectionError = ref(false);
const isSidebarOpen = ref(true);
const staffView = ref("chat");
const authUser = ref(null);

const statusText = computed(() => {
  if (connectionError.value) return "Fail to connect";
  return isConnected.value ? "Connected" : "Connecting...";
});

function navigate(pathname) { window.location.href = pathname; }
function markConnected() { isConnected.value = true; connectionError.value = false; }
function markConnectionError() { connectionError.value = true; }
function notifyError(title) {
  Swal.fire({ toast:true, position:"top-end", icon:"error", title, timer:2500, showConfirmButton:false, scrollbarPadding:false, heightAuto:false });
}

async function loadSessions() {
  try {
    const data = await fetchSessions(interfaceMode.value);
    sessions.value = data.sessions || [];
    markConnected();
  } catch (error) {
    console.error("Failed to load sessions:", error);
    markConnectionError();
  }
}

async function selectSession(id) {
  if (sending.value) return;
  try {
    const history = await fetchHistory(interfaceMode.value, id);
    sessionId.value = id;
    messages.value = (history.messages || []).map((message) => ({ ...message, streaming:false }));
    if (isStaff.value) staffView.value = "chat";
    markConnected();
  } catch {
    markConnectionError();
    notifyError("Failed to load chat");
  }
}

async function handleDeleteChat(id) {
  if (sending.value) return;
  const session = sessions.value.find((item) => item.id === id);
  const result = await Swal.fire({
    title:"Delete this chat?",
    text:`"${session?.title || "New Chat"}" will be permanently deleted.`,
    icon:"warning",
    showCancelButton:true,
    confirmButtonText:"Yes, delete it",
    cancelButtonText:"Cancel",
    reverseButtons:true,
    scrollbarPadding:false,
    heightAuto:false,
  });
  if (!result.isConfirmed) return;

  try {
    await deleteSession(interfaceMode.value, id);
    sessions.value = sessions.value.filter((item) => item.id !== id);
    if (sessionId.value === id) {
      if (sessions.value.length) await selectSession(sessions.value[0].id);
      else await handleNewChat();
    }
    markConnected();
  } catch {
    markConnectionError();
    notifyError("Failed to delete chat");
  }
}

async function initChat() {
  try {
    await loadSessions();
    const { session_id } = await fetchDefaultSession(interfaceMode.value);
    sessionId.value = session_id;
    const history = await fetchHistory(interfaceMode.value, session_id);
    messages.value = (history.messages || []).map((message) => ({ ...message, streaming:false }));
    markConnected();
  } catch (error) {
    console.error(error);
    markConnectionError();
  }
}

async function handleNewChat() {
  if (sending.value) return;
  try {
    const { session_id } = await createSession(interfaceMode.value);
    sessionId.value = session_id;
    messages.value = [];
    if (isStaff.value) staffView.value = "chat";
    markConnected();
    await loadSessions();
  } catch {
    markConnectionError();
    notifyError("Failed to create new chat");
  }
}

async function handleSend(text) {
  sending.value = true;
  messages.value.push({ role:"user", content:text, streaming:false });
  const assistantMessage = reactive({ role:"assistant", content:"", streaming:true });
  messages.value.push(assistantMessage);

  try {
    const stream = isStaff.value ? streamWorkerChat : streamCustomerChat;
    await stream(text, sessionId.value, {
      onToken: (token) => (assistantMessage.content += token),
      onSessionId: (id) => (sessionId.value = id),
      onError: (error) => (assistantMessage.content += `\n[error: ${error}]`),
    });
    markConnected();
  } catch (error) {
    assistantMessage.content += `\n[error: ${error.message}]`;
    markConnectionError();
  } finally {
    assistantMessage.streaming = false;
    sending.value = false;
    await loadSessions();
  }
}

async function handleLogout() {
  await logout();
  authUser.value = null;
  navigate("/login");
}

async function initializeApp() {
  if (isAuthPage.value) return;
  if (isStaff.value) {
    try {
      const user = await getMe();
      if (user.role !== "WORKER") throw new Error("KWE staff access required");
      authUser.value = user;
    } catch {
      clearAuthSession();
      navigate("/login");
      return;
    }
  }
  await initChat();
}

onMounted(initializeApp);
</script>

<template>
  <AuthPage v-if="page === '/login'" mode="login" />
  <AuthPage v-else-if="page === '/register'" mode="register" />

  <div v-else id="app-shell">
    <AppSidebar
      :open="isSidebarOpen"
      :is-staff="isStaff"
      :staff-view="staffView"
      :sessions="sessions"
      :session-id="sessionId"
      :sending="sending"
      @toggle="isSidebarOpen = !isSidebarOpen"
      @view="staffView = $event"
      @new-chat="handleNewChat"
      @select-session="selectSession"
      @delete-session="handleDeleteChat"
      @logout="handleLogout"
    />

    <main class="main-area">
      <AppHeader
        :title="interfaceTitle"
        :description="interfaceDescription"
        :status-text="statusText"
        :connection-error="connectionError"
        :label="isStaff ? (authUser?.name || 'STAFF') : 'CUSTOMER'"
      />

      <template v-if="!isStaff || staffView === 'chat'">
        <ChatWindow
          :messages="messages"
          :empty-hint="isStaff ? 'Ask about shipments, documents, compliance or uploaded files.' : 'Ask about your shipment status or documents you need to provide.'"
        />
        <ChatInput :disabled="sending" @send="handleSend" />
      </template>

      <Upload v-else-if="staffView === 'upload'" :api-base="API_BASE" />
      <ShipmentWorkspacePage v-else-if="staffView === 'shipments'" :api-base="API_BASE" />
      <DocumentReviewPage v-else-if="staffView === 'review'" :api-base="API_BASE" />
      <ActivityLog v-else-if="staffView === 'activity'" :api-base="API_BASE" />
    </main>
  </div>
</template>

<style scoped>
#app-shell { height:100%; display:flex; background:#f6f8fb; color:#172033; font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; overflow:hidden; }
.main-area { flex:1; min-width:0; height:100%; display:flex; flex-direction:column; background:#f8fafc; }
</style>
