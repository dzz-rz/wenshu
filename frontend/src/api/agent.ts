import { drainFrames } from '../composables/useSseParser'
import type { StepEvent } from '../types/agent'
import { ApiError } from './client'

const DEFAULT_BASE_URL = '/api'

function resolveBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL
  const base = typeof configured === 'string' ? configured : DEFAULT_BASE_URL
  return base.replace(/\/+$/, '')
}

/**
 * POST /agent/query 并手动解析 SSE（EventSource 只支持 GET，无法使用）。
 * 后端流不发送 [DONE]，以 EOF 作为结束信号；结束时补解析尾部残留帧。
 */
export async function queryAgentStream(
  query: string,
  onEvent: (event: StepEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch(`${resolveBaseUrl()}/agent/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ query }),
    signal,
  })

  if (!response.ok) {
    throw new ApiError(`HTTP ${response.status}`, response.status)
  }
  if (!response.body) {
    throw new ApiError('当前浏览器不支持流式读取')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      // stream: true 防止多字节中文在分块边界被截断
      buffer += decoder.decode(value, { stream: true })
      buffer = drainFrames(buffer, onEvent)
    }

    buffer += decoder.decode()
    drainFrames(`${buffer}\n\n`, onEvent)
  } finally {
    reader.releaseLock()
  }
}
