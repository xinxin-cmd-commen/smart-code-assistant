<template>
  <div class="chat-input">
    <el-input
      v-model="text"
      type="textarea"
      :rows="3"
      resize="none"
      placeholder="输入问题或代码，Enter 发送，Shift+Enter 换行"
      :disabled="disabled"
      @keydown.enter.exact.prevent="onSend"
    />
    <el-button
      class="send-btn"
      type="primary"
      :icon="Promotion"
      :disabled="disabled || !text.trim()"
      @click="onSend"
    >
      发送
    </el-button>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { Promotion } from "@element-plus/icons-vue";

const props = defineProps({
  disabled: { type: Boolean, default: false },
});

const emit = defineEmits(["send"]);
const text = ref("");

function onSend() {
  const value = text.value.trim();
  if (!value || props.disabled) return;
  emit("send", value);
  text.value = "";
}
</script>

<style scoped>
.chat-input {
  display: flex;
  gap: 10px;
  padding: 12px 16px;
  border-top: 1px solid #ebeef5;
}
.send-btn {
  align-self: flex-end;
}
</style>
