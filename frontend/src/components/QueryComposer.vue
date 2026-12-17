<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'

const props = defineProps<{ streaming: boolean }>()
const emit = defineEmits<{
  send: [query: string]
  stop: []
}>()

const draft = ref('')
const composing = ref(false)
const inputRef = ref<{ focus: () => void } | null>(null)

onMounted(() => inputRef.value?.focus())

function submit(): void {
  if (props.streaming) return

  const query = draft.value.trim()
  if (query === '') return

  emit('send', query)
  draft.value = ''
}

function onEnter(event: Event): void {
  // 中文输入法组字期间按 Enter 不应发送
  if (composing.value) return
  event.preventDefault()
  submit()
}

/** 由建议 chip 调用：填入输入框并聚焦，不自动发送 */
function fill(text: string): void {
  draft.value = text
  void nextTick(() => inputRef.value?.focus())
}

defineExpose({ fill })
</script>

<template>
  <footer class="composer">
    <div class="composer-inner">
      <el-input
        ref="inputRef"
        v-model="draft"
        type="textarea"
        :autosize="{ minRows: 1, maxRows: 4 }"
        resize="none"
        placeholder="例如：各省份的 GMV 是多少？"
        aria-label="输入问题"
        @keydown.enter.exact="onEnter"
        @compositionstart="composing = true"
        @compositionend="composing = false"
      />

      <div class="composer-actions">
        <el-button v-if="streaming" type="danger" plain @click="emit('stop')">
          停止
        </el-button>
        <el-button
          type="primary"
          :disabled="streaming || draft.trim() === ''"
          @click="submit"
        >
          发送
        </el-button>
      </div>
    </div>

    <p class="composer-hint">Enter 发送 · Shift + Enter 换行</p>
  </footer>
</template>

<style scoped>
.composer {
  padding: 14px clamp(16px, 4vw, 32px) 18px;
  border-top: 1px solid var(--color-border);
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(8px);
}

.composer-inner {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
}

.composer-inner :deep(.el-textarea__inner) {
  padding: 11px 14px;
  border-radius: var(--radius-md);
  border-color: var(--color-border-strong);
  box-shadow: none;
  line-height: 1.6;
}

.composer-inner :deep(.el-textarea__inner:focus) {
  border-color: var(--color-accent);
}

.composer-actions {
  display: flex;
  gap: 8px;
  flex: none;
}

.composer-hint {
  width: 100%;
  max-width: var(--content-max);
  margin: 8px auto 0;
  font-size: 11px;
  color: var(--color-text-muted);
}

@media (max-width: 768px) {
  .composer-inner {
    gap: 8px;
  }

  .composer-actions :deep(.el-button) {
    padding-inline: 14px;
  }
}
</style>
