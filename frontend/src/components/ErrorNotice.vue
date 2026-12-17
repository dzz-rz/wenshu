<script setup lang="ts">
withDefaults(defineProps<{ message: string; retryable?: boolean }>(), {
  retryable: true,
})
const emit = defineEmits<{ retry: [] }>()
</script>

<template>
  <div class="error-notice" role="alert">
    <span class="error-icon" aria-hidden="true">!</span>
    <p class="error-text">{{ message }}</p>
    <el-button v-if="retryable" size="small" type="danger" plain @click="emit('retry')">
      重试
    </el-button>
  </div>
</template>

<style scoped>
.error-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 10px 14px;
  border-radius: var(--radius-md);
  background: var(--color-danger-weak);
  border: 1px solid #f2d2d2;
}

.error-icon {
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #f5c6c6;
  color: var(--color-danger);
  font-size: 12px;
  font-weight: 700;
  flex: none;
}

.error-text {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: #8c2f2f;
  line-height: 1.6;
}
</style>
