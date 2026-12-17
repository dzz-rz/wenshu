import { defineStore } from 'pinia'
import { ref } from 'vue'
import { CONNECTION_ERROR_MESSAGE } from '../api/client'
import { runAgentQuery } from '../composables/useAgentQuery'
import type { AssistantTurn, ChatTurn } from '../types/agent'

export const useChatStore = defineStore('chat', () => {
  const turns = ref<ChatTurn[]>([])
  const isStreaming = ref(false)
  const serviceState = ref<'ready' | 'unreachable'>('ready')

  // AbortController 不放进响应式状态，避免被 devtools 序列化
  let controller: AbortController | null = null
  let sequence = 0

  function nextId(prefix: string): string {
    sequence += 1
    return `${prefix}-${Date.now()}-${sequence}`
  }

  function patchAssistant(index: number, partial: Partial<AssistantTurn>): void {
    const current = turns.value[index]
    if (current?.role !== 'assistant') return
    turns.value[index] = { ...current, ...partial }
  }

  async function send(rawQuery: string): Promise<void> {
    const query = rawQuery.trim()
    if (query === '' || isStreaming.value) return

    turns.value.push({ id: nextId('user'), role: 'user', query })

    const assistant: AssistantTurn = {
      id: nextId('assistant'),
      role: 'assistant',
      query,
      phase: 'streaming',
      steps: [],
      result: null,
      clarify: null,
      message: null,
      startedAt: Date.now(),
      finishedAt: null,
    }
    const index = turns.value.push(assistant) - 1

    isStreaming.value = true
    const runController = new AbortController()
    controller = runController

    try {
      await runAgentQuery(
        query,
        {
          onSnapshot: (snapshot) => {
            patchAssistant(index, {
              steps: snapshot.steps,
              result: snapshot.result,
              clarify: snapshot.clarify,
            })
          },
          onFinish: (outcome) => {
            const current = turns.value[index]
            const clarify =
              current?.role === 'assistant' ? current.clarify : null

            serviceState.value =
              outcome.phase === 'error' &&
              outcome.message === CONNECTION_ERROR_MESSAGE
                ? 'unreachable'
                : 'ready'

            patchAssistant(index, {
              phase: outcome.phase,
              message: outcome.message,
              finishedAt: Date.now(),
              // 兜底澄清：后端未发送 reason/建议时，用空澄清信息触发默认文案
              clarify:
                outcome.phase === 'clarify' && clarify === null
                  ? { reason: null, questions: [] }
                  : clarify,
            })
          },
        },
        runController.signal,
      )
    } finally {
      if (controller === runController) controller = null
      isStreaming.value = false
    }
  }

  function stop(): void {
    controller?.abort()
  }

  return { turns, isStreaming, serviceState, send, stop }
})
