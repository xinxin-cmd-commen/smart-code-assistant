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
      <MessageList :messages="messages" :pending="streaming" />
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
} from "../api/chat.js";

const sessions = ref([]);
const activeId = ref("");
const messages = ref([]);
const streaming = ref(false);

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
