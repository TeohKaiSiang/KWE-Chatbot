<script setup>
const props = defineProps({
  open: { type: Boolean, default: true },
  isStaff: { type: Boolean, default: false },
  staffView: { type: String, default: "chat" },
  sessions: { type: Array, default: () => [] },
  sessionId: { type: [String, Number], default: null },
  sending: { type: Boolean, default: false },
});

const emit = defineEmits(["toggle", "view", "new-chat", "select-session", "delete-session", "logout"]);

const staffNav = [
  { id: "chat", label: "Assistant", icon: "/chat.png" },
  { id: "upload", label: "Upload", icon: "/upload.png" },
  { id: "shipments", label: "Shipments", icon: "/tracking.png" },
  { id: "review", label: "Document Review", icon: "/review.png" },
  { id: "activity", label: "Activity Log", icon: "/clock.png" },
];
</script>

<template>
  <aside class="sidebar" :class="{ closed: !open }">
    <template v-if="open">
      <div class="sidebar-header">
        <a href="https://www.kwe.com/" target="_blank" rel="noopener noreferrer" class="logo-link">
          <img src="/kwe_logos.svg" alt="KWE" class="sidebar-logo" />
        </a>
        <button class="toggle-sidebar-btn" type="button" @click="emit('toggle')" title="Collapse sidebar">☰</button>
      </div>

      <template v-if="isStaff">
        <div class="sidebar-title first-title">Staff Workspace</div>
        <nav class="staff-nav">
          <button v-for="item in staffNav" :key="item.id" :class="{ active: staffView === item.id }" @click="emit('view', item.id)">
            <img :src="item.icon" :alt="item.label" class="icon" />{{ item.label }}
          </button>
        </nav>
      </template>

      <button id="new-chat-btn" type="button" :disabled="sending" @click="emit('new-chat')">
        <span class="new-chat-icon">+</span><span>New Chat</span>
      </button>

      <div class="sidebar-title">Recent Chats</div>
      <div class="session-list">
        <div v-for="session in sessions" :key="session.id" class="session-row" :class="{ active: session.id === sessionId && (!isStaff || staffView === 'chat') }">
          <button class="session-item" type="button" @click="emit('select-session', session.id)">
            <span class="session-icon">💬</span><span class="session-name">{{ session.title || "New Chat" }}</span>
          </button>
          <button class="delete-chat-btn" type="button" title="Delete chat" :disabled="sending" @click.stop="emit('delete-session', session.id)">×</button>
        </div>
      </div>

      <div class="sidebar-footer">
        <span class="footer-dot"></span><span>{{ isStaff ? 'KWE Staff Portal' : 'Customer Portal' }}</span>
        <button v-if="isStaff" type="button" class="footer-link" @click="emit('logout')">Logout</button>
      </div>
    </template>

    <div v-else class="mini-sidebar">
      <button class="mini-logo-btn" type="button" @click="emit('toggle')" title="Open sidebar"><img src="/kwe-1.png" alt="KWE Icon" class="mini-logo" /></button>
      <button class="mini-action-btn" type="button" :disabled="sending" @click="emit('new-chat')" title="New Chat">+</button>
      <template v-if="isStaff">
        <button v-for="item in staffNav.slice(1)" :key="item.id" class="mini-action-btn" type="button" @click="emit('view', item.id)" :title="item.label">
          <img :src="item.icon" :alt="item.label" class="icon" />
        </button>
      </template>
    </div>
  </aside>
</template>

<style scoped>
.sidebar { width:270px; flex-shrink:0; display:flex; flex-direction:column; padding:16px 14px; background:#fff; border-right:1px solid #e5e9f0; transition:width .25s ease,padding .25s ease; overflow:hidden; white-space:nowrap; box-sizing:border-box; }
.sidebar.closed { width:64px; padding:16px 10px; }
.sidebar-header { display:flex; align-items:center; justify-content:space-between; padding:0 4px 16px; }
.logo-link { min-width:0; display:flex; align-items:center; }
.sidebar-logo { width:auto; max-width:calc(100% - 42px); height:32px; object-fit:contain; }
.toggle-sidebar-btn,.mini-logo-btn { border:0; background:transparent; border-radius:8px; color:#64748b; cursor:pointer; }
.toggle-sidebar-btn { width:32px; height:32px; }
.toggle-sidebar-btn:hover,.mini-logo-btn:hover { background:#f3f6fa; color:#0b5cab; }
.sidebar-title { margin:22px 0 9px; padding:0 10px; font-size:10px; font-weight:700; letter-spacing:.08em; color:#8a94a6; text-transform:uppercase; }
.sidebar-title.first-title { margin-top:2px; }
.staff-nav { display:flex; flex-direction:column; gap:4px; margin-bottom:16px; }
.staff-nav button { width:100%; display:flex; gap:10px; align-items:center; padding:10px 11px; border:0; border-radius:8px; background:transparent; color:#475569; font-size:13px; font-weight:600; cursor:pointer; text-align:left; }
.staff-nav button:hover { background:#f3f6fa; }
.staff-nav button.active { background:#edf5fc; color:#0b5cab; }
.icon { width:18px; height:18px; object-fit:contain; }
#new-chat-btn { width:100%; display:flex; align-items:center; justify-content:center; gap:8px; border:0; border-radius:8px; padding:11px 14px; background:#0b5cab; color:#fff; font-size:13px; font-weight:600; cursor:pointer; }
#new-chat-btn:disabled { opacity:.55; cursor:not-allowed; }
.new-chat-icon { font-size:18px; }
.session-list { display:flex; flex-direction:column; gap:3px; overflow-y:auto; padding-right:2px; }
.session-row { display:flex; align-items:center; min-width:0; border-radius:8px; }
.session-row:hover { background:#f3f6fa; }
.session-row.active { background:#edf5fc; }
.session-item { flex:1; min-width:0; display:flex; align-items:center; gap:9px; padding:10px 9px; border:0; border-radius:8px; background:transparent; color:#303b4f; text-align:left; font-size:13px; cursor:pointer; }
.session-row.active .session-item { color:#0b5cab; font-weight:600; }
.session-name { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.delete-chat-btn { width:30px; height:30px; margin-right:5px; border:0; border-radius:6px; background:transparent; color:#9aa3b2; font-size:19px; cursor:pointer; opacity:0; }
.session-row:hover .delete-chat-btn,.session-row.active .delete-chat-btn { opacity:1; }
.sidebar-footer { margin-top:auto; display:flex; align-items:center; gap:7px; padding:14px 10px 4px; border-top:1px solid #edf0f4; color:#9aa3b2; font-size:11px; }
.footer-dot { width:7px; height:7px; border-radius:50%; background:#0b5cab; }
.footer-link { margin-left:auto; background:none; border:0; color:#64748b; cursor:pointer; font:inherit; }
.mini-sidebar { display:flex; flex-direction:column; align-items:center; gap:14px; width:100%; }
.mini-logo-btn,.mini-action-btn { width:40px; height:40px; display:flex; align-items:center; justify-content:center; }
.mini-logo { width:26px; height:26px; object-fit:contain; }
.mini-action-btn { border:1px solid #e2e8f0; border-radius:8px; background:#fff; color:#0b5cab; cursor:pointer; }
@media (max-width:700px) { .sidebar { width:220px; } }
</style>
