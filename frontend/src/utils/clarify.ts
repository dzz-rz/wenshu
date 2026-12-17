import { DEFAULT_GUIDE_QUESTIONS } from '../constants/nodes'
import type { ClarifyReason } from '../types/agent'

export interface ClarifyCopy {
  title: string
  description: string
}

const TOO_BROAD_COPY: ClarifyCopy = {
  title: '需要更具体的问题',
  description:
    '这个问题会返回全量数据。系统只支持聚合分析，请补充统计指标、分析维度、时间范围或筛选条件中的至少一项。',
}

const OUT_OF_SCOPE_COPY: ClarifyCopy = {
  title: '超出当前数据范围',
  description: '这个问题不在当前业务数据的分析范围内。可以试试下面这些问题：',
}

const FALLBACK_COPY: ClarifyCopy = {
  title: '需要补充更多信息',
  description:
    '暂时无法直接给出结果。请补充统计指标、分析维度、时间范围或筛选条件，或换一个分析类问题，例如：各省份的 GMV 是多少？',
}

export function resolveClarifyCopy(
  reason: ClarifyReason | null | undefined,
): ClarifyCopy {
  if (reason === 'too_broad') return TOO_BROAD_COPY
  if (reason === 'out_of_scope') return OUT_OF_SCOPE_COPY
  return FALLBACK_COPY
}

/** 后端建议优先；后端本期不发送建议时回退到默认示例问题 */
export function resolveGuideQuestions(
  questions: readonly string[] | null | undefined,
): string[] {
  return questions && questions.length > 0
    ? [...questions]
    : [...DEFAULT_GUIDE_QUESTIONS]
}
