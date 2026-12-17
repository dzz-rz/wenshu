import { describe, expect, it } from 'vitest'
import { resolveClarifyCopy, resolveGuideQuestions } from '../src/utils/clarify'
import { DEFAULT_GUIDE_QUESTIONS } from '../src/constants/nodes'

describe('resolveClarifyCopy', () => {
  it('too_broad 使用全量数据提示', () => {
    const copy = resolveClarifyCopy('too_broad')

    expect(copy.title).toBe('需要更具体的问题')
    expect(copy.description).toBe(
      '这个问题会返回全量数据。系统只支持聚合分析，请补充统计指标、分析维度、时间范围或筛选条件中的至少一项。',
    )
  })

  it('out_of_scope 使用超出范围提示', () => {
    const copy = resolveClarifyCopy('out_of_scope')

    expect(copy.title).toBe('超出当前数据范围')
    expect(copy.description).toBe(
      '这个问题不在当前业务数据的分析范围内。可以试试下面这些问题：',
    )
  })

  it('无 reason 时使用通用兜底文案', () => {
    const copy = resolveClarifyCopy(null)

    expect(copy.title).toBe('需要补充更多信息')
    expect(copy.description).toContain('暂时无法直接给出结果')
    expect(copy.description).toContain('各省份的 GMV 是多少')
  })
})

describe('resolveGuideQuestions', () => {
  it('建议问题为空时回退到默认示例', () => {
    expect(resolveGuideQuestions([])).toEqual([...DEFAULT_GUIDE_QUESTIONS])
    expect(resolveGuideQuestions(null)).toEqual([...DEFAULT_GUIDE_QUESTIONS])
  })

  it('后端提供建议时优先使用后端建议', () => {
    expect(resolveGuideQuestions(['按地区统计 GMV'])).toEqual(['按地区统计 GMV'])
  })
})
