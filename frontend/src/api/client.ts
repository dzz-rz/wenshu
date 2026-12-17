/** 请求层错误：HTTP 非 2xx、浏览器不支持流式读取等 */
export class ApiError extends Error {
  readonly status: number | null

  constructor(message: string, status: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** 兼容 DOMException 与部分环境抛出带 name 的普通 Error */
export function isAbortError(error: unknown): boolean {
  return (
    typeof error === 'object' &&
    error !== null &&
    'name' in error &&
    (error as { name?: unknown }).name === 'AbortError'
  )
}

export const CONNECTION_ERROR_MESSAGE = '无法连接分析服务，请确认后端已启动'

/**
 * 网络 / HTTP / 流读取中断统一提示后端连接问题；浏览器能力不足保留其原始提示，
 * 其余异常使用通用文案。避免暴露后端细节。
 */
export function describeRequestError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status === null ? error.message : CONNECTION_ERROR_MESSAGE
  }
  if (error instanceof TypeError) return CONNECTION_ERROR_MESSAGE
  if (error instanceof DOMException && error.name === 'NetworkError') {
    return CONNECTION_ERROR_MESSAGE
  }
  return '查询过程中出现异常，请重试'
}
