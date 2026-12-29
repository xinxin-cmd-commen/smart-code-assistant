<template>
  <el-scrollbar ref="scrollRef" class="msg-list">
    <div v-for="(m, i) in messages" :key="i" class="row" :class="m.role">
      <div class="bubble" :class="{ result: m.isResult }">
        <template v-if="m.role === 'assistant'">
          <template v-for="(seg, j) in segments(m.content)" :key="j">
            <div v-if="seg.type === 'text'" class="text">{{ seg.text }}</div>
            <div v-else class="code-block">
              <div class="code-bar">
                <span class="lang">{{ seg.language }}</span>
                <button
                  class="run-btn"
                  :disabled="runningCode === seg.code"
                  @click="onRun(seg)"
                >
                  {{ runningCode === seg.code ? "运行中…" : "运行" }}
                </button>
              </div>
              <pre class="code">{{ seg.code }}</pre>
            </div>
          </template>
        </template>
        <template v-else>{{ m.content }}</template>
      </div>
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
const emit = defineEmits(["run-code"]);

const scrollRef = ref(null);
const runningCode = ref("");

const FENCE_RE = /```(\w*)\n([\s\S]*?)```/g;

/** 把助手回复拆成普通文本段与围栏代码块段。 */
function segments(content) {
  const segs = [];
  const re = new RegExp(FENCE_RE.source, FENCE_RE.flags);
  let last = 0;
  let m;
  while ((m = re.exec(content || ""))) {
    if (m.index > last) segs.push({ type: "text", text: content.slice(last, m.index) });
    segs.push({
      type: "code",
      language: m[1] || "python",
      code: m[2].replace(/\n$/, ""),
    });
    last = re.lastIndex;
  }
  if (last < (content || "").length) segs.push({ type: "text", text: content.slice(last) });
  return segs.filter((s) => s.type === "code" || s.text.trim());
}

function onRun(seg) {
  runningCode.value = seg.code;
  emit("run-code", { language: seg.language, code: seg.code });
}

function finishRun() {
  runningCode.value = "";
}

defineExpose({ finishRun });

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
.bubble.result {
  background: #eef3ff;
  border: 1px dashed #b3d1ff;
}
.thinking {
  color: #909399;
}
.text {
  white-space: pre-wrap;
}
.code-block {
  margin: 8px 0;
  border-radius: 8px;
  overflow: hidden;
  background: #ffffff;
  border: 1px solid #e4e7ed;
}
.code-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 10px;
  background: #fafafa;
  border-bottom: 1px solid #ebeef5;
}
.lang {
  font-size: 12px;
  color: #909399;
  text-transform: lowercase;
}
.run-btn {
  font-size: 12px;
  padding: 3px 10px;
  border: 1px solid #409eff;
  background: #fff;
  color: #409eff;
  border-radius: 6px;
  cursor: pointer;
}
.run-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.code {
  margin: 0;
  padding: 10px 12px;
  font-family: Consolas, Menlo, monospace;
  font-size: 13px;
  white-space: pre;
  overflow-x: auto;
}
</style>
