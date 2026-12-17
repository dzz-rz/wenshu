<script setup lang="ts">
import { DEFAULT_GUIDE_QUESTIONS } from '../constants/nodes'

const emit = defineEmits<{ pick: [question: string] }>()
</script>

<template>
  <section class="empty-state" aria-labelledby="empty-title">
    <svg class="empty-mark" viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="32" r="30" fill="var(--color-accent-weak)" />
      <rect x="17" y="35" width="7" height="13" rx="2.5" fill="var(--color-accent)" />
      <rect x="29" y="27" width="7" height="21" rx="2.5" fill="var(--color-accent)" />
      <rect x="41" y="19" width="7" height="29" rx="2.5" fill="var(--color-accent)" />
    </svg>
    <h2 id="empty-title" class="empty-title">用一句话，查清业务数据</h2>
    <p class="empty-desc">
      输入指标、维度和筛选条件，系统会实时展示分析过程，并以表格返回聚合结果。
      一次提问只针对一个问题，每次从零开始分析。
    </p>

    <div class="suggestion-list" role="list" aria-label="示例问题">
      <button
        v-for="question in DEFAULT_GUIDE_QUESTIONS"
        :key="question"
        type="button"
        class="suggestion-chip"
        role="listitem"
        @click="emit('pick', question)"
      >
        {{ question }}
      </button>
    </div>
  </section>
</template>

<style scoped>
.empty-state {
  max-width: 620px;
  margin: clamp(48px, 12vh, 120px) auto;
  padding: 0 8px;
  text-align: center;
}

.empty-mark {
  display: block;
  width: 64px;
  height: 64px;
  margin: 0 auto 18px;
}

.empty-title {
  font-size: 24px;
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: 0.3px;
}

.empty-desc {
  margin: 12px auto 0;
  max-width: 480px;
  color: var(--color-text-secondary);
  font-size: 14px;
  line-height: 1.8;
}

.suggestion-list {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 28px;
}

.suggestion-chip {
  padding: 8px 15px;
  border-radius: 999px;
  border: 1px solid var(--color-border-strong);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    color 0.15s ease,
    background 0.15s ease;
}

.suggestion-chip:hover {
  border-color: var(--color-accent);
  color: var(--color-accent);
  background: var(--color-accent-weak);
}
</style>
