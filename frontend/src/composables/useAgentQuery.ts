import { queryAgentStream } from '../api/agent'
import { describeRequestError, isAbortError } from '../api/client'
import { RAW_ERROR_NODES } from '../constants/nodes'
import type { StepEvent, TurnOutcome, TurnSnapshot } from '../types/agent'
import { applyStepEvent, deriveOutcome } from '../utils/turnDerive'

export interface AgentRunCallbacks {
  onSnapshot: (snapshot: TurnSnapshot) => void
  /** 流结束、中断或请求失败时调用一次 */
  onFinish: (outcome: TurnOutcome) => void
}

/** 一次提问的完整运行：解析事件 → 归约快照 → 得出终态 */
export async function runAgentQuery(
  query: string,
  callbacks: AgentRunCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  let snapshot: TurnSnapshot = {
    steps: [],
    result: null,
    clarify: null,
    lastEvent: null,
    hasResult: false,
    hasClarify: false,
  }

  try {
    await queryAgentStream(
      query,
      (event) => {
        logFailedEvent(event)
        snapshot = applyStepEvent(snapshot, event)
        callbacks.onSnapshot(snapshot)
      },
      signal,
    )

    callbacks.onFinish(
      deriveOutcome(snapshot.steps, {
        hasResult: snapshot.hasResult,
        hasClarify: snapshot.hasClarify,
        lastEvent: snapshot.lastEvent,
        aborted: false,
      }),
    )
  } catch (error) {
    if (isAbortError(error)) {
      callbacks.onFinish({ phase: 'aborted', message: '已停止生成' })
      return
    }
    callbacks.onFinish({
      phase: 'error',
      message: describeRequestError(error),
    })
  }
}

/**
 * 仅 LLM 节点记录错误原文便于排查；SQL、数据库、检索节点的错误可能夹带
 * SQL 或连接信息，只记录节点名，不输出原文。
 */
function logFailedEvent(event: StepEvent): void {
  if (event.status !== 'failed') return

  if (RAW_ERROR_NODES.has(event.node)) {
    console.error(`[agent] ${event.node} failed: ${event.error ?? ''}`)
    return
  }
  console.error(`[agent] ${event.node} failed（原始错误可能含数据库/SQL 信息，已省略）`)
}
