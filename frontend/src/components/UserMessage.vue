<script setup lang="ts">
defineProps<{ query: string }>()
</script>

<template>
  <div class="user-message">
    <div class="bubble">{{ query }}</div>
  </div>
</template>

<style scoped>
.user-message {
  display: flex;
  justify-content: flex-end;
}

.bubble {
  max-width: 72%;
  padding: 11px 16px;
  border-radius: 16px 16px 5px 16px;
  background: var(--color-accent-weak);
  color: var(--color-text);
  border: 1px solid #dbe2fb;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 14px;
  line-height: 1.65;
}

@media (max-width: 768px) {
  .bubble {
    max-width: 88%;
  }
}
</style>
