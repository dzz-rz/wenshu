import { describe, expect, it } from 'vitest'
import { buildCsv, csvFileName, escapeCsvCell } from '../src/utils/csv'

describe('escapeCsvCell', () => {
  it('包含逗号、引号、换行的值加引号并转义引号', () => {
    expect(escapeCsvCell('a,b')).toBe('"a,b"')
    expect(escapeCsvCell('a"b')).toBe('"a""b"')
    expect(escapeCsvCell('a\nb')).toBe('"a\nb"')
  })

  it('空值输出空单元格', () => {
    expect(escapeCsvCell(null)).toBe('')
    expect(escapeCsvCell(undefined)).toBe('')
  })

  it('数值 0 保留', () => {
    expect(escapeCsvCell(0)).toBe('0')
  })

  it('对象序列化为 JSON', () => {
    expect(escapeCsvCell({ a: 1 })).toBe('"{""a"":1}"')
  })

  it('公式起始的文本被中和，避免 CSV 注入', () => {
    expect(escapeCsvCell('=SUM(A1)')).toBe("'=SUM(A1)")
    expect(escapeCsvCell('+1+1')).toBe("'+1+1")
    expect(escapeCsvCell('@cmd')).toBe("'@cmd")
    expect(escapeCsvCell('\tscript')).toBe("'\tscript")
  })

  it('普通负数字符串保持数字格式', () => {
    expect(escapeCsvCell('-123.45')).toBe('-123.45')
  })
})

describe('buildCsv', () => {
  it('输出 BOM、表头与 CRLF 行', () => {
    const csv = buildCsv(
      ['region', 'gmv'],
      [
        { region: '华东', gmv: 100 },
        { region: '华南', gmv: 80 },
      ],
    )

    expect(csv).toBe('﻿region,gmv\r\n华东,100\r\n华南,80')
  })

  it('缺失列输出空单元格', () => {
    expect(buildCsv(['a', 'b'], [{ a: 1 }])).toBe('﻿a,b\r\n1,')
  })

  it('没有数据行时只输出表头', () => {
    expect(buildCsv(['a'], [])).toBe('﻿a')
  })
})

describe('csvFileName', () => {
  it('按本地时间生成文件名', () => {
    expect(csvFileName(new Date(2026, 11, 17, 13, 5, 9))).toBe(
      'nl2sql-result-20261217-130509.csv',
    )
  })
})
