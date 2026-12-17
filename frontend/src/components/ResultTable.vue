<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { ResultRow } from '../types/agent'
import { buildCsv, csvFileName } from '../utils/csv'
import { formatCellText } from '../utils/format'
import { deriveColumns } from '../utils/turnDerive'

const props = defineProps<{ rows: ResultRow[] }>()

const PAGE_SIZE = 20
const page = ref(1)

const columns = computed(() => deriveColumns(props.rows))
const total = computed(() => props.rows.length)
const pagedRows = computed(() =>
  props.rows.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE),
)

const numericColumns = computed(() => {
  const numeric = new Set<string>()
  for (const column of columns.value) {
    const hasValue = props.rows.some((row) => row[column] !== null && row[column] !== undefined)
    if (!hasValue) continue
    const allNumeric = props.rows.every((row) => {
      const value = row[column]
      return value === null || value === undefined || isNumericValue(value)
    })
    if (allNumeric) numeric.add(column)
  }
  return numeric
})

watch(
  () => props.rows.length,
  () => {
    page.value = 1
  },
)

function isNumericValue(value: unknown): boolean {
  if (typeof value === 'number') return true
  if (typeof value === 'string') {
    return value.trim() !== '' && Number.isFinite(Number(value))
  }
  return false
}

function cellValue(row: ResultRow, column: string): unknown {
  return row[column]
}

function cellText(value: unknown): string {
  return formatCellText(value)
}

function isLongText(value: unknown): boolean {
  return cellText(value).length > 30
}

function exportCsv(): void {
  if (props.rows.length === 0) return

  const content = buildCsv(columns.value, props.rows)
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = csvFileName()
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="result-block">
    <div class="result-toolbar">
      <span class="result-count">共 {{ total }} 行</span>
      <el-button
        size="small"
        type="primary"
        plain
        :disabled="rows.length === 0"
        @click="exportCsv"
      >
        导出 CSV
      </el-button>
    </div>

    <template v-if="rows.length > 0">
      <el-table
        :data="pagedRows"
        stripe
        border
        max-height="480"
        class="result-table"
      >
        <el-table-column
          v-for="column in columns"
          :key="column"
          :prop="column"
          :label="column"
          :min-width="120"
          :align="numericColumns.has(column) ? 'right' : 'left'"
        >
          <template #default="{ row }">
            <el-tooltip
              v-if="isLongText(cellValue(row, column))"
              :content="cellText(cellValue(row, column))"
              placement="top"
              effect="dark"
            >
              <span class="cell-text">{{ cellText(cellValue(row, column)) }}</span>
            </el-tooltip>
            <span
              v-else
              class="cell-text"
              :class="{
                'is-empty':
                  cellValue(row, column) === null ||
                  cellValue(row, column) === undefined,
              }"
            >
              {{ cellText(cellValue(row, column)) }}
            </span>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="total > PAGE_SIZE" class="pagination-row">
        <el-pagination
          v-model:current-page="page"
          :page-size="PAGE_SIZE"
          :total="total"
          layout="prev, pager, next"
          background
          small
        />
      </div>
    </template>

    <div v-else class="result-empty">没有匹配的数据</div>
  </div>
</template>

<style scoped>
.result-block {
  margin-top: 14px;
}

.result-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.result-count {
  font-size: 13px;
  color: var(--color-text-secondary);
}

.cell-text {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
  font-variant-numeric: tabular-nums;
}

.cell-text.is-empty {
  color: var(--color-text-muted);
}

.result-table :deep(.el-table__header th) {
  background: var(--color-surface-muted);
  color: var(--color-text-secondary);
  font-weight: 600;
}

.result-table :deep(.el-table__cell) {
  padding: 9px 0;
  font-size: 13px;
}

.result-table :deep(.el-table__header-wrapper) {
  position: sticky;
  top: 0;
  z-index: 2;
}

.pagination-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

.result-empty {
  padding: 30px 16px;
  text-align: center;
  color: var(--color-text-muted);
  font-size: 13px;
  background: var(--color-surface-muted);
  border: 1px dashed var(--color-border-strong);
  border-radius: var(--radius-md);
}
</style>
