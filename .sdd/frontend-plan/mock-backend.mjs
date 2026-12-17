// 仅用于前端联调的 mock SSE 后端（不进入项目依赖）
import http from 'node:http'

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

function step(node, status, extra = {}) {
  return { node, status, error: null, flush: false, data: null, ...extra }
}

function send(res, event) {
  res.write(`data: ${JSON.stringify(event)}\n\n`)
}

const ROWS = Array.from({ length: 25 }, (_, index) => ({
  region_name: ['华东', '华南', '华北', '西南', '东北'][index % 5],
  gmv: String(123456 - index * 1000),
  order_count: 1000 - index,
}))

const SEARCH_STEPS = [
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
]

async function streamNormal(res, pause, rows = ROWS) {
  for (const node of SEARCH_STEPS) {
    send(res, step(node, 'running'))
    await sleep(pause)
    send(res, step(node, 'success'))
    await sleep(pause)
  }
  send(res, step('validate_sql', 'running'))
  await sleep(pause)
  send(res, step('validate_sql', 'success'))
  await sleep(pause)
  send(res, step('execute_sql', 'running'))
  await sleep(pause)
  send(res, step('execute_sql', 'success', { flush: true, data: rows }))
  await sleep(pause)
  res.end()
}

async function streamClarify(res) {
  send(res, step('query_intentions', 'running'))
  await sleep(120)
  send(res, step('query_intentions', 'success'))
  await sleep(100)
  res.end()
}

async function streamError(res) {
  for (const node of ['query_intentions', 'keywords_injest', 'qdrant_columns_search']) {
    send(res, step(node, 'running'))
    await sleep(80)
    send(res, step(node, 'success'))
    await sleep(50)
  }
  send(res, step('qdrant_metrics_search', 'running'))
  await sleep(120)
  send(res, step('qdrant_metrics_search', 'failed', { error: '向量库连接超时' }))
  await sleep(80)
  res.end()
}

async function streamRetry(res, pause) {
  for (const node of SEARCH_STEPS) {
    send(res, step(node, 'running'))
    await sleep(pause)
    send(res, step(node, 'success'))
    await sleep(pause)
  }
  send(res, step('validate_sql', 'running'))
  await sleep(pause)
  send(res, step('validate_sql', 'failed', { error: 'explain select * from orders failed' }))
  await sleep(pause)
  send(res, step('correct_sql', 'running'))
  await sleep(pause)
  send(res, step('correct_sql', 'success'))
  await sleep(pause)
  send(res, step('validate_sql', 'running'))
  await sleep(pause)
  send(res, step('validate_sql', 'success'))
  await sleep(pause)
  send(res, step('execute_sql', 'running'))
  await sleep(pause)
  send(res, step('execute_sql', 'success', { flush: true, data: ROWS }))
  res.end()
}

const server = http.createServer((req, res) => {
  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' })
    res.end('{"status":"ok"}')
    return
  }

  if (req.method !== 'POST' || req.url !== '/agent/query') {
    res.writeHead(404)
    res.end('not found')
    return
  }

  let body = ''
  req.on('data', (chunk) => {
    body += chunk
  })

  req.on('end', async () => {
    let query = ''
    try {
      query = JSON.parse(body).query ?? ''
    } catch {
      query = ''
    }

    if (/断网|连接失败/.test(query)) {
      res.writeHead(500, { 'Content-Type': 'application/json' })
      res.end('{"detail":"mock outage"}')
      return
    }

    res.writeHead(200, {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      Connection: 'keep-alive',
    })

    const boundaryLegal = query.includes('所有省份')
    const isClarify = !boundaryLegal && /全部|所有|导出|全量/.test(query)
    const isError = /错误|超时/.test(query)
    const isRetry = /重试|修正/.test(query)

    if (isClarify) {
      await streamClarify(res)
      return
    }
    if (isError) {
      await streamError(res)
      return
    }
    if (isRetry) {
      await streamRetry(res, 60)
      return
    }

    const pause = /慢/.test(query) ? 600 : 70
    const rows = /空结果|没有数据/.test(query) ? [] : ROWS
    await streamNormal(res, pause, rows)
  })
})

server.listen(8000, '127.0.0.1', () => {
  console.log('mock backend listening on http://127.0.0.1:8000')
})
