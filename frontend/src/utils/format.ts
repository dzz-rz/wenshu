const EMPTY_CELL_TEXT = '-'
const UNSERIALIZABLE_TEXT = '[无法展示的值]'

/** 单元格展示文本：空值显示短横线，对象转 JSON，数字/时间原样 */
export function formatCellText(value: unknown): string {
  if (value === null || value === undefined) return EMPTY_CELL_TEXT
  if (typeof value === 'string') return value
  if (
    typeof value === 'number' ||
    typeof value === 'boolean' ||
    typeof value === 'bigint'
  ) {
    return String(value)
  }
  if (value instanceof Date) return value.toISOString()
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value) ?? UNSERIALIZABLE_TEXT
    } catch {
      return UNSERIALIZABLE_TEXT
    }
  }
  return String(value)
}

/** 耗时展示：毫秒 → 一位小数的秒 */
export function formatDuration(ms: number): string {
  return `${(ms / 1000).toFixed(1)}s`
}
