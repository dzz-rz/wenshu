import { describe, expect, it } from 'vitest'
import {
  ApiError,
  CONNECTION_ERROR_MESSAGE,
  describeRequestError,
  isAbortError,
} from '../src/api/client'

describe('isAbortError', () => {
  it('识别 DOMException AbortError', () => {
    expect(isAbortError(new DOMException('已停止', 'AbortError'))).toBe(true)
  })

  it('普通错误不算中断', () => {
    expect(isAbortError(new Error('network'))).toBe(false)
  })

  it('非对象输入不算中断', () => {
    expect(isAbortError(null)).toBe(false)
    expect(isAbortError('AbortError')).toBe(false)
  })
})

describe('describeRequestError', () => {
  it('HTTP 错误提示后端连接问题', () => {
    expect(describeRequestError(new ApiError('HTTP 500', 500))).toBe(
      CONNECTION_ERROR_MESSAGE,
    )
  })

  it('fetch 网络失败（TypeError）也提示后端连接问题', () => {
    expect(describeRequestError(new TypeError('Failed to fetch'))).toBe(
      CONNECTION_ERROR_MESSAGE,
    )
  })

  it('流读取的 NetworkError 提示后端连接问题', () => {
    expect(describeRequestError(new DOMException('network', 'NetworkError'))).toBe(
      CONNECTION_ERROR_MESSAGE,
    )
  })

  it('浏览器不支持流式读取时保留能力提示，不误报连接失败', () => {
    expect(describeRequestError(new ApiError('当前浏览器不支持流式读取'))).toBe(
      '当前浏览器不支持流式读取',
    )
  })

  it('其他异常使用通用提示', () => {
    expect(describeRequestError(new Error('boom'))).toBe('查询过程中出现异常，请重试')
  })
})
