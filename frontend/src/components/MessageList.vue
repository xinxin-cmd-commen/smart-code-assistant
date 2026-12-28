<template>
  <el-scrollbar ref="scrollRef" class="msg-list">
    <div v-for="(m, i) in messages" :key="i" class="row" :class="m.role">
      <div class="bubble">{{ m.content }}</div>
    </div>
    <div v-if="pending" class="row assistant">
      <div class="bubble thinking">正在输入…</div>
    </div>
  </el-scrollbar>
</template>

<script setup>
import { nextTick, ref, watch } from "vue";

const props = defineProps({
  messages: { type: Array, default: () => [] },
  pending: { type: Boolean, default: false },
});

const scrollRef = ref(null);

async function scrollToBottom() {
  await nextTick();
  const el = scrollRef.value?.wrapRef;
  if (el) el.scrollTop = el.scrollHeight;
}

watch(() => [props.messages.length, props.pending], scrollToBottom, { deep: true });
watch(() => props.messages.map((m) => m.content).join(""), scrollToBottom);
</script>

<style scoped>
.msg-list {
  height: 100%;
  padding: 16px;
}
.row {
  display: flex;
  margin-bottom: 14px;
}
.row.user {
  justify-content: flex-end;
}
.bubble {
  max-width: 72%;
  padding: 10px 14px;
  border-radius: 10px;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.6;
}
.row.user .bubble {
  background: #409eff;
  color: #fff;
}
.row.assistant .bubble {
  background: #f5f7fa;
}
.thinking {
  color: #909399;
}
</style>
