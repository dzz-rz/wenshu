<script setup lang="ts">
import { computed } from 'vue'
import type { ClarifyInfo } from '../types/agent'
import { resolveClarifyCopy, resolveGuideQuestions } from '../utils/clarify'

const props = defineProps<{ clarify: ClarifyInfo }>()
const emit = defineEmits<{ pick: [question: string] }>()

const copy = computed(() => resolveClarifyCopy(props.clarify.reason))
const questions = computed(() => resolveGuideQuestions(props.clarify.questions))
</script>

<template>
  <section class="clarify-card" aria-label="需要补充信息">
    <span class="clarify-icon" aria-hidden="true">!</span>

    <div class="clarify-body">
      <h3 class="clarify-title">{{ copy.title }}</h3>
      <p class="clarify-desc">{{ copy.description }}</p>

      <div class="suggestion-list" role="list" aria-label="建议问题">
        <button
          v-for="question in questions"
          :key="question"
          type="button"
          class="suggestion-chip"
          role="listitem"
          @click="emit('pick', question)"
        >
          {{ question }}
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.clarify-card {
  display: flex;
  gap: 12px;
  margin-top: 14px;
  padding: 16px 18px;
  border-radius: var(--radius-md);
  border: 1px solid #eadfc8;
  background: var(--color-warning-weak);
}

.clarify-icon {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #f2e2bf;
  color: var(--color-warning);
  font-size: 13px;
  font-weight: 700;
  flex: none;
  margin-top: 1px;
}

.clarify-body {
  min-width: 0;
}

.clarify-title {
  font-size: 14px;
  font-weight: 600;
  color: #6b4d10;
}

.clarify-desc {
  margin-top: 4px;
  font-size: 13px;
  line-height: 1.7;
  color: #7a6132;
}

.suggestion-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.suggestion-chip {
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid #e2d3b2;
  background: rgba(255, 255, 255, 0.72);
  color: #6b5424;
  font-size: 12px;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    color 0.15s ease,
    background 0.15s ease;
}

.suggestion-chip:hover {
  border-color: var(--color-warning);
  color: var(--color-warning);
  background: #fff;
}
</style>
