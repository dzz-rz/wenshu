<script setup lang="ts">
defineProps<{ streaming: boolean; offline?: boolean }>()
</script>

<template>
  <header class="app-header">
    <div class="brand">
      <span class="brand-mark" aria-hidden="true">NL</span>
      <div class="brand-text">
        <h1 class="brand-title">数据问答工作台</h1>
        <p class="brand-subtitle">自然语言查询业务数据仓库 · 仅支持聚合分析</p>
      </div>
    </div>

    <span
      class="service-status"
      :class="streaming ? 'is-busy' : offline ? 'is-offline' : 'is-ready'"
      role="status"
      aria-live="polite"
    >
      <span class="status-dot" aria-hidden="true" />
      {{ streaming ? '查询进行中' : offline ? '服务未连接' : '服务就绪' }}
    </span>
  </header>
</template>

<style scoped>
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px clamp(16px, 4vw, 32px);
  background: rgba(255, 255, 255, 0.86);
  border-bottom: 1px solid var(--color-border);
  backdrop-filter: blur(8px);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--color-accent);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 13px;
  letter-spacing: 0.5px;
  flex: none;
}

.brand-text {
  min-width: 0;
}

.brand-title {
  font-size: 17px;
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: 0.2px;
}

.brand-subtitle {
  margin-top: 2px;
  font-size: 12px;
  color: var(--color-text-muted);
}

.service-status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 11px;
  border-radius: 999px;
  font-size: 12px;
  color: var(--color-text-secondary);
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  white-space: nowrap;
  flex: none;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-text-muted);
}

.service-status.is-ready .status-dot {
  background: var(--color-success);
}

.service-status.is-offline .status-dot {
  background: var(--color-danger);
}

.service-status.is-busy .status-dot {
  background: var(--color-accent);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  50% {
    opacity: 0.35;
  }
}

@media (max-width: 768px) {
  .app-header {
    padding: 14px 16px;
  }

  .brand-subtitle {
    display: none;
  }

  .service-status {
    font-size: 11px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .service-status.is-busy .status-dot {
    animation: none;
  }
}
</style>
