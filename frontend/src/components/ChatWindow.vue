<script setup>
import { ref, watch, nextTick } from "vue";
import MessageBubble from "./MessageBubble.vue";
import { marked } from "marked";
import DOMPurify from "dompurify";

const props = defineProps({
  messages: { type: Array, required: true },
  emptyHint: { type: String, default: "Ask me anything about your shipment." },
});

const windowRef = ref(null);

const renderMarkdown = (text) => {
  if (!text) return "";
  const rawHtml = marked(text.trim());
  return DOMPurify.sanitize(rawHtml);
};

async function scrollToBottom() {
  await nextTick();
  if (windowRef.value) windowRef.value.scrollTop = windowRef.value.scrollHeight;
}

watch(
  () => [props.messages.length, props.messages.at(-1)?.content],
  scrollToBottom,
  { flush: "post" }
);

defineExpose({ scrollToBottom });
</script>

<template>
  <div id="chat-window" ref="windowRef">
    <!-- Inner wrapper centers content while scrollbar stays on the far right -->
    <div class="chat-content-inner">
      <div class="empty-hint" v-if="messages.length === 0">
        {{ emptyHint }}
      </div>
      
      <MessageBubble
        v-for="(m, i) in messages"
        :key="i"
        :role="m.role"
        :content="m.role === 'assistant' ? renderMarkdown(m.content) : m.content"
        :streaming="!!m.streaming"
      />
    </div>
  </div>
</template>

<style scoped>
/* Full-width scroll container pushes scrollbar to the far right edge */
#chat-window {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  width: 100%;
  box-sizing: border-box;
}

/* Inner container keeps chat bubbles centered at max-width */
.chat-content-inner {
  max-width: 760px;
  width: 100%;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.empty-hint {
  color: var(--muted);
  text-align: center;
  margin-top: 40px;
  font-size: 14px;
}
</style>