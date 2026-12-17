import { describe, expect, it } from 'vitest'
import { formatCellText, formatDuration } from '../src/utils/format'

describe('formatCellText', () => {
  it('null 与 undefined 显示为短横线', () => {
    expect(formatCellText(null)).toBe('-')
    expect(formatCellText(undefined)).toBe('-')
  })

  it('数值 0 不会被当作空值', () => {
    expect(formatCellText(0)).toBe('0')
    expect(formatCellText(false)).toBe('false')
  })

  it('字符串原样展示（含 ISO 时间）', () => {
    expect(formatCellText('2026-12-17T10:00:00Z')).toBe('2026-12-17T10:00:00Z')
  })

  it('Date 转 ISO 字符串', () => {
    const date = new Date(Date.UTC(2026, 11, 17, 10, 0, 0))
    expect(formatCellText(date)).toBe('2026-12-17T10:00:00.000Z')
  })

  it('对象与数组序列化为 JSON', () => {
    expect(formatCellText({ a: 1 })).toBe('{"a":1}')
    expect(formatCellText([1, 2])).toBe('[1,2]')
  })

  it('无法序列化的对象回退为提示文案', () => {
    const circular: Record<string, unknown> = {}
    circular.self = circular

    expect(formatCellText(circular)).toBe('[无法展示的值]')
  })

  it('BigInt 转为字符串', () => {
    expect(formatCellText(10n)).toBe('10')
  })
})

describe('formatDuration', () => {
  it('毫秒转为一位小数的秒', () => {
    expect(formatDuration(3200)).toBe('3.2s')
  })

  it('0 毫秒也合法', () => {
    expect(formatDuration(0)).toBe('0.0s')
  })
})
