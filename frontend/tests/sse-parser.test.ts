import { describe, expect, it, vi } from 'vitest'
import { drainFrames } from '../src/composables/useSseParser'
import type { StepEvent } from '../src/types/agent'

function makeEvent(overrides: Partial<StepEvent> = {}): StepEvent {
  return {
    node: 'query_intentions',
    status: 'success',
    error: null,
    flush: false,
    data: null,
    guide_questions: null,
    reason: null,
    ...overrides,
  }
}

function dataFrame(payload: unknown, separator = '\n\n'): string {
  return `data: ${typeof payload === 'string' ? payload : JSON.stringify(payload)}${separator}`
}

describe('drainFrames', () => {
  it('解析一个完整事件并回调', () => {
    const onEvent = vi.fn()
    const remaining = drainFrames(dataFrame(makeEvent()), onEvent)

    expect(onEvent).toHaveBeenCalledTimes(1)
    expect(onEvent.mock.calls[0]?.[0]).toMatchObject({
      node: 'query_intentions',
      status: 'success',
    })
    expect(remaining).toBe('')
  })

  it('保留未闭合的尾部帧，不提前解析', () => {
    const onEvent = vi.fn()
    const remaining = drainFrames(
      dataFrame(makeEvent()) + 'data: {"node":"fill',
      onEvent,
    )

    expect(onEvent).toHaveBeenCalledTimes(1)
    expect(remaining).toBe('data: {"node":"fill')
  })

  it('正确处理 CRLF 分隔符', () => {
    const onEvent = vi.fn()
    drainFrames(dataFrame(makeEvent(), '\r\n\r\n'), onEvent)

    expect(onEvent).toHaveBeenCalledTimes(1)
  })

  it('保留中文内容', () => {
    const onEvent = vi.fn()
    const event = makeEvent({ error: '字段匹配失败' })
    drainFrames(dataFrame(event), onEvent)

    expect(onEvent.mock.calls[0]?.[0]?.error).toBe('字段匹配失败')
  })

  it('把多行 data 按换行拼接后解析', () => {
    const onEvent = vi.fn()
    const pretty = JSON.stringify(makeEvent(), null, 2)
    const frame = pretty
      .split('\n')
      .map((line) => `data: ${line}`)
      .join('\n')

    drainFrames(`${frame}\n\n`, onEvent)

    expect(onEvent).toHaveBeenCalledTimes(1)
    expect(onEvent.mock.calls[0]?.[0]?.node).toBe('query_intentions')
  })

  it('忽略注释行与非 data 字段', () => {
    const onEvent = vi.fn()
    drainFrames(`: keep-alive\n\nevent: ping\nid: 1\n${dataFrame(makeEvent())}`, onEvent)

    expect(onEvent).toHaveBeenCalledTimes(1)
  })

  it('坏 JSON 只跳过该帧并继续解析后续帧', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    const onEvent = vi.fn()

    drainFrames(dataFrame('{bad json') + dataFrame(makeEvent()), onEvent)

    expect(onEvent).toHaveBeenCalledTimes(1)
    expect(warn).toHaveBeenCalled()
    warn.mockRestore()
  })

  it('缺失字段归一化为默认值', () => {
    const onEvent = vi.fn()
    drainFrames(dataFrame({ node: 'execute_sql', status: 'success' }), onEvent)

    expect(onEvent.mock.calls[0]?.[0]).toEqual({
      node: 'execute_sql',
      status: 'success',
      error: null,
      flush: false,
      data: null,
      guide_questions: null,
      reason: null,
    })
  })

  it('节点或状态非法的帧被忽略', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    const onEvent = vi.fn()

    drainFrames(
      dataFrame({ node: '', status: 'success' }) +
        dataFrame({ node: 'execute_sql', status: 'weird' }),
      onEvent,
    )

    expect(onEvent).not.toHaveBeenCalled()
    expect(warn).toHaveBeenCalledTimes(2)
    warn.mockRestore()
  })

  it('非对象 JSON 被忽略', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    const onEvent = vi.fn()

    drainFrames(dataFrame('[1,2,3]') + dataFrame('"text"'), onEvent)

    expect(onEvent).not.toHaveBeenCalled()
    expect(warn).toHaveBeenCalledTimes(2)
    warn.mockRestore()
  })

  it('空缓冲区返回空字符串', () => {
    const onEvent = vi.fn()
    expect(drainFrames('', onEvent)).toBe('')
    expect(onEvent).not.toHaveBeenCalled()
  })
})
