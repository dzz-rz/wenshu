import type { ResultRow } from '../types/agent'

const BOM = String.fromCharCode(0xfeff)

/** 单元格转 CSV：空值为空串；含逗号/引号/换行时加引号并转义 */
export function escapeCsvCell(value: unknown): string {
  let text: string

  if (value === null || value === undefined) {
    text = ''
  } else if (value instanceof Date) {
    text = value.toISOString()
  } else if (typeof value === 'object') {
    try {
      text = JSON.stringify(value) ?? ''
    } catch {
      text = ''
    }
  } else {
    text = String(value)
  }

  text = neutralizeFormula(text)

  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`
  }
  return text
}

/** 中和 Excel/LibreOffice 公式注入；纯数字字符串（如负数）保持数字格式 */
function neutralizeFormula(text: string): string {
  if (!/^[=+\-@\t\r]/.test(text)) return text
  if (text.startsWith('-') && Number.isFinite(Number(text))) return text
  return `'${text}`
}

/** 生成带 UTF-8 BOM 的 CSV 文本，避免 Excel 中文乱码 */
export function buildCsv(columns: readonly string[], rows: readonly ResultRow[]): string {
  const header = columns.map(escapeCsvCell).join(',')
  const lines = rows.map((row) =>
    columns.map((column) => escapeCsvCell(row[column])).join(','),
  )

  return BOM + [header, ...lines].join('\r\n')
}

/** 文件名：nl2sql-result-YYYYMMDD-HHmmss.csv */
export function csvFileName(date: Date = new Date()): string {
  const pad = (value: number): string => String(value).padStart(2, '0')
  const ymd = `${date.getFullYear()}${pad(date.getMonth() + 1)}${pad(date.getDate())}`
  const hms = `${pad(date.getHours())}${pad(date.getMinutes())}${pad(date.getSeconds())}`

  return `nl2sql-result-${ymd}-${hms}.csv`
}
