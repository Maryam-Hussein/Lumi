import { getCurrentScope, onScopeDispose, readonly, ref } from 'vue'

export type Activity = {
  activity_id: number
  activity_code: string
  title: string
  activity_nature: string
  default_pace: string
  options: Record<string, unknown>
}

export type Character = {
  character_id: number
  character_code: string
  display_name: string
  xr_model_key: string
  voice_key: string
  palette_key: string
}

export type CatalogInitPayload = {
  activities: Activity[]
  characters: Character[]
}

export type ChildProfilePayload = {
  found: boolean
  band_uid?: string
  profile?: Record<string, unknown>
}

export type PageResolvedPayload = {
  found: boolean
  qr_payload?: string
  page?: Record<string, unknown>
}

export type ServerMessage =
  | { type: 'CATALOG_INIT'; payload: CatalogInitPayload }
  | { type: 'CHILD_PROFILE'; payload: ChildProfilePayload }
  | { type: 'PAGE_RESOLVED'; payload: PageResolvedPayload }
  | { type: 'PONG'; payload?: unknown }
  | { type: 'ERROR'; error: string }
  | { type: string; payload?: unknown; error?: string }

export type ClientMessage =
  | { type: 'SELECT_BAND'; payload: { band_uid: string } }
  | { type: 'SCAN_QR'; payload: { qr_payload: string } }
  | { type: 'PING'; payload?: { sent_at: number } }

export type LumiSocketOptions = {
  url?: string
  reconnect?: boolean
  reconnectDelayMs?: number
  maxReconnectDelayMs?: number
  autoConnect?: boolean
}

const DEFAULT_URL = 'ws://localhost:8765'

/** Vue client for Lumi's local catalog and page-resolution WebSocket protocol. */
export function useLumiSocket(options: LumiSocketOptions = {}) {
  const url = options.url ?? DEFAULT_URL
  const shouldReconnect = options.reconnect ?? true
  const baseDelay = options.reconnectDelayMs ?? 500
  const maxDelay = options.maxReconnectDelayMs ?? 10_000

  const connected = ref(false)
  const connecting = ref(false)
  const catalog = ref<CatalogInitPayload | null>(null)
  const childProfile = ref<ChildProfilePayload | null>(null)
  const resolvedPage = ref<PageResolvedPayload | null>(null)
  const lastPongAt = ref<number | null>(null)
  const error = ref<string | null>(null)

  let socket: WebSocket | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let reconnectAttempt = 0
  let disposed = false
  let explicitlyClosed = false

  function clearReconnectTimer() {
    if (reconnectTimer !== null) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
  }

  function scheduleReconnect() {
    if (!shouldReconnect || explicitlyClosed || disposed || reconnectTimer !== null) return
    const delay = Math.min(baseDelay * 2 ** reconnectAttempt, maxDelay)
    reconnectAttempt += 1
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null
      connect()
    }, delay)
  }

  function handleMessage(data: unknown) {
    let message: ServerMessage
    try {
      message = JSON.parse(String(data)) as ServerMessage
    } catch {
      error.value = 'Received invalid JSON from Lumi backend.'
      return
    }

    switch (message.type) {
      case 'CATALOG_INIT':
        catalog.value = message.payload as CatalogInitPayload
        break
      case 'CHILD_PROFILE':
        childProfile.value = message.payload as ChildProfilePayload
        break
      case 'PAGE_RESOLVED':
        resolvedPage.value = message.payload as PageResolvedPayload
        break
      case 'PONG':
        lastPongAt.value = Date.now()
        break
      case 'ERROR':
        error.value = message.error ?? 'Lumi backend returned an error.'
        break
    }
  }

  function connect() {
    if (disposed || socket?.readyState === WebSocket.OPEN || socket?.readyState === WebSocket.CONNECTING) return
    explicitlyClosed = false
    clearReconnectTimer()
    error.value = null
    connecting.value = true

    let current: WebSocket
    try {
      current = new WebSocket(url)
    } catch (cause) {
      connecting.value = false
      error.value = cause instanceof Error ? cause.message : 'Could not open Lumi WebSocket.'
      scheduleReconnect()
      return
    }
    socket = current

    current.onopen = () => {
      if (socket !== current) return
      connected.value = true
      connecting.value = false
      reconnectAttempt = 0
      error.value = null
    }
    current.onmessage = (event: MessageEvent<unknown>) => {
      if (socket === current) handleMessage(event.data)
    }
    current.onerror = () => {
      if (socket === current) error.value = 'Lumi WebSocket connection error.'
    }
    current.onclose = () => {
      if (socket !== current) return
      socket = null
      connected.value = false
      connecting.value = false
      scheduleReconnect()
    }
  }

  function disconnect() {
    explicitlyClosed = true
    clearReconnectTimer()
    const current = socket
    socket = null
    connected.value = false
    connecting.value = false
    if (current && current.readyState < WebSocket.CLOSING) current.close(1000, 'Client teardown')
  }

  function send(message: ClientMessage): boolean {
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      error.value = 'Lumi WebSocket is not connected.'
      return false
    }
    socket.send(JSON.stringify(message))
    return true
  }

  function selectBand(bandUid: string): boolean {
    if (!bandUid.trim()) return false
    return send({ type: 'SELECT_BAND', payload: { band_uid: bandUid.trim() } })
  }

  function scanQr(qrPayload: string): boolean {
    if (!qrPayload.trim()) return false
    return send({ type: 'SCAN_QR', payload: { qr_payload: qrPayload.trim() } })
  }

  function ping(): boolean {
    return send({ type: 'PING', payload: { sent_at: Date.now() } })
  }

  function teardown() {
    disposed = true
    disconnect()
  }

  if (options.autoConnect ?? true) connect()
  if (getCurrentScope()) onScopeDispose(teardown)

  return {
    connected: readonly(connected),
    connecting: readonly(connecting),
    catalog: readonly(catalog),
    childProfile: readonly(childProfile),
    resolvedPage: readonly(resolvedPage),
    lastPongAt: readonly(lastPongAt),
    error: readonly(error),
    connect,
    disconnect,
    selectBand,
    scanQr,
    ping,
    teardown,
  }
}
