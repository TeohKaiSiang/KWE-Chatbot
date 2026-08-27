<script setup>
defineProps({
  role: { type: String, required: true }, // "user" | "assistant"
  content: { type: String, required: true },
  streaming: { type: Boolean, default: false },
});
</script>

<template>
  <div class="msg" :class="[role, { cursor: streaming && content }]">

    <!-- 1. Typing Dots Animation (Shown while waiting for response) -->
    <div v-if="role === 'assistant' && streaming && !content" class="typing-indicator">
      <span class="dot"></span>
      <span class="dot"></span>
      <span class="dot"></span>
    </div>

    <!-- 2. Assistant rendered as HTML -->
    <div v-else-if="role === 'assistant'" class="body markdown-body" v-html="content"></div>

    <!-- 3. User rendered as plain text -->
    <div v-else class="body user-body">{{ content }}</div>
  </div>
</template>

<style scoped>
.msg {
  line-height: 1.45;
  font-size: 14.5px;
  width: 100%;
  min-width: 0; /* CRITICAL: Prevents flex child from expanding beyond page width */
}

/* User Chat Bubble */
.msg.user {
  align-self: flex-end;
  max-width: 75%;
  padding: 10px 14px;
  border-radius: 14px;
  border-bottom-right-radius: 4px;
  background: var(--bubble-user, #0b5cab);
  color: white;
}

/* Assistant Layout */
.msg.assistant {
  align-self: stretch;
  max-width: 100%;
  background: transparent;
  border: none;
  padding: 0;
  border-radius: 0;
}

/* User plain text formatting */
.user-body {
  white-space: pre-wrap;
  word-break: break-word;
}

/* 3-Dot Typing Animation */
.typing-indicator {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 8px 0;
}

.typing-indicator .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: #17233d;
  animation: typing-bounce 1.4s infinite ease-in-out both;
}

.typing-indicator .dot:nth-child(1) {
  animation-delay: -0.32s;
}

.typing-indicator .dot:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes typing-bounce {
  0%, 80%, 100% {
    transform: scale(0.6);
    opacity: 0.35;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* Cursor animation while text streams in */
.cursor .body::after {
  content: "▍";
  animation: blink 0.8s step-start infinite;
  color: #17233d;
  margin-left: 2px;
  font-size: 13px;
  vertical-align: middle;
}

@keyframes blink {
  50% {
    opacity: 0;
  }
}

/* Assistant Markdown Box */
.markdown-body {
  white-space: normal;
  width: 100%;
  min-width: 0; /* Allows horizontal overflow to be contained inside */
  overflow-x: auto; /* Contains horizontal scroll ONLY in this box */
  overflow-wrap: break-word; /* Automatically wraps long words/URLs */
  word-break: break-word;
}

/* Code block handling for long code lines */
.markdown-body :deep(pre) {
  background: #1e293b;
  color: #f8fafc;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px !important;
  max-width: 100%;
  overflow-x: auto !important; /* Horizontal scrollbar specifically for code blocks */
  white-space: pre; /* Preserves code line breaks without stretching the container */
}

.markdown-body :deep(code) {
  font-family: SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace;
  font-size: 13px;
}

/* Custom Horizontal Scrollbar Styling */
.markdown-body::-webkit-scrollbar,
.markdown-body :deep(pre)::-webkit-scrollbar {
  height: 6px;
}

.markdown-body::-webkit-scrollbar-track,
.markdown-body :deep(pre)::-webkit-scrollbar-track {
  background: transparent;
}

.markdown-body::-webkit-scrollbar-thumb,
.markdown-body :deep(pre)::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

/* Reset default margins inside markdown */
.markdown-body :deep(*) {
  margin-top: 0 !important;
  margin-bottom: 0 !important;
}

/* Enforce EXACT 1-line gap (8px) between sections */
.markdown-body :deep(p),
.markdown-body :deep(ul),
.markdown-body :deep(ol),
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4) {
  margin-bottom: 8px !important;
}

/* Bullet list alignment */
.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 20px !important;
}

.markdown-body :deep(li) {
  margin-bottom: 2px !important;
}

.markdown-body :deep(li p) {
  margin-bottom: 0 !important;
  display: inline;
}

/* Horizontal lines */
.markdown-body :deep(hr) {
  border: none !important;
  border-top: 2px solid #4b5563 !important;
  margin: 12px 0 !important;
  opacity: 1 !important;
}

/* Remove bottom gap from the last item */
.markdown-body :deep(*:last-child) {
  margin-bottom: 0 !important;
}

/* Table Layout and Outline */
.markdown-body :deep(table) {
  display: block !important;
  width: 100% !important;
  overflow-x: auto !important;
  border-collapse: collapse !important;
  margin-bottom: 8px !important;
  font-size: 13.5px;
  word-break: normal !important;
}

/* Border outline for headers and cells */
.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid #cbd5e1 !important;
  padding: 8px 12px !important;
  text-align: left;
  min-width: 120px; /* Guarantees readable column widths in half-screen mode */
  word-break: normal !important;
}

/* Header row background */
.markdown-body :deep(th) {
  background-color: #f1f5f9 !important;
  font-weight: 600;
  color: #1e293b;
  white-space: nowrap; /* Keeps header titles neatly on one line */
}

/* Alternating row background for readability */
.markdown-body :deep(tr:nth-child(even)) {
  background-color: #f8fafc !important;
}
</style>