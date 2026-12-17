/** 节点顺序：并行节点的到达顺序不固定，时间线按此顺序渲染 */
export const NODE_ORDER = [
  'query_intentions',
  'keywords_injest',
  'qdrant_columns_search',
  'qdrant_metrics_search',
  'es_fultext_search',
  'merge_infos',
  'filter_tables',
  'filter_metrics',
  'add_extra_context',
  'generate_sql',
  'validate_sql',
  'correct_sql',
  'execute_sql',
] as const

export type KnownNode = (typeof NODE_ORDER)[number]

export const NODE_LABELS: Record<KnownNode, string> = {
  query_intentions: '理解问题',
  keywords_injest: '提取关键词',
  qdrant_columns_search: '召回相关字段',
  qdrant_metrics_search: '召回指标',
  es_fultext_search: '召回枚举值',
  merge_infos: '汇总候选信息',
  filter_tables: '筛选数据表',
  filter_metrics: '筛选指标',
  add_extra_context: '补充数据库上下文',
  generate_sql: '生成查询',
  validate_sql: '校验查询',
  correct_sql: '修正查询',
  execute_sql: '执行查询',
}

/** SQL 相关节点：失败时前端只显示通用文案，不展示后端原始错误 */
export const SQL_NODES: ReadonlySet<string> = new Set([
  'generate_sql',
  'validate_sql',
  'correct_sql',
  'execute_sql',
])

/**
 * 错误原文可安全展示的节点：仅调用 LLM，不接触数据库、检索端点或执行 SQL。
 * 其余节点（含未知节点）的错误原文可能夹带 SQL 或连接信息，一律只显示通用文案。
 */
export const RAW_ERROR_NODES: ReadonlySet<string> = new Set([
  'query_intentions',
  'keywords_injest',
  'filter_tables',
  'filter_metrics',
])

/** 澄清卡片兜底时展示的默认示例问题 */
export const DEFAULT_GUIDE_QUESTIONS: readonly string[] = [
  '各省份的 GMV 是多少？',
  '按会员等级统计客单价',
  '各商品品类的销量占比是多少？',
  '按季度统计销售额趋势',
]

export function nodeLabel(node: string): string {
  return (NODE_LABELS as Record<string, string>)[node] ?? node
}
