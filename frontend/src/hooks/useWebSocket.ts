/** Hook WebSocket — reconexão automática + callback de mensagens. */

import { useEffect, useRef, useState } from 'react'

export type WSMessage = { type: string; data: Record<string, unknown> }

export function useWebSocket(onMessage?: (msg: WSMessage) => void) {
  const [connected, setConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const cbRef = useRef(onMessage)
  cbRef.current = onMessage

  useEffect(() => {
    let ws: WebSocket | null = null
    let retryTimer: ReturnType<typeof setTimeout>
    let stopped = false

    const connect = () => {
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${proto}://${location.host}/ws/live`)
      wsRef.current = ws

      ws.onopen = () => setConnected(true)
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data) as WSMessage
          setLastMessage(msg)
          cbRef.current?.(msg)
        } catch {
          /* ignora mensagem inválida */
        }
      }
      ws.onclose = () => {
        setConnected(false)
        if (!stopped) retryTimer = setTimeout(connect, 3000)
      }
      ws.onerror = () => ws?.close()
    }

    connect()
    // heartbeat para manter a conexão
    const ping = setInterval(() => {
      if (ws?.readyState === WebSocket.OPEN) ws.send('ping')
    }, 25000)

    return () => {
      stopped = true
      clearTimeout(retryTimer)
      clearInterval(ping)
      ws?.close()
    }
  }, [])

  return { connected, lastMessage }
}
