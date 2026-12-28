<template>
  <div class="app">
    <header class="topbar">
      <span class="logo">智能代码助手</span>
      <el-tabs v-model="tab" class="tabs">
        <el-tab-pane label="对话" name="chat" />
        <el-tab-pane label="知识库" name="knowledge" />
      </el-tabs>
    </header>
    <main class="content">
      <ChatView v-if="tab === 'chat'" />
      <KnowledgeView v-else />
    </main>
  </div>
</template>

<script setup>
import { ref } from "vue";
import ChatView from "./views/ChatView.vue";
import KnowledgeView from "./views/KnowledgeView.vue";

const tab = ref("chat");
</script>

<style scoped>
.app {
  height: 100vh;
  display: flex;
  flex-direction: column;
}
.topbar {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 0 16px;
  border-bottom: 1px solid #ebeef5;
}
.topbar .logo {
  font-weight: 700;
  font-size: 16px;
}
.tabs {
  flex: 1;
}
.content {
  flex: 1;
  overflow: hidden;
}
</style>
