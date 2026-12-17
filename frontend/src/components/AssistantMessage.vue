<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { AssistantTurn } from '../types/agent'
import { formatDuration } from '../utils/format'
import ClarifyCard from './ClarifyCard.vue'
import ErrorNotice from './ErrorNotice.vue'
import ResultTable from './ResultTable.vue'
import StepTimeline from './StepTimeline.vue'

const props = defineProps<{ turn: AssistantTurn }>()
const emit = defineEmits<{
  pick: [question: string]
  retry: [query: string]
}>()

const expanded = ref(true)

watch(
  () => props.turn.phase,
  (phase) => {
    if (phase !== 'streaming') expanded.value = false
  },
)

const isStreaming = computed(() => props.turn.phase === 'streaming')
const completedSteps = computed(
  () => props.turn.steps.filter((step) => step.status === 'success').length,
)
const duration = computed(() =>
  props.turn.finishedAt === null
    ? null
    : formatDuration(props.turn.finishedAt - props.turn.startedAt),
)

const PHASE_LABELS: Record<AssistantTurn['phase'], string> = {
  streaming: '分析中',
  done: '已完成',
  clarify: '待补充信息',
  error: '失败',
  aborted: '已停止',
}

const phaseLabel = computed(() => PHASE_LABELS[props.turn.phase])
</script>

<template>
  <article class="assistant-message">
    <header class="assistant-header">
      <span class="assistant-avatar" aria-hidden="true">AI</span>
      <div class="assistant-meta">
        <span class="assistant-title">数据分析</span>
        <span
          class="phase-tag"
          :class="`is-${turn.phase}`"
          aria-live="polite"
        >
          {{ phaseLabel }}
        </span>
        <span v-if="duration" class="duration">用时 {{ duration }}</span>
      </div>
    </header>

    <div v-if="turn.steps.length > 0" class="steps-block">
      <button
        type="button"
        class="steps-toggle"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        <span
          class="chevron"
          :class="{ 'is-open': expanded }"
          aria-hidden="true"
        />
        <span v-if="isStreaming">
          执行过程 · {{ completedSteps }}/{{ turn.steps.length }} 完成
        </span>
        <span v-else>
          完成 {{ completedSteps }}/{{ turn.steps.length }} 个步骤
        </span>
      </button>

      <StepTimeline v-show="expanded" :steps="turn.steps" />
    </div>

    <ClarifyCard
      v-if="turn.phase === 'clarify' && turn.clarify"
      :clarify="turn.clarify"
      @pick="emit('pick', $event)"
    />

    <template v-if="turn.result !== null">
      <div class="result-divider" />
      <ResultTable :rows="turn.result" />
    </template>

    <ErrorNotice
      v-if="turn.phase === 'error' && turn.message"
      :message="turn.message"
      @retry="emit('retry', turn.query)"
    />

    <p v-else-if="turn.phase === 'aborted'" class="aborted-note">
      已停止生成，可重新提问。
    </p>
  </article>
</template>

<style scoped>
.assistant-message {
  padding: 18px 20px 20px;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
}

.assistant-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.assistant-avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 9px;
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
  font-family: var(--font-mono);
  font-size: 12px;
  flex: none;
}

.assistant-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.assistant-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text);
}

.phase-tag {
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--color-text-secondary);
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
}

.phase-tag.is-streaming {
  color: var(--color-accent);
  background: var(--color-accent-weak);
  border-color: #dbe2fb;
}

.phase-tag.is-done {
  color: var(--color-success);
  background: var(--color-success-weak);
  border-color: #cfe9dc;
}

.phase-tag.is-clarify {
  color: var(--color-warning);
  background: var(--color-warning-weak);
  border-color: #eadfc8;
}

.phase-tag.is-error {
  color: var(--color-danger);
  background: var(--color-danger-weak);
  border-color: #f2d2d2;
}

.duration {
  font-size: 11px;
  color: var(--color-text-muted);
  font-variant-numeric: tabular-nums;
}

.steps-block {
  margin-bottom: 4px;
}

.steps-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
  border: 0;
  background: transparent;
  color: var(--color-text-secondary);
  font-size: 12px;
  cursor: pointer;
}

.steps-toggle:hover {
  color: var(--color-accent);
}

.chevron {
  width: 0;
  height: 0;
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
  border-top: 5px solid currentColor;
  transition: transform 0.18s ease;
}

.chevron.is-open {
  transform: rotate(180deg);
}

.result-divider {
  height: 1px;
  margin: 16px 0 14px;
  background: var(--color-border);
}

.aborted-note {
  margin-top: 12px;
  font-size: 12px;
  color: var(--color-text-muted);
}
</style>
