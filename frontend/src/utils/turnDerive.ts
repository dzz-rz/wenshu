import { NODE_ORDER, RAW_ERROR_NODES, SQL_NODES, nodeLabel } from '../constants/nodes'
import type { KnownNode } from '../constants/nodes'
import type {
  ResultRow,
  StepEntry,
  StepEvent,
  TurnOutcome,
  TurnSnapshot,
} from '../types/agent'

const SQL_ERROR_MESSAGE = '查询生成或执行失败，请调整问题后重试'
const GENERIC_STEP_ERROR = '步骤执行失败，请重试'
const EMPTY_RESULT_ERROR = '未得到查询结果，请重试或调整问题'

/**
 * 只有白名单内的 LLM 节点可以展示原始错误；SQL、数据库、检索节点与未知节点
 * 的错误原文可能夹带 SQL 或连接信息，统一使用通用文案。
 */
export function safeStepError(node: string, error: string | null): string {
  if (!RAW_ERROR_NODES.has(node)) {
    return SQL_NODES.has(node) ? SQL_ERROR_MESSAGE : GENERIC_STEP_ERROR
  }
  const trimmed = error?.trim() ?? ''
  return trimmed === '' ? GENERIC_STEP_ERROR : trimmed
}

export function mergeStep(
  steps: readonly StepEntry[],
  event: StepEvent,
): StepEntry[] {
  const existing = steps.find((step) => step.node === event.node)
  const errorMessage =
    event.status === 'failed' ? safeStepError(event.node, event.error) : null

  if (existing) {
    const attempts =
      event.status === 'running' && existing.status !== 'running'
        ? existing.attempts + 1
        : existing.attempts

    return steps.map((step) =>
      step.node === event.node
        ? { ...step, status: event.status, attempts, errorMessage }
        : step,
    )
  }

  const next: StepEntry = {
    node: event.node,
    label: nodeLabel(event.node),
    status: event.status,
    attempts: 1,
    errorMessage,
  }

  return sortByNodeOrder([...steps, next])
}

function sortByNodeOrder(steps: StepEntry[]): StepEntry[] {
  return [...steps].sort((left, right) => {
    const leftIndex = NODE_ORDER.indexOf(left.node as KnownNode)
    const rightIndex = NODE_ORDER.indexOf(right.node as KnownNode)

    if (leftIndex === -1 && rightIndex === -1) return 0
    if (leftIndex === -1) return 1
    if (rightIndex === -1) return -1
    return leftIndex - rightIndex
  })
}

export function deriveOutcome(
  steps: readonly StepEntry[],
  options: {
    hasResult: boolean
    hasClarify: boolean
    lastEvent: StepEvent | null
    aborted: boolean
  },
): TurnOutcome {
  if (options.aborted) {
    return { phase: 'aborted', message: '已停止生成' }
  }
  if (options.hasResult) {
    return { phase: 'done', message: null }
  }
  if (options.hasClarify) {
    return { phase: 'clarify', message: null }
  }

  // 后端本期不发送 reason / guide_questions：流在意图节点成功后结束即视为澄清
  if (
    options.lastEvent?.node === 'query_intentions' &&
    options.lastEvent.status === 'success'
  ) {
    return { phase: 'clarify', message: null }
  }

  const failed = steps.find((step) => step.status === 'failed')
  if (failed) {
    return { phase: 'error', message: failed.errorMessage ?? GENERIC_STEP_ERROR }
  }

  return { phase: 'error', message: EMPTY_RESULT_ERROR }
}

/** 单条事件的纯归约：更新步骤、结果、澄清与最后事件 */
export function applyStepEvent(
  state: TurnSnapshot,
  event: StepEvent,
): TurnSnapshot {
  const steps = mergeStep(state.steps, event)
  const isResult = event.flush && Array.isArray(event.data)
  const hasClarifySignal =
    event.reason != null || (event.guide_questions?.length ?? 0) > 0
  const clarify =
    hasClarifySignal && !isResult
      ? { reason: event.reason ?? null, questions: event.guide_questions ?? [] }
      : state.clarify

  return {
    steps,
    result: isResult ? (event.data as ResultRow[]) : state.result,
    clarify,
    lastEvent: event,
    hasResult: state.hasResult || isResult,
    hasClarify: state.hasClarify || (hasClarifySignal && !isResult),
  }
}

/** 列名 = 所有行列名的并集；首行顺序优先，后续新列追加 */
export function deriveColumns(rows: readonly ResultRow[]): string[] {
  const columns: string[] = []
  const seen = new Set<string>()

  for (const row of rows) {
    for (const key of Object.keys(row)) {
      if (!seen.has(key)) {
        seen.add(key)
        columns.push(key)
      }
    }
  }

  return columns
}
