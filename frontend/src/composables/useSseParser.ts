import type { ClarifyReason, StepEvent } from '../types/agent'
import { isStepStatus } from '../types/agent'

/**
 * SSE 分帧纯函数：从缓冲区中取出所有已闭合的帧，返回尚未闭合的尾部。
 * 每个事件仅取 `data:` 行；注释（`:` 开头）与其他字段（event/id/retry）忽略。
 */
const FRAME_SEPARATOR = /\r?\n\r?\n/

export function drainFrames(
  buffer: string,
  onEvent: (event: StepEvent) => void,
): string {
  if (!buffer) return ''

  const parts = buffer.split(FRAME_SEPARATOR)
  const remainder = parts.pop() ?? ''

  for (const frame of parts) {
    const event = parseFrame(frame)
    if (event) onEvent(event)
  }

  return remainder
}

function parseFrame(frame: string): StepEvent | null {
  const dataLines: string[] = []

  for (const line of frame.split(/\r?\n/)) {
    if (line.startsWith('data:')) {
      // 按 SSE 规范去掉 "data:" 后的一个可选空格
      dataLines.push(line.slice(5).replace(/^ /, ''))
    }
  }

  if (dataLines.length === 0) return null

  let parsed: unknown
  try {
    parsed = JSON.parse(dataLines.join('\n'))
  } catch {
    warn('忽略无法解析的数据帧')
    return null
  }

  return normalizeStepEvent(parsed)
}

function normalizeStepEvent(value: unknown): StepEvent | null {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    warn('忽略非对象事件')
    return null
  }

  const record = value as Record<string, unknown>
  if (typeof record.node !== 'string' || record.node.trim() === '') {
    warn('忽略缺少 node 的事件')
    return null
  }
  if (!isStepStatus(record.status)) {
    warn(`忽略非法状态的事件: ${record.node}`)
    return null
  }

  return {
    node: record.node,
    status: record.status,
    error: typeof record.error === 'string' ? record.error : null,
    flush: record.flush === true,
    data: normalizeRows(record.data),
    guide_questions: normalizeGuideQuestions(record.guide_questions),
    reason: normalizeReason(record.reason),
  }
}

function normalizeRows(value: unknown): Record<string, unknown>[] | null {
  if (!Array.isArray(value)) return null
  return value.filter(
    (row): row is Record<string, unknown> =>
      typeof row === 'object' && row !== null && !Array.isArray(row),
  )
}

function normalizeGuideQuestions(value: unknown): string[] | null {
  if (!Array.isArray(value)) return null
  const questions = value.filter(
    (item): item is string => typeof item === 'string' && item.trim() !== '',
  )
  return questions.length > 0 ? questions : null
}

function normalizeReason(value: unknown): ClarifyReason | null {
  return value === 'too_broad' || value === 'out_of_scope' ? value : null
}

/** 只输出摘要，不打印事件原文，避免错误信息中夹带的 SQL 片段进入前端日志 */
function warn(message: string): void {
  console.warn(`[SSE] ${message}`)
}
