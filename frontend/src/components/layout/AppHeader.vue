<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, required: true },
  statusText: { type: String, required: true },
  connectionError: { type: Boolean, default: false },
  label: { type: String, required: true },
});
</script>

<template>
  <header class="app-header">
    <div>
      <h1>{{ title }}</h1>
      <div class="interface-description">{{ description }}</div>
      <div class="status">
        <span class="status-dot" :class="{ error: connectionError }"></span>
        <span>{{ statusText }}</span>
      </div>
    </div>
    <span class="header-label">{{ label }}</span>
  </header>
</template>

<style scoped>
.app-header { height:70px; flex-shrink:0; padding:0 26px; display:flex; align-items:center; justify-content:space-between; background:#fff; border-bottom:1px solid #e5e9f0; box-sizing:border-box; }
h1 { margin:0; font-size:15px; font-weight:650; color:#1d2939; }
.interface-description { margin-top:3px; color:#64748b; font-size:12px; }
.status { margin-top:3px; display:flex; align-items:center; font-size:11px; color:#8a94a6; }
.status-dot { width:7px; height:7px; margin-right:6px; border-radius:50%; background:#20a464; }
.status-dot.error { background:#d64545; }
.header-label { padding:6px 10px; border:1px solid #e1e7ef; border-radius:6px; background:#f8fafc; color:#64748b; font-size:11px; font-weight:700; letter-spacing:.04em; }
@media (max-width:700px) { .app-header { padding:0 16px; } .header-label { display:none; } }
</style>
