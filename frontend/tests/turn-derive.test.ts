import { describe, expect, it } from 'vitest'
import {
  applyStepEvent,
  deriveColumns,
  deriveOutcome,
  mergeStep,
  safeStepError,
} from '../src/utils/turnDerive'
import type { StepEvent, StepStatus, TurnSnapshot } from '../src/types/agent'

function makeEvent(
  node: string,
  status: StepStatus,
  overrides: Partial<StepEvent> = {},
): StepEvent {
  return {
    node,
    status,
    error: null,
    flush: false,
    data: null,
    guide_questions: null,
    reason: null,
    ...overrides,
  }
}

describe('mergeStep', () => {
  it('新节点按固定顺序插入，而不是按到达顺序', () => {
    let steps = mergeStep([], makeEvent('qdrant_metrics_search', 'running'))
    steps = mergeStep(steps, makeEvent('qdrant_columns_search', 'running'))

    expect(steps.map((s) => s.node)).toEqual([
      'qdrant_columns_search',
      'qdrant_metrics_search',
    ])
  })

  it('重复节点原位更新状态', () => {
    let steps = mergeStep([], makeEvent('execute_sql', 'running'))
    steps = mergeStep(steps, makeEvent('execute_sql', 'success', { flush: true }))

    expect(steps).toHaveLength(1)
    expect(steps[0]?.status).toBe('success')
  })

  it('节点再次进入 running 时累计尝试次数', () => {
    let steps = mergeStep([], makeEvent('validate_sql', 'running'))
    steps = mergeStep(steps, makeEvent('validate_sql', 'failed', { error: 'bad' }))
    steps = mergeStep(steps, makeEvent('validate_sql', 'running'))

    expect(steps[0]?.attempts).toBe(2)
  })

  it('同一轮内的 success 不增加尝试次数', () => {
    let steps = mergeStep([], makeEvent('validate_sql', 'running'))
    steps = mergeStep(steps, makeEvent('validate_sql', 'success'))

    expect(steps[0]?.attempts).toBe(1)
  })

  it('未知节点追加在已知节点之后', () => {
    let steps = mergeStep([], makeEvent('execute_sql', 'running'))
    steps = mergeStep(steps, makeEvent('custom_node', 'running'))

    expect(steps.map((s) => s.node)).toEqual(['execute_sql', 'custom_node'])
  })

  it('保留中文标签', () => {
    const steps = mergeStep([], makeEvent('query_intentions', 'running'))
    expect(steps[0]?.label).toBe('理解问题')
  })
})

describe('safeStepError', () => {
  it('SQL 相关节点只给出通用文案', () => {
    expect(safeStepError('execute_sql', 'SQL syntax error near select * from orders')).toBe(
      '查询生成或执行失败，请调整问题后重试',
    )
  })

  it('数据库/检索相关节点只给出通用文案', () => {
    expect(safeStepError('merge_infos', '[SQL: SELECT * FROM meta]')).toBe(
      '步骤执行失败，请重试',
    )
    expect(safeStepError('add_extra_context', 'Access denied for user')).toBe(
      '步骤执行失败，请重试',
    )
    expect(safeStepError('qdrant_columns_search', '向量库连接超时')).toBe(
      '步骤执行失败，请重试',
    )
    expect(safeStepError('es_fultext_search', 'ES 连接失败')).toBe(
      '步骤执行失败，请重试',
    )
  })

  it('未知节点按敏感节点处理', () => {
    expect(safeStepError('custom_node', 'select * from orders')).toBe(
      '步骤执行失败，请重试',
    )
  })

  it('仅 LLM 节点展示原始错误', () => {
    expect(safeStepError('keywords_injest', '关键词提取失败')).toBe('关键词提取失败')
  })

  it('空错误回退为通用文案', () => {
    expect(safeStepError('keywords_injest', '')).toBe('步骤执行失败，请重试')
  })
})

