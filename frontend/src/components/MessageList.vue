<script setup lang="ts">
import type { ChatTurn } from '../types/agent'
import AssistantMessage from './AssistantMessage.vue'
import UserMessage from './UserMessage.vue'

defineProps<{ turns: ChatTurn[] }>()
const emit = defineEmits<{
  pick: [question: string]
  retry: [query: string]
}>()
</script>

<template>
  <div class="message-list">
    <template v-for="turn in turns" :key="turn.id">
      <UserMessage v-if="turn.role === 'user'" :query="turn.query" />

      <AssistantMessage
        v-else
        :turn="turn"
        @pick="emit('pick', $event)"
        @retry="emit('retry', $event)"
      />
    </template>
  </div>
</template>

<style scoped>
.message-list {
  display: flex;
  flex-direction: column;
  gap: 22px;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
}
</style>
