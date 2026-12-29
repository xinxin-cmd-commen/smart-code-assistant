<template>
  <div class="chat-view">
    <aside class="side">
      <SessionList
        :sessions="sessions"
        :active-id="activeId"
        @select="onSelect"
        @create="onCreate"
        @rename="onRename"
        @remove="onRemove"
      />
    </aside>
    <section class="main">
      <MessageList
        ref="msgListRef"
        :messages="messages"
        :pending="streaming"
        @run-code="onRunCode"
      />
      <ChatInput :disabled="!activeId || streaming" @send="onSend" />
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import SessionList from "../components/SessionList.vue";
import MessageList from "../components/MessageList.vue";
import ChatInput from "../components/ChatInput.vue";
import {
  listSessions,
  createSession,
  renameSession,
  deleteSession,
  getSession,
  streamChat,
  executeCode,
} from "../api/chat.js";

const sessions = ref([]);
const activeId = ref("");
const messages = ref([]);
const streaming = ref(false);
const msgListRef = ref(null);

async function loadSessions() {
  sessions.value = (await listSessions()).sessions || [];
}

async function loadHistory(id) {
  const detail = await getSession(id);
  messages.value = (detail.messages || []).map((m) => ({
    role: m.role,
    content: m.content,
  }));
}

async function onSelect(id) {
  activeId.value = id;
  await loadHistory(id);
}

async function onCreate() {
  const sess = await createSession("新会话");
  await loadSessions();
  await onSelect(sess.id);
}

async function onRename(id, title) {
  await renameSession(id, title);
  await loadSessions();
}

async function onRemove(id) {
  await deleteSession(id);
  await loadSessions();
  if (activeId.value === id) {
    activeId.value = "";
    messages.value = [];
    if (sessions.value.length) await onSelect(sessions.value[0].id);
  }
}

async function onSend(text) {
  if (!activeId.value) return;
  messages.value.push({ role: "user", content: text });
  const assistant = { role: "assistant", content: "" };
  messages.value.push(assistant);
  streaming.value = true;

  try {
    await streamChat(activeId.value, text, (evt) => {
      if (evt.type === "delta") assistant.content += evt.content;
      else if (evt.type === "done") assistant.content = evt.answer || assistant.content;
      else if (evt.type === "error") ElMessage.error(evt.message);
    });
  } catch (e) {
    ElMessage.error(e.message);
    assistant.content = assistant.content || "（回复失败）";
  } finally {
    streaming.value = false;
  }
}

function formatResult(r) {
  const lines = [`执行结果（${r.language || "python"}，退出码 ${r.exit_code ?? "-"}）：`];
  if (r.stdout) lines.push(r.stdout.trimEnd());
  if (r.stderr) lines.push("标准错误：" + r.stderr.trimEnd());
  if (r.status === "error") lines.push("状态：" + (r.message || "执行失败"));
  return lines.join("\n");
}

async function onRunCode({ language, code }) {
  try {
    const r = await executeCode(code, language);
    messages.value.push({ role: "assistant", content: formatResult(r), isResult: true });
  } catch (e) {
    messages.value.push({ role: "assistant", content: "执行失败：" + e.message, isResult: true });
  } finally {
    msgListRef.value?.finishRun();
  }
}

onMounted(async () => {
  await loadSessions();
  if (sessions.value.length) await onSelect(sessions.value[0].id);
});
</script>

<style scoped>
.chat-view {
  display: flex;
  height: 100%;
}
.side {
  width: 260px;
  border-right: 1px solid #ebeef5;
}
.main {
  flex: 1;
  display: flex;
  flex-direction: column;
}
</style>