describe('deriveOutcome', () => {
  const intentionSuccess = makeEvent('query_intentions', 'success')

  it('已停止优先于其他终态', () => {
    const outcome = deriveOutcome(
      [mergeStep([], intentionSuccess)[0]!],
      { hasResult: true, hasClarify: false, lastEvent: intentionSuccess, aborted: true },
    )
    expect(outcome.phase).toBe('aborted')
    expect(outcome.message).toBe('已停止生成')
  })

  it('有结果时判定为完成', () => {
    const outcome = deriveOutcome(
      [mergeStep([], makeEvent('execute_sql', 'success'))[0]!],
      {
        hasResult: true,
        hasClarify: false,
        lastEvent: makeEvent('execute_sql', 'success', { flush: true }),
        aborted: false,
      },
    )
    expect(outcome).toEqual({ phase: 'done', message: null })
  })

  it('显式澄清事件判定为澄清', () => {
    const outcome = deriveOutcome(
      [mergeStep([], intentionSuccess)[0]!],
      { hasResult: false, hasClarify: true, lastEvent: intentionSuccess, aborted: false },
    )
    expect(outcome.phase).toBe('clarify')
  })

  it('流在意图节点成功后结束，按兜底判定为澄清', () => {
    const outcome = deriveOutcome(
      [mergeStep([], intentionSuccess)[0]!],
      { hasResult: false, hasClarify: false, lastEvent: intentionSuccess, aborted: false },
    )
    expect(outcome.phase).toBe('clarify')
    expect(outcome.message).toBeNull()
  })

  it('失败步骤判定为错误，SQL 节点用通用文案', () => {
    const failure = makeEvent('validate_sql', 'failed', {
      error: 'explain select * from orders failed',
    })
    const outcome = deriveOutcome(
      [mergeStep([], failure)[0]!],
      { hasResult: false, hasClarify: false, lastEvent: failure, aborted: false },
    )
    expect(outcome.phase).toBe('error')
    expect(outcome.message).toBe('查询生成或执行失败，请调整问题后重试')
  })

  it('LLM 节点失败步骤展示原始错误', () => {
    const failure = makeEvent('keywords_injest', 'failed', { error: '关键词提取失败' })
    const outcome = deriveOutcome(
      [mergeStep([], failure)[0]!],
      { hasResult: false, hasClarify: false, lastEvent: failure, aborted: false },
    )
    expect(outcome.message).toBe('关键词提取失败')
  })

  it('数据库/检索节点失败步骤只展示通用文案', () => {
    const failure = makeEvent('qdrant_metrics_search', 'failed', {
      error: '指标召回失败',
    })
    const outcome = deriveOutcome(
      [mergeStep([], failure)[0]!],
      { hasResult: false, hasClarify: false, lastEvent: failure, aborted: false },
    )
    expect(outcome.message).toBe('步骤执行失败，请重试')
  })

  it('无结果无失败时为通用错误', () => {
    const last = makeEvent('add_extra_context', 'success')
    const outcome = deriveOutcome(
      [mergeStep([], last)[0]!],
      { hasResult: false, hasClarify: false, lastEvent: last, aborted: false },
    )
    expect(outcome).toEqual({ phase: 'error', message: '未得到查询结果，请重试或调整问题' })
  })
})

describe('applyStepEvent', () => {
  function emptySnapshot(): TurnSnapshot {
    return {
      steps: [],
      result: null,
      clarify: null,
      lastEvent: null,
      hasResult: false,
      hasClarify: false,
    }
  }

  it('flush 结果事件写入结果并标记 hasResult', () => {
    const event = makeEvent('execute_sql', 'success', {
      flush: true,
      data: [{ gmv: 1 }],
    })
    const snapshot = applyStepEvent(emptySnapshot(), event)

    expect(snapshot.hasResult).toBe(true)
    expect(snapshot.result).toEqual([{ gmv: 1 }])
    expect(snapshot.steps).toHaveLength(1)
  })

  it('非 flush 的 data 不视为结果', () => {
    const snapshot = applyStepEvent(
      emptySnapshot(),
      makeEvent('merge_infos', 'success', { data: [{ a: 1 }] }),
    )

    expect(snapshot.hasResult).toBe(false)
    expect(snapshot.result).toBeNull()
  })

  it('带 reason 与建议问题的事件写入澄清信息', () => {
    const snapshot = applyStepEvent(
      emptySnapshot(),
      makeEvent('query_intentions', 'success', {
        reason: 'too_broad',
        guide_questions: ['按地区统计 GMV'],
      }),
    )

    expect(snapshot.hasClarify).toBe(true)
    expect(snapshot.clarify).toEqual({
      reason: 'too_broad',
      questions: ['按地区统计 GMV'],
    })
  })

  it('只有 guide_questions 也视为澄清', () => {
    const snapshot = applyStepEvent(
      emptySnapshot(),
      makeEvent('query_intentions', 'success', {
        guide_questions: ['按品类统计销量占比'],
      }),
    )

    expect(snapshot.hasClarify).toBe(true)
    expect(snapshot.clarify?.questions).toEqual(['按品类统计销量占比'])
  })

  it('记录最后一条事件', () => {
    const snapshot = applyStepEvent(
      emptySnapshot(),
      makeEvent('qdrant_columns_search', 'running'),
    )

    expect(snapshot.lastEvent?.node).toBe('qdrant_columns_search')
    expect(snapshot.lastEvent?.status).toBe('running')
  })

  it('不修改传入的快照对象', () => {
    const before = emptySnapshot()
    applyStepEvent(before, makeEvent('execute_sql', 'success', { flush: true, data: [] }))

    expect(before.steps).toHaveLength(0)
    expect(before.result).toBeNull()
    expect(before.hasResult).toBe(false)
  })
})

describe('deriveColumns', () => {
  it('取所有行列名的并集，首行优先', () => {
    const columns = deriveColumns([
      { region: '华东', gmv: 100 },
      { region: '华南', gmv: 80, orders: 12 },
    ])
    expect(columns).toEqual(['region', 'gmv', 'orders'])
  })

  it('后续行出现的新列追加在末尾', () => {
    const columns = deriveColumns([{ a: 1 }, { b: 2 }, { a: 3, c: 4 }])
    expect(columns).toEqual(['a', 'b', 'c'])
  })

  it('空结果没有列', () => {
    expect(deriveColumns([])).toEqual([])
  })
})
