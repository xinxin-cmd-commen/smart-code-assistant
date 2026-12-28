<template>
  <div class="session-list">
    <div class="head">
      <span class="title">会话列表</span>
      <el-button size="small" :icon="Plus" @click="$emit('create')">新建</el-button>
    </div>
    <el-scrollbar class="list">
      <div
        v-for="s in sessions"
        :key="s.id"
        class="item"
        :class="{ active: s.id === activeId }"
        @click="$emit('select', s.id)"
      >
        <span class="name" :title="s.title">{{ s.title }}</span>
        <span class="ops">
          <el-button link size="small" :icon="Edit" @click.stop="onRename(s)" />
          <el-button link size="small" :icon="Delete" @click.stop="onRemove(s)" />
        </span>
      </div>
      <el-empty v-if="!sessions.length" description="暂无会话" :image-size="60" />
    </el-scrollbar>
  </div>
</template>

<script setup>
import { ElMessageBox, ElMessage } from "element-plus";
import { Plus, Edit, Delete } from "@element-plus/icons-vue";

const props = defineProps({
  sessions: { type: Array, default: () => [] },
  activeId: { type: String, default: "" },
});

const emit = defineEmits(["select", "create", "rename", "remove"]);

async function onRename(session) {
  try {
    const { value } = await ElMessageBox.prompt("请输入新会话标题", "重命名", {
      inputValue: session.title,
      inputValidator: (v) => (v && v.trim() ? true : "标题不能为空"),
    });
    emit("rename", session.id, value.trim());
  } catch {
    /* 取消 */
  }
}

async function onRemove(session) {
  try {
    await ElMessageBox.confirm(`确认删除会话「${session.title}」？`, "删除", {
      type: "warning",
    });
    emit("remove", session.id);
  } catch {
    /* 取消 */
  }
}
</script>

<style scoped>
.session-list {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
}
.head .title {
  font-weight: 600;
}
.list {
  flex: 1;
  padding: 0 8px;
}
.item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 4px;
}
.item:hover {
  background: #f5f7fa;
}
.item.active {
  background: #ecf5ff;
}
.item .name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.item .ops {
  display: none;
}
.item:hover .ops {
  display: inline-flex;
}
</style>
