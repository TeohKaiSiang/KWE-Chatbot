<script setup>
import { ref } from "vue";

const props = defineProps({
  disabled: { type: Boolean, default: false },
});
const emit = defineEmits(["send"]);

const draft = ref("");

function submit() {
  const text = draft.value.trim();
  if (!text || props.disabled) return;
  emit("send", text);
  draft.value = "";
}

function handleKeydown(e) {
  // Enter sends; Shift+Enter inserts a newline.
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    submit();
  }
}
</script>

<template>
  <div id="input-bar">
    <form id="input-form" @submit.prevent="submit">
      <textarea
        id="input-box"
        rows="1"
        v-model="draft"
        placeholder="Type a message and press Enter..."
        @keydown="handleKeydown"
      ></textarea>
      <button id="send-btn" type="submit" :disabled="disabled || !draft.trim()">
        Send
      </button>
    </form>
  </div>
</template>

<style scoped>
#input-bar {
  border-top: 1px solid var(--border);
  background: var(--panel);
  padding: 16px;
  display: flex;
  justify-content: center;
}
#input-form {
  display: flex;
  gap: 10px;
  width: 100%;
  max-width: 760px;
}
#input-box {
  flex: 1;
  background: var(--text);
  border: 1px solid var(--border);
  border-radius: 10px;
  color: var(--bg);
  padding: 12px 14px;
  font-size: 14.5px;
  resize: none;
  font-family: inherit;
}
#input-box:focus {
  outline: none;
  border-color: var(--bubble-user);
}
#send-btn {
  background: var(--bubble-user);
  color: white;
  border: none;
  border-radius: 10px;
  padding: 0 20px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
#send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
