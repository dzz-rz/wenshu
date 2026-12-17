<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import AppHeader from './components/AppHeader.vue'
import EmptyState from './components/EmptyState.vue'
import MessageList from './components/MessageList.vue'
import QueryComposer from './components/QueryComposer.vue'
import { useChatStore } from './stores/chat'

const store = useChatStore()
const scrollRef = ref<HTMLElement | null>(null)
const composerRef = ref<InstanceType<typeof QueryComposer> | null>(null)
const nearBottom = ref(true)

function onScroll(): void {
  const el = scrollRef.value
  if (!el) return

  nearBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 80
}

function scrollToBottom(force = false): void {
  const el = scrollRef.value
  if (!el) return
  if (!force && !nearBottom.value) return

  void nextTick(() => {
    el.scrollTop = el.scrollHeight
    nearBottom.value = true
  })
}

function handleSend(query: string): void {
  scrollToBottom(true)
  void store.send(query)
}

function handleRetry(query: string): void {
  scrollToBottom(true)
  void store.send(query)
}

function handlePick(question: string): void {
  composerRef.value?.fill(question)
}

/** 用于触发“是否跟随滚动”的轻量变化签名 */
function progressSignature(): string {
  const last = store.turns[store.turns.length - 1]
  if (!last) return '0'
  if (last.role === 'user') return `${store.turns.length}|user`

  const steps = last.steps
    .map((step) => `${step.node}:${step.status}:${step.attempts}`)
    .join(',')
  return `${store.turns.length}|${last.phase}|${steps}|${last.result?.length ?? 0}`
}

watch(progressSignature, () => scrollToBottom())
</script>

<template>
  <div class="app-shell">
    <AppHeader
      :streaming="store.isStreaming"
      :offline="store.serviceState === 'unreachable'"
    />

    <main ref="scrollRef" class="app-main" @scroll.passive="onScroll">
      <EmptyState v-if="store.turns.length === 0" @pick="handlePick" />
      <MessageList
        v-else
        :turns="store.turns"
        @pick="handlePick"
        @retry="handleRetry"
      />
    </main>

    <QueryComposer
      ref="composerRef"
      :streaming="store.isStreaming"
      @send="handleSend"
      @stop="store.stop()"
    />
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  height: 100dvh;
  overflow: hidden;
  background: var(--color-bg);
}

.app-main {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 26px clamp(16px, 4vw, 32px) 36px;
}

@media (max-width: 768px) {
  .app-main {
    padding: 18px 14px 24px;
  }
}
</style>
