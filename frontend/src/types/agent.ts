/** 后端流式事件类型（与后端 StepSchema 对齐，字段缺失由前端防御性归一化） */
export type StepStatus = 'running' | 'success' | 'failed'

export type ClarifyReason = 'too_broad' | 'out_of_scope'

export interface StepEvent {
  node: string
  status: StepStatus
  error: string | null
  flush: boolean
  data: Record<string, unknown>[] | null
  /** 后端本期不发送；字段缺失时视为 null */
  guide_questions?: string[] | null
  /** 后端本期不发送；字段缺失时视为 null */
  reason?: ClarifyReason | null
}

export type ResultRow = Record<string, unknown>

export const STEP_STATUSES: readonly StepStatus[] = ['running', 'success', 'failed']

export function isStepStatus(value: unknown): value is StepStatus {
  return typeof value === 'string' && (STEP_STATUSES as readonly string[]).includes(value)
}

/** 时间线中的一个节点条目 */
export interface StepEntry {
  node: string
  label: string
  status: StepStatus
  /** 同一节点进入新的一轮执行（重试环）时累计 */
  attempts: number
  /** 可安全展示的错误文案；SQL 相关节点只会是通用文案 */
  errorMessage: string | null
}

export type TurnPhase = 'done' | 'clarify' | 'error' | 'aborted'

export interface TurnOutcome {
  phase: TurnPhase
  message: string | null
}

export interface ClarifyInfo {
  reason: ClarifyReason | null
  questions: string[]
}

/** 一次提问对应的一轮运行快照（纯函数归约用） */
export interface TurnSnapshot {
  steps: StepEntry[]
  result: ResultRow[] | null
  clarify: ClarifyInfo | null
  lastEvent: StepEvent | null
  hasResult: boolean
  hasClarify: boolean
}

export interface UserTurn {
  id: string
  role: 'user'
  query: string
}

export interface AssistantTurn {
  id: string
  role: 'assistant'
  query: string
  phase: 'streaming' | TurnPhase
  steps: StepEntry[]
  result: ResultRow[] | null
  clarify: ClarifyInfo | null
  message: string | null
  startedAt: number
  finishedAt: number | null
}

export type ChatTurn = UserTurn | AssistantTurn
