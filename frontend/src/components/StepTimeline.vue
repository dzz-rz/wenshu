<script setup lang="ts">
import type { StepEntry } from '../types/agent'

defineProps<{ steps: StepEntry[] }>()

const STATUS_TEXT: Record<StepEntry['status'], string> = {
  running: '进行中',
  success: '已完成',
  failed: '失败',
}
</script>

<template>
  <ol class="timeline" aria-label="执行过程">
    <li
      v-for="step in steps"
      :key="step.node"
      class="timeline-item"
      :class="`is-${step.status}`"
    >
      <span class="marker" aria-hidden="true">
        <span v-if="step.status === 'running'" class="spinner" />
        <span v-else-if="step.status === 'success'">✓</span>
        <span v-else>!</span>
      </span>

      <span class="label">{{ step.label }}</span>
      <span v-if="step.attempts > 1" class="attempt">
        第 {{ step.attempts }} 次
      </span>

      <span class="sr-only">{{ STATUS_TEXT[step.status] }}</span>
    </li>
  </ol>
</template>

<style scoped>
.timeline {
  list-style: none;
  margin: 0;
  padding: 6px 0 2px;
}

.timeline-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 0;
  font-size: 13px;
  color: var(--color-text-secondary);
}

.timeline-item:not(:last-child)::after {
  content: '';
  position: absolute;
  left: 7px;
  top: calc(50% + 10px);
  bottom: -8px;
  width: 2px;
  background: var(--color-border);
}

.marker {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  flex: none;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  border: 1px solid var(--color-border);
}

.timeline-item.is-running .marker {
  border-color: var(--color-accent);
  color: var(--color-accent);
  background: var(--color-accent-weak);
}

.timeline-item.is-success .marker {
  border-color: transparent;
  background: var(--color-success-weak);
  color: var(--color-success);
}

.timeline-item.is-failed .marker {
  border-color: transparent;
  background: var(--color-danger-weak);
  color: var(--color-danger);
}

.timeline-item.is-running .label {
  color: var(--color-accent);
}

.timeline-item.is-failed .label {
  color: var(--color-danger);
}

.spinner {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 1.5px solid currentColor;
  border-top-color: transparent;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.attempt {
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  font-size: 11px;
  white-space: nowrap;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@media (prefers-reduced-motion: reduce) {
  .spinner {
    animation: none;
  }
}
</style>
