<template>
  <div class="doc-panel">
    <div class="toolbar">
      <el-input v-model="path" placeholder="本机绝对路径（可选）" class="path-input" />
      <el-input v-model="tags" placeholder="标签，逗号分隔" class="tag-input" />
      <el-upload :auto-upload="false" :show-file-list="false" accept=".md,.txt,.py,.js,.sql,.json,.yaml,.yml,.xml,.html,.htm,.pdf,.docx,.csv,.xlsx,.xls" :on-change="onFile">
        <el-button :icon="Upload">选择文件</el-button>
      </el-upload>
      <el-button type="primary" @click="onIngest">入库</el-button>
      <el-button @click="onParse">单次解析</el-button>
    </div>

    <div class="filter">
      <el-input v-model="filterTag" placeholder="按标签过滤" clearable class="filter-input" @change="loadDocs" />
      <el-button :icon="Refresh" @click="loadDocs">刷新</el-button>
    </div>

    <el-table :data="documents" v-loading="loading" empty-text="暂无文档">
      <el-table-column prop="file_name" label="文件名" min-width="180" />
      <el-table-column prop="format" label="格式" width="90" />
      <el-table-column prop="tags" label="标签" min-width="120" />
      <el-table-column prop="source" label="来源" width="90" />
      <el-table-column prop="created_at" label="入库时间" width="170" />
      <el-table-column label="操作" width="90">
        <template #default="{ row }">
          <el-button link type="danger" size="small" @click="onRemove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-drawer v-model="parseVisible" title="单次解析结果" size="50%">
      <div v-if="parseResult">
        <p>文件：{{ parseResult.file_name }}（{{ parseResult.format }}）</p>
        <el-divider />
        <pre class="parse-text">{{ parseResult.text }}</pre>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Upload, Refresh } from "@element-plus/icons-vue";
import {
  listDocuments,
  deleteDocument,
  ingestPath,
  parsePath,
  ingestUpload,
  parseUpload,
} from "../api/rag.js";

const documents = ref([]);
const loading = ref(false);
const path = ref("");
const tags = ref("");
const filterTag = ref("");
const selectedFile = ref(null);
const parseResult = ref(null);
const parseVisible = ref(false);

async function loadDocs() {
  loading.value = true;
  try {
    const data = await listDocuments(filterTag.value.trim() || null);
    documents.value = data.documents || [];
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

function onFile(file) {
  selectedFile.value = file.raw;
}

async function onIngest() {
  try {
    if (selectedFile.value) {
      await ingestUpload(selectedFile.value, tags.value);
    } else if (path.value.trim()) {
      await ingestPath({ file_path: path.value.trim(), tags: tags.value });
    } else {
      ElMessage.warning("请先选择文件或填写本机路径");
      return;
    }
    ElMessage.success("已加入知识库");
    selectedFile.value = null;
    path.value = "";
    tags.value = "";
    await loadDocs();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onParse() {
  try {
    if (selectedFile.value) {
      parseResult.value = await parseUpload(selectedFile.value);
    } else if (path.value.trim()) {
      parseResult.value = await parsePath({ file_path: path.value.trim() });
    } else {
      ElMessage.warning("请先选择文件或填写本机路径");
      return;
    }
    parseVisible.value = true;
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onRemove(row) {
  try {
    await ElMessageBox.confirm(`确认删除文档「${row.file_name}」？`, "删除", { type: "warning" });
    await deleteDocument(row.id);
    await loadDocs();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(e.message);
  }
}

onMounted(loadDocs);
</script>

<style scoped>
.doc-panel {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.toolbar {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}
.path-input {
  width: 280px;
}
.tag-input {
  width: 180px;
}
.filter {
  display: flex;
  gap: 10px;
}
.filter-input {
  width: 220px;
}
.parse-text {
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
