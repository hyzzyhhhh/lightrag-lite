﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿﻿import { useEffect, useMemo, useRef, useState } from 'react'
import './styles.css'

const API_BASE = '/api'
const GRAPH_CANVAS_WIDTH = 1920
const GRAPH_CANVAS_HEIGHT = 1280
const GRAPH_VIEW_PADDING = 96
const MIN_GRAPH_SCALE = 0.5
const MAX_GRAPH_SCALE = 2.6
const GRAPH_LIST_PAGE_SIZE = 20

function stopWheelScroll(event) {
  event.preventDefault()
}

const tabs = [
  { key: 'config', label: '配置中心' },
  { key: 'documents', label: '文档管理' },
  { key: 'query', label: '查询工作台' },
  { key: 'graph', label: '图谱管理' },
]

const emptyEntityForm = {
  entity_name: '',
  entity_type: '',
  description: '',
  source_id: '',
}

const emptyRelationForm = {
  source_entity: '',
  target_entity: '',
  description: '',
  keywords: '',
  weight: '1',
  source_id: '',
}

const emptyMergeForm = {
  search: '',
  source_entities: [],
  target_entity: '',
  description: '',
  entity_type: '',
  source_id: '',
}

function getRelationId(source, target) {
  return `${source}::${target}`
}

const initialConfigState = {
  meta: null,
  values: {},
  errors: [],
  saving: false,
}

const createPaginationState = (pageSize = 20) => ({
  page: 1,
  pageSize,
  total: 0,
  totalPages: 1,
})

const initialDocumentState = {
  meta: null,
  list: [],
  pagination: createPaginationState(),
  statusCounts: {},
  filters: { status: '', sortField: 'updated_at', sortDirection: 'desc' },
  lookupType: 'doc_id',
  lookupValue: '',
  activeLookupType: '',
  activeLookupValue: '',
  lookupDocs: [],
  lookupPagination: createPaginationState(),
  loading: false,
}

function createDefaultQueryForm(overrides = {}) {
  return {
    mode: 'mix',
    response_type: 'Multiple Paragraphs',
    stream: false,
    enable_rerank: true,
    hl_keywords: '[]',
    ll_keywords: '[]',
    user_prompt: '',
    ...overrides,
  }
}

function createQuerySessionId() {
  return `session-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function createQueryMessageId() {
  return `message-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function buildSessionTitleFromText(text) {
  const normalized = String(text || '').trim().replace(/\s+/g, ' ')
  if (!normalized) return '新会话'
  return normalized.length > 20 ? `${normalized.slice(0, 20)}...` : normalized
}

function normalizeKeywordValue(value) {
  if (Array.isArray(value)) {
    return JSON.stringify(value, null, 2)
  }
  if (typeof value === 'string') {
    return value || '[]'
  }
  return '[]'
}

function normalizeQueryMessage(message = {}) {
  return {
    id: String(message.id || message.messageId || message.message_id || createQueryMessageId()),
    role: message.role === 'assistant' ? 'assistant' : 'user',
    content: String(message.content || ''),
    status: String(message.status || 'done'),
    createdAt: message.createdAt || message.created_at || new Date().toISOString(),
  }
}

function normalizeQuerySession(session = {}, defaults = {}) {
  const sessionId = String(session.id || session.sessionId || session.session_id || createQuerySessionId())
  const formSource = session.form || session.settings || session.query_options || session.queryOptions || session.queryParams || session.params || {}
  const manualTitle = session.manualTitle ?? session.manual_title ?? session.title_manually_set ?? false
  return {
    id: sessionId,
    sessionId,
    title: String(session.title || buildSessionTitleFromText(session.preview || '新会话')),
    manualTitle: Boolean(manualTitle),
    draft: String(session.draft || ''),
    messages: Array.isArray(session.messages) ? session.messages.map((message) => normalizeQueryMessage(message)) : [],
    form: createDefaultQueryForm({
      ...defaults,
      ...formSource,
      hl_keywords: normalizeKeywordValue(formSource.hl_keywords),
      ll_keywords: normalizeKeywordValue(formSource.ll_keywords),
    }),
    createdAt: session.createdAt || session.created_at || new Date().toISOString(),
    updatedAt: session.updatedAt || session.updated_at || new Date().toISOString(),
  }
}

function createQuerySession(formOverrides = {}) {
  return normalizeQuerySession(
    {
      id: createQuerySessionId(),
      title: '新会话',
      manualTitle: false,
      draft: '',
      messages: [],
      form: createDefaultQueryForm(formOverrides),
    },
    formOverrides,
  )
}

function createChatMessage(role, content = '', extra = {}) {
  return normalizeQueryMessage({
    id: createQueryMessageId(),
    role,
    content,
    status: 'done',
    createdAt: new Date().toISOString(),
    ...extra,
  })
}

function getSessionPreview(session) {
  const lastMessage = [...(session?.messages || [])].reverse().find((message) => String(message.content || '').trim())
  if (!lastMessage) return '暂无消息'
  const normalized = String(lastMessage.content).replace(/\s+/g, ' ').trim()
  return normalized.length > 36 ? `${normalized.slice(0, 36)}...` : normalized
}

const initialQueryState = {
  meta: null,
  defaults: createDefaultQueryForm(),
  sessions: [],
  activeSessionId: '',
  loading: false,
  sessionLoading: false,
  sidebarCollapsed: false,
  advancedExpanded: true,
  renamingSessionId: '',
  renamingTitle: '',
  sessionLookupValue: '',
  standaloneDraft: '',
}


const initialWorkspaceState = {
  summary: null,
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })

  let payload = null
  const text = await response.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = { message: text }
    }
  }

  if (!response.ok) {
    const error = new Error(payload?.message || '请求失败')
    error.payload = payload
    throw error
  }

  return payload
}

async function requestQueryResult(payload, { onStart, onChunk, onDone } = {}) {
  const response = await fetch(`${API_BASE}/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  const contentType = response.headers.get('content-type') || ''
  const isStreamResponse = contentType.includes('application/x-ndjson')

  if (!response.ok) {
    const text = await response.text()
    let errorPayload = null
    if (text) {
      try {
        errorPayload = JSON.parse(text)
      } catch {
        errorPayload = { message: text }
      }
    }
    const error = new Error(errorPayload?.message || '请求失败')
    error.payload = errorPayload
    throw error
  }

  if (!isStreamResponse) {
    const text = await response.text()
    if (!text) return null
    try {
      const parsed = JSON.parse(text)
      if (parsed?.status && parsed.status !== 'success') {
        const error = new Error(parsed?.message || '查询失败')
        error.payload = parsed
        throw error
      }
      return parsed
    } catch (error) {
      if (error instanceof Error && 'payload' in error) {
        throw error
      }
      return { message: text }
    }
  }

  if (!response.body) {
    throw new Error('流式响应不可用')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let result = null

  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const rawLine of lines) {
      const line = rawLine.trim()
      if (!line) continue
      const event = JSON.parse(line)

      if (event.event === 'start') {
        result = {
          ...event,
          llmResponse: {
            ...(event.llmResponse || {}),
            content: event.llmResponse?.content || '',
            isStreaming: true,
          },
        }
        onStart?.(result)
        continue
      }

      if (event.event === 'chunk') {
        if (!result) {
          result = {
            status: 'success',
            message: '查询进行中',
            query: payload.query,
            params: payload,
            data: {},
            metadata: {},
            llmResponse: { content: '', isStreaming: true },
          }
          onStart?.(result)
        }
        result = {
          ...result,
          llmResponse: {
            ...(result.llmResponse || {}),
            content: `${result.llmResponse?.content || ''}${event.delta || ''}`,
            isStreaming: true,
          },
        }
        onChunk?.(result, event)
        continue
      }

      if (event.event === 'done') {
        result = {
          ...(result || {}),
          llmResponse: {
            ...((result && result.llmResponse) || {}),
            content: event.content || result?.llmResponse?.content || '',
            isStreaming: false,
          },
        }
        onDone?.(result, event)
      }
    }

    if (done) {
      const tail = buffer.trim()
      if (tail) {
        const event = JSON.parse(tail)
        if (event.event === 'done') {
          result = {
            ...(result || {}),
            llmResponse: {
              ...((result && result.llmResponse) || {}),
              content: event.content || result?.llmResponse?.content || '',
              isStreaming: false,
            },
          }
          onDone?.(result, event)
        }
      }
      break
    }
  }

  return result
}

function buildSessionCollection(payload) {
  if (Array.isArray(payload)) return payload
  if (Array.isArray(payload?.items)) return payload.items
  if (Array.isArray(payload?.sessions)) return payload.sessions
  if (Array.isArray(payload?.data)) return payload.data
  return []
}

async function requestQuerySessions(path = '/query/sessions') {
  const payload = await requestJson(path)
  return buildSessionCollection(payload)
}

async function createRemoteQuerySession(defaults) {
  const payload = await requestJson('/query/sessions', {
    method: 'POST',
    body: JSON.stringify({ form: defaults }),
  })
  return normalizeQuerySession(payload?.session || payload, defaults)
}

async function loadRemoteQuerySession(sessionId, defaults) {
  const payload = await requestJson(`/query/sessions/${encodeURIComponent(sessionId)}`)
  return normalizeQuerySession(payload?.session || payload, defaults)
}

async function renameRemoteQuerySession(sessionId, title, defaults) {
  const payload = await requestJson(`/query/sessions/${encodeURIComponent(sessionId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  })
  return normalizeQuerySession(payload?.session || payload, defaults)
}

async function deleteRemoteQuerySession(sessionId) {
  return requestJson(`/query/sessions/${encodeURIComponent(sessionId)}`, { method: 'DELETE' })
}

function formatCountMap(map) {
  return Object.entries(map || {})
    .sort((a, b) => b[1] - a[1])
    .map(([key, value]) => `${key} (${value})`)
    .join('、')
}

function formatDateTime(value) {
  if (!value) return '-'

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)

  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).format(date)
}

function truncateGraphLabel(label, limit = 9) {
  const normalized = String(label || '')
  return normalized.length > limit ? `${normalized.slice(0, limit)}…` : normalized
}

function createGraphLayout(nodes, edges) {
  if (!nodes.length) {
    return []
  }

  const centerX = GRAPH_CANVAS_WIDTH / 2
  const centerY = GRAPH_CANVAS_HEIGHT / 2
  const nodeMap = new Map(nodes.map((node) => [node.entityName, node]))
  const adjacency = new Map(nodes.map((node) => [node.entityName, []]))
  const connectedCount = new Map(nodes.map((node) => [node.entityName, 0]))

  function normalizeAngle(angle) {
    let nextAngle = angle
    while (nextAngle <= -Math.PI) nextAngle += Math.PI * 2
    while (nextAngle > Math.PI) nextAngle -= Math.PI * 2
    return nextAngle
  }

  function getCircularMean(angles, fallback = -Math.PI / 2) {
    if (!angles.length) {
      return fallback
    }

    const vector = angles.reduce(
      (current, angle) => ({
        x: current.x + Math.cos(angle),
        y: current.y + Math.sin(angle),
      }),
      { x: 0, y: 0 },
    )

    if (!vector.x && !vector.y) {
      return fallback
    }

    return Math.atan2(vector.y, vector.x)
  }

  function compareNodeNames(left, right) {
    return String(left).localeCompare(String(right), 'zh-CN')
  }

  edges.forEach((edge) => {
    if (!nodeMap.has(edge.source) || !nodeMap.has(edge.target) || edge.source === edge.target) {
      return
    }

    const weight = Number(edge.weight || 1)
    adjacency.get(edge.source).push({ name: edge.target, weight })
    adjacency.get(edge.target).push({ name: edge.source, weight })
    connectedCount.set(edge.source, (connectedCount.get(edge.source) || 0) + 1)
    connectedCount.set(edge.target, (connectedCount.get(edge.target) || 0) + 1)
  })

  const orderedNames = nodes
    .map((node) => node.entityName)
    .sort((left, right) => {
      const leftNode = nodeMap.get(left)
      const rightNode = nodeMap.get(right)
      const countDiff = (connectedCount.get(right) || 0) - (connectedCount.get(left) || 0)
      if (countDiff) return countDiff
      const degreeDiff = Number(rightNode?.degree || 0) - Number(leftNode?.degree || 0)
      if (degreeDiff) return degreeDiff
      return compareNodeNames(left, right)
    })

  const components = []
  const visited = new Set()

  orderedNames.forEach((startName) => {
    if (visited.has(startName)) {
      return
    }

    const stack = [startName]
    const names = []
    let totalConnections = 0

    visited.add(startName)
    while (stack.length) {
      const currentName = stack.pop()
      names.push(currentName)
      const neighbors = adjacency.get(currentName) || []
      totalConnections += neighbors.length
      neighbors.forEach((neighbor) => {
        if (!visited.has(neighbor.name)) {
          visited.add(neighbor.name)
          stack.push(neighbor.name)
        }
      })
    }

    names.sort((left, right) => {
      const countDiff = (connectedCount.get(right) || 0) - (connectedCount.get(left) || 0)
      if (countDiff) return countDiff
      const degreeDiff = Number(nodeMap.get(right)?.degree || 0) - Number(nodeMap.get(left)?.degree || 0)
      if (degreeDiff) return degreeDiff
      return compareNodeNames(left, right)
    })

    components.push({ names, totalConnections })
  })

  components.sort((left, right) => {
    const sizeDiff = right.names.length - left.names.length
    if (sizeDiff) return sizeDiff
    const connectionDiff = right.totalConnections - left.totalConnections
    if (connectionDiff) return connectionDiff
    return compareNodeNames(left.names[0], right.names[0])
  })

  const componentCenters = components.map((component, index) => {
    if (index === 0) {
      return { x: centerX, y: centerY }
    }

    const orbitIndex = index - 1
    let orbitRing = 1
    let orbitSlot = orbitIndex
    let orbitCapacity = 6

    while (orbitSlot >= orbitCapacity) {
      orbitSlot -= orbitCapacity
      orbitRing += 1
      orbitCapacity = orbitRing * 6
    }

    const angleOffset = orbitRing % 2 === 0 ? Math.PI / orbitCapacity : 0
    const angle = (Math.PI * 2 * orbitSlot) / orbitCapacity - Math.PI / 2 + angleOffset
    const componentSpreadX = Math.min(360, 140 + Math.max(0, component.names.length - 4) * 20)
    const componentSpreadY = Math.min(280, 110 + Math.max(0, component.names.length - 4) * 18)
    const componentEdgeReserveX = 120
    const componentEdgeReserveY = 96
    const maxRadiusX = Math.max(220, GRAPH_CANVAS_WIDTH / 2 - GRAPH_VIEW_PADDING - componentSpreadX - componentEdgeReserveX)
    const maxRadiusY = Math.max(180, GRAPH_CANVAS_HEIGHT / 2 - GRAPH_VIEW_PADDING - componentSpreadY - componentEdgeReserveY)
    const radiusX = Math.min(maxRadiusX, 240 + (orbitRing - 1) * 220 + componentSpreadX * 0.24)
    const radiusY = Math.min(maxRadiusY, 180 + (orbitRing - 1) * 170 + componentSpreadY * 0.26)

    return {
      x: centerX + radiusX * Math.cos(angle),
      y: centerY + radiusY * Math.sin(angle),
    }
  })

  const positionedNodes = []

  function getPreferredAngle(name, clusterCenter, positions, fallbackIndex, total) {
    const placedNeighborAngles = (adjacency.get(name) || [])
      .filter((neighbor) => positions.has(neighbor.name))
      .sort((left, right) => right.weight - left.weight)
      .map((neighbor) => {
        const position = positions.get(neighbor.name)
        return Math.atan2(position.y - clusterCenter.y, position.x - clusterCenter.x)
      })

    if (placedNeighborAngles.length) {
      return getCircularMean(placedNeighborAngles)
    }

    return -Math.PI / 2 + ((Math.PI * 2 * fallbackIndex) / Math.max(1, total))
  }

  function nudgePositionInsideBounds(position, size, center) {
    const paddingX = GRAPH_VIEW_PADDING + size + 18
    const paddingY = GRAPH_VIEW_PADDING + size + 18
    const boundedX = Math.max(paddingX, Math.min(GRAPH_CANVAS_WIDTH - paddingX, position.x))
    const boundedY = Math.max(paddingY, Math.min(GRAPH_CANVAS_HEIGHT - paddingY, position.y))
    const edgeDistanceX = Math.min(boundedX - paddingX, GRAPH_CANVAS_WIDTH - paddingX - boundedX)
    const edgeDistanceY = Math.min(boundedY - paddingY, GRAPH_CANVAS_HEIGHT - paddingY - boundedY)
    const needsInset = edgeDistanceX < 28 || edgeDistanceY < 28

    if (!needsInset) {
      return { ...position, x: boundedX, y: boundedY }
    }

    const pullStrength = edgeDistanceX < 28 || edgeDistanceY < 28 ? 0.22 : 0
    return {
      ...position,
      x: boundedX + (center.x - boundedX) * pullStrength,
      y: boundedY + (center.y - boundedY) * pullStrength,
    }
  }

  function resolveNodeCollisions(positionEntries, clusterCenter) {
    if (positionEntries.length <= 1) {
      return positionEntries
    }

    const adjustedEntries = positionEntries.map((entry) => ({
      ...entry,
      x: entry.x,
      y: entry.y,
    }))

    for (let pass = 0; pass < 8; pass += 1) {
      for (let i = 0; i < adjustedEntries.length; i += 1) {
        for (let j = i + 1; j < adjustedEntries.length; j += 1) {
          const left = adjustedEntries[i]
          const right = adjustedEntries[j]
          const deltaX = right.x - left.x
          const deltaY = right.y - left.y
          const distance = Math.hypot(deltaX, deltaY) || 1
          const minimumDistance = left.size + right.size + 46

          if (distance >= minimumDistance) {
            continue
          }

          const overlap = (minimumDistance - distance) / 2
          const normalX = deltaX / distance
          const normalY = deltaY / distance
          left.x -= normalX * overlap
          left.y -= normalY * overlap
          right.x += normalX * overlap
          right.y += normalY * overlap
        }
      }

      adjustedEntries.forEach((entry) => {
        const insetPosition = nudgePositionInsideBounds(entry, entry.size, clusterCenter)
        entry.x = insetPosition.x
        entry.y = insetPosition.y
      })
    }

    return adjustedEntries.map((entry) => ({
      ...entry,
      angle: Math.atan2(entry.y - clusterCenter.y, entry.x - clusterCenter.x),
    }))
  }

  components.forEach((component, componentId) => {
    const names = component.names
    const nameSet = new Set(names)
    const clusterCenter = componentCenters[componentId]
    const rootName = names[0]
    const positions = new Map([[rootName, { x: clusterCenter.x, y: clusterCenter.y, angle: -Math.PI / 2, layer: 0 }]])
    const levels = new Map([[rootName, 0]])
    const queue = [rootName]

    while (queue.length) {
      const currentName = queue.shift()
      const currentLevel = levels.get(currentName) || 0
      const neighbors = (adjacency.get(currentName) || [])
        .filter((neighbor) => nameSet.has(neighbor.name))
        .sort((left, right) => {
          const weightDiff = right.weight - left.weight
          if (weightDiff) return weightDiff
          const degreeDiff = (connectedCount.get(right.name) || 0) - (connectedCount.get(left.name) || 0)
          if (degreeDiff) return degreeDiff
          return compareNodeNames(left.name, right.name)
        })

      neighbors.forEach((neighbor) => {
        if (!levels.has(neighbor.name)) {
          levels.set(neighbor.name, currentLevel + 1)
          queue.push(neighbor.name)
        }
      })
    }

    names.forEach((name) => {
      if (!levels.has(name)) {
        levels.set(name, 1)
      }
    })

    const layers = new Map()
    names.forEach((name) => {
      const layer = levels.get(name) || 0
      if (!layers.has(layer)) {
        layers.set(layer, [])
      }
      layers.get(layer).push(name)
    })

    const maxLayer = Math.max(...layers.keys())
    const maxRadiusX = Math.max(
      componentId === 0 ? 330 : 238,
      Math.min(clusterCenter.x - GRAPH_VIEW_PADDING, GRAPH_CANVAS_WIDTH - GRAPH_VIEW_PADDING - clusterCenter.x),
    )
    const maxRadiusY = Math.max(
      componentId === 0 ? 272 : 208,
      Math.min(clusterCenter.y - GRAPH_VIEW_PADDING, GRAPH_CANVAS_HEIGHT - GRAPH_VIEW_PADDING - clusterCenter.y),
    )
    const maxComponentRadius = Math.max(componentId === 0 ? 288 : 222, Math.min(maxRadiusX, maxRadiusY))
    const baseRadius = componentId === 0 ? 214 : 178
    const preferredLayerGap = componentId === 0 ? 176 : 148
    const minimumLayerGap = componentId === 0 ? 148 : 126
    const layerGap =
      maxLayer <= 1
        ? preferredLayerGap
        : Math.max(minimumLayerGap, Math.min(preferredLayerGap, (maxComponentRadius - baseRadius) / maxLayer))

    for (let layer = 1; layer <= maxLayer; layer += 1) {
      const layerNames = layers.get(layer) || []
      if (!layerNames.length) {
        continue
      }

      let orderedLayer = layerNames.map((name, index) => ({
        name,
        preferredAngle: getPreferredAngle(name, clusterCenter, positions, index, layerNames.length),
      }))

      const densityBoost = Math.max(0, layerNames.length - 4) * (componentId === 0 ? 34 : 30)
      const minimumArcSpacing = componentId === 0 ? 184 : 164
      const minimumRadius = layerNames.length <= 1 ? 0 : (layerNames.length * minimumArcSpacing) / (Math.PI * 2)
      const idealRadius = baseRadius + (layer - 1) * layerGap + densityBoost
      const outerReserve = Math.max(0, maxLayer - layer) * (componentId === 0 ? 24 : 20)
      const radiusCap = Math.max(baseRadius, maxComponentRadius - outerReserve)
      const radius = Math.min(radiusCap, Math.max(minimumRadius, idealRadius))

      for (let pass = 0; pass < 2; pass += 1) {
        orderedLayer = orderedLayer
          .sort((left, right) => {
            const angleDiff = left.preferredAngle - right.preferredAngle
            if (angleDiff) return angleDiff
            return compareNodeNames(left.name, right.name)
          })
          .map((item, index) => ({ ...item, index }))

        const rotation = getCircularMean(orderedLayer.map((item) => item.preferredAngle))
        const count = orderedLayer.length
        const step = count <= 1 ? 0 : (Math.PI * 2) / count

        orderedLayer.forEach((item) => {
          const offset = count <= 1 ? 0 : item.index - (count - 1) / 2
          const angle = normalizeAngle(rotation + offset * step)
          positions.set(item.name, {
            x: clusterCenter.x + radius * Math.cos(angle),
            y: clusterCenter.y + radius * Math.sin(angle),
            angle,
            layer,
          })
        })

        orderedLayer = orderedLayer.map((item) => ({
          ...item,
          preferredAngle: getPreferredAngle(item.name, clusterCenter, positions, item.index, count),
        }))
      }
    }

    const componentNodes = names.map((name) => {
      const node = nodeMap.get(name)
      const position = positions.get(name) || { x: clusterCenter.x, y: clusterCenter.y, angle: -Math.PI / 2, layer: 0 }
      const degree = Number(node?.degree || connectedCount.get(name) || 0)
      const connected = connectedCount.get(name) || 0
      const baseSize = position.layer === 0 ? 22 : 18
      const maxSize = position.layer === 0 ? 34 : 28
      const size = Math.max(baseSize, Math.min(maxSize, baseSize + degree * 1.1))

      return {
        ...node,
        x: position.x,
        y: position.y,
        size,
        connected,
        angle: position.angle,
        layer: position.layer,
        componentId,
      }
    })

    const adjustedComponentNodes = resolveNodeCollisions(componentNodes, clusterCenter)
    positionedNodes.push(
      ...adjustedComponentNodes.map((node) => ({
        ...node,
        x: node.x,
        y: node.y,
      })),
    )
  })

  return positionedNodes.sort((left, right) => {
    const componentDiff = left.componentId - right.componentId
    if (componentDiff) return componentDiff
    const layerDiff = left.layer - right.layer
    if (layerDiff) return layerDiff
    return left.angle - right.angle
  })
}
function StatCard({ label, value, hint }) {
  return (
    <div className="stat-card">
      <span className="stat-label">{label}</span>
      <strong className="stat-value">{value}</strong>
      {hint ? <span className="stat-hint">{hint}</span> : null}
    </div>
  )
}

function MessageBar({ status, error }) {
  if (!status && !error) {
    return null
  }

  return <div className={`message-bar ${error ? 'message-bar-error' : 'message-bar-success'}`}>{error || status}</div>
}

function FieldEditor({ field, value, onChange }) {
  const fieldValue = value ?? ''

  if (field.type === 'bool') {
    return (
      <label className="field-editor checkbox-field">
        <span>{field.label}</span>
        <input type="checkbox" checked={Boolean(fieldValue)} onChange={(event) => onChange(event.target.checked)} />
      </label>
    )
  }

  if (field.type === 'enum') {
    return (
      <label className="field-editor">
        <span>{field.label}</span>
        <select className="text-input" value={fieldValue} onChange={(event) => onChange(event.target.value)}>
          {(field.options || []).map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </label>
    )
  }

  if (field.type === 'json') {
    return (
      <label className="field-editor full-width">
        <span>{field.label}</span>
        <textarea
          className="text-area"
          rows={field.rows || 4}
          value={typeof fieldValue === 'string' ? fieldValue : JSON.stringify(fieldValue ?? '', null, 2)}
          onChange={(event) => onChange(event.target.value)}
        />
      </label>
    )
  }

  const inputType = field.type === 'int' || field.type === 'float' ? 'number' : field.input === 'password' ? 'password' : 'text'

  return (
    <label className="field-editor">
      <span>{field.label}</span>
      <input
        className="text-input"
        type={inputType}
        value={fieldValue}
        min={field.min}
        step={field.type === 'float' ? '0.01' : undefined}
        onChange={(event) => onChange(event.target.value)}
        placeholder={field.placeholder || ''}
      />
    </label>
  )
}

function CopyableCellText({ value, label, onCopy }) {
  const text = value ? String(value) : ''

  if (!text) {
    return '-'
  }

  return (
    <button className="table-copy-button" type="button" title={text} onClick={() => onCopy(text, label)}>
      {text}
    </button>
  )
}

function DocumentTable({ documents, onDeleteRequest, onCopy, deletingDocId }) {
  function handleDeleteClick(event, docId) {
    event.preventDefault()
    event.stopPropagation()
    onDeleteRequest(docId)
  }

  return (
    <div className="table-wrapper document-table-wrapper">
      <table className="data-table document-table">
        <thead>
          <tr>
            <th>Doc ID</th>
            <th>状态</th>
            <th>内容摘要</th>
            <th>文件路径</th>
            <th>Length</th>
            <th>Chunks</th>
            <th>更新时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((doc) => (
            <tr key={doc.docId}>
              <td className="document-id-cell">{doc.docId}</td>
              <td>
                <span className={`document-status status-${String(doc.status || '').toLowerCase()}`}>{doc.status || '-'}</span>
              </td>
              <td className="document-summary-cell"><CopyableCellText value={doc.contentSummary} label="内容摘要" onCopy={onCopy} /></td>
              <td className="document-path-cell"><CopyableCellText value={doc.filePath} label="文件路径" onCopy={onCopy} /></td>
              <td>{doc.contentLength ?? 0}</td>
              <td>{doc.chunksCount ?? 0}</td>
              <td>{formatDateTime(doc.updatedAt)}</td>
              <td>
                <button className="text-button danger-text" type="button" onClick={(event) => handleDeleteClick(event, doc.docId)} disabled={deletingDocId === doc.docId}>
                  {deletingDocId === doc.docId ? '删除中...' : '删除'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {!documents.length ? <p className="empty-text">暂无文档数据</p> : null}
    </div>
  )
}

export default function App() {
  const [activeTab, setActiveTab] = useState('config')
  const [statusMessage, setStatusMessage] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const messageTimerRef = useRef(null)
  const documentFileInputRef = useRef(null)

  const [configState, setConfigState] = useState(initialConfigState)
  const [documentState, setDocumentState] = useState(initialDocumentState)
  const [queryState, setQueryState] = useState(initialQueryState)
  const [workspaceState, setWorkspaceState] = useState(initialWorkspaceState)
  const [documentDeleteTarget, setDocumentDeleteTarget] = useState(null)
  const [deletingDocId, setDeletingDocId] = useState('')
  const [queryDeleteTarget, setQueryDeleteTarget] = useState(null)
  const [queryDeletingSessionId, setQueryDeletingSessionId] = useState('')
  const [entityDeleteTarget, setEntityDeleteTarget] = useState(null)
  const [relationDeleteTarget, setRelationDeleteTarget] = useState(null)
  const [deletingEntityName, setDeletingEntityName] = useState('')
  const [deletingRelationId, setDeletingRelationId] = useState('')

  const [summary, setSummary] = useState(null)
  const [graph, setGraph] = useState({ nodes: [], edges: [], summary: null })
  const [selectedEntityName, setSelectedEntityName] = useState('')
  const [selectedRelationId, setSelectedRelationId] = useState('')
  const [graphDetailVisible, setGraphDetailVisible] = useState(true)
  const [hoveredEntityName, setHoveredEntityName] = useState('')
  const [entitySearch, setEntitySearch] = useState('')
  const [relationSearch, setRelationSearch] = useState('')
  const [entityPagination, setEntityPagination] = useState(createPaginationState(GRAPH_LIST_PAGE_SIZE))
  const [relationPagination, setRelationPagination] = useState(createPaginationState(GRAPH_LIST_PAGE_SIZE))
  const [graphSearch, setGraphSearch] = useState('')
  const [graphViewport, setGraphViewport] = useState({ x: 0, y: 0, scale: 1 })
  const graphDragStateRef = useRef(null)
  const graphCanvasRef = useRef(null)
  const [entityForm, setEntityForm] = useState(emptyEntityForm)
  const [relationForm, setRelationForm] = useState(emptyRelationForm)
  const [mergeForm, setMergeForm] = useState(emptyMergeForm)
  const [entityMode, setEntityMode] = useState('create')
  const [relationMode, setRelationMode] = useState('create')
  const isEntityViewMode = entityMode === 'view'
  const isRelationViewMode = relationMode === 'view'
  const [loadingGraph, setLoadingGraph] = useState(false)
  const [submittingGraph, setSubmittingGraph] = useState(false)

  const mergeSearchResults = useMemo(() => {
    const keyword = mergeForm.search.trim().toLowerCase()
    if (!keyword) {
      return []
    }

    return graph.nodes
      .filter((node) => node.entityName.toLowerCase().includes(keyword) && !mergeForm.source_entities.includes(node.entityName))
      .slice(0, 30)
  }, [graph.nodes, mergeForm.search, mergeForm.source_entities])

  const layoutNodes = useMemo(() => createGraphLayout(graph.nodes, graph.edges), [graph.nodes, graph.edges])
  const layoutNodeMap = useMemo(() => new Map(layoutNodes.map((node) => [node.entityName, node])), [layoutNodes])
  const graphLabelScale = useMemo(() => {
    const normalizedScale = Math.max(MIN_GRAPH_SCALE, Math.min(MAX_GRAPH_SCALE, graphViewport.scale || 1))
    return {
      nodeFontSize: Math.max(10, Math.min(18, 11 + (normalizedScale - 1) * 4.5)),
      edgeFontSize: Math.max(9, Math.min(16, 10 + (normalizedScale - 1) * 4)),
      edgeLabelLimit: normalizedScale >= 1.45 ? 18 : normalizedScale >= 1.1 ? 12 : 8,
      nodeLabelLimit: normalizedScale >= 1.55 ? 12 : normalizedScale >= 1.15 ? 8 : 6,
    }
  }, [graphViewport.scale])
  const selectedEntityNeighbors = useMemo(() => {
    if (!selectedEntityName) {
      return new Set()
    }

    const neighbors = new Set([selectedEntityName])
    graph.edges.forEach((edge) => {
      if (edge.source === selectedEntityName) {
        neighbors.add(edge.target)
      }
      if (edge.target === selectedEntityName) {
        neighbors.add(edge.source)
      }
    })
    return neighbors
  }, [graph.edges, selectedEntityName])
  const selectedRelationNeighbors = useMemo(() => {
    if (!selectedRelationId) {
      return new Set()
    }

    const relation = graph.edges.find((edge) => edge.id === selectedRelationId)
    if (!relation) {
      return new Set()
    }

    return new Set([relation.source, relation.target])
  }, [graph.edges, selectedRelationId])
  const renderedEdges = useMemo(
    () =>
      graph.edges
        .map((edge) => {
          const sourceNode = layoutNodeMap.get(edge.source)
          const targetNode = layoutNodeMap.get(edge.target)
          if (!sourceNode || !targetNode) return null

          const dx = targetNode.x - sourceNode.x
          const dy = targetNode.y - sourceNode.y
          const distance = Math.hypot(dx, dy)
          if (!distance) return null

          const normalX = -dy / distance
          const normalY = dx / distance
          const angleDelta = Math.atan2(Math.sin(targetNode.angle - sourceNode.angle), Math.cos(targetNode.angle - sourceNode.angle))
          const curveDirection = angleDelta >= 0 ? 1 : -1
          const curvature = Math.max(18, Math.min(84, distance * 0.14 + Math.abs(sourceNode.layer - targetNode.layer) * 12))
          const controlX = (sourceNode.x + targetNode.x) / 2 + normalX * curvature * curveDirection
          const controlY = (sourceNode.y + targetNode.y) / 2 + normalY * curvature * curveDirection
          const labelX = sourceNode.x * 0.25 + controlX * 0.5 + targetNode.x * 0.25
          const labelY = sourceNode.y * 0.25 + controlY * 0.5 + targetNode.y * 0.25 - 8
          const isRelationActive = selectedRelationId === edge.id
          const isEntityRelated = selectedEntityName && (edge.source === selectedEntityName || edge.target === selectedEntityName)
          const hasSelection = Boolean(selectedEntityName || selectedRelationId)
          const isActive = isRelationActive || isEntityRelated
          const isDimmed = hasSelection && !isActive
          const showLabel = isActive || graph.edges.length <= 10 || (Number(edge.weight || 0) >= 4 && distance <= 180)

          return {
            ...edge,
            distance,
            isActive,
            isDimmed,
            showLabel,
            labelX,
            labelY,
            labelText: isActive ? edge.keywords || String(edge.weight || '') : truncateGraphLabel(edge.keywords || edge.weight, graphLabelScale.edgeLabelLimit),
            strokeWidth: Math.max(1.2, Math.min(3.5, Number(edge.weight || 1) * 0.75)),
            path: `M ${sourceNode.x} ${sourceNode.y} Q ${controlX} ${controlY} ${targetNode.x} ${targetNode.y}`,
          }
        })
        .filter(Boolean)
        .sort((left, right) => {
          if (left.isActive !== right.isActive) {
            return Number(left.isActive) - Number(right.isActive)
          }
          return right.distance - left.distance
        }),
    [graph.edges, graphLabelScale.edgeLabelLimit, layoutNodeMap, selectedEntityName, selectedRelationId],
  )
  const selectedEntity = useMemo(() => graph.nodes.find((node) => node.entityName === selectedEntityName) || null, [graph.nodes, selectedEntityName])
  const selectedRelation = useMemo(() => graph.edges.find((edge) => edge.id === selectedRelationId) || null, [graph.edges, selectedRelationId])

  const filteredEntities = useMemo(() => {
    const search = entitySearch.trim().toLowerCase()
    if (!search) return graph.nodes
    return graph.nodes.filter((node) => node.entityName.toLowerCase().includes(search))
  }, [entitySearch, graph.nodes])

  const filteredRelations = useMemo(() => {
    const search = relationSearch.trim().toLowerCase()
    if (!search) return graph.edges
    return graph.edges.filter(
      (edge) =>
        edge.source.toLowerCase().includes(search) ||
        edge.target.toLowerCase().includes(search) ||
        edge.keywords.toLowerCase().includes(search),
    )
  }, [graph.edges, relationSearch])
  const entityTotalPages = Math.max(1, Math.ceil(filteredEntities.length / entityPagination.pageSize))
  const relationTotalPages = Math.max(1, Math.ceil(filteredRelations.length / relationPagination.pageSize))
  const pagedEntities = useMemo(() => {
    const startIndex = (entityPagination.page - 1) * entityPagination.pageSize
    return filteredEntities.slice(startIndex, startIndex + entityPagination.pageSize)
  }, [entityPagination.page, entityPagination.pageSize, filteredEntities])
  const pagedRelations = useMemo(() => {
    const startIndex = (relationPagination.page - 1) * relationPagination.pageSize
    return filteredRelations.slice(startIndex, startIndex + relationPagination.pageSize)
  }, [filteredRelations, relationPagination.page, relationPagination.pageSize])
  const entityTableSummary = `第 ${entityPagination.page} / ${entityTotalPages} 页，共 ${filteredEntities.length} 条`
  const relationTableSummary = `第 ${relationPagination.page} / ${relationTotalPages} 页，共 ${filteredRelations.length} 条`

  useEffect(() => {
    setEntityPagination((current) => {
      const totalPages = Math.max(1, Math.ceil(filteredEntities.length / current.pageSize))
      if (current.page <= totalPages && current.total === filteredEntities.length && current.totalPages === totalPages) {
        return current
      }
      return {
        ...current,
        page: Math.min(current.page, totalPages),
        total: filteredEntities.length,
        totalPages,
      }
    })
  }, [filteredEntities.length])

  useEffect(() => {
    setRelationPagination((current) => {
      const totalPages = Math.max(1, Math.ceil(filteredRelations.length / current.pageSize))
      if (current.page <= totalPages && current.total === filteredRelations.length && current.totalPages === totalPages) {
        return current
      }
      return {
        ...current,
        page: Math.min(current.page, totalPages),
        total: filteredRelations.length,
        totalPages,
      }
    })
  }, [filteredRelations.length])

  function resetMessages() {
    if (messageTimerRef.current) {
      clearTimeout(messageTimerRef.current)
      messageTimerRef.current = null
    }
    setStatusMessage('')
    setErrorMessage('')
  }

  function scheduleMessageClear() {
    if (messageTimerRef.current) clearTimeout(messageTimerRef.current)
    messageTimerRef.current = window.setTimeout(() => {
      setStatusMessage('')
      setErrorMessage('')
      messageTimerRef.current = null
    }, 3000)
  }

  function reportSuccess(message, autoDismiss = true) {
    setStatusMessage(message)
    setErrorMessage('')
    if (autoDismiss) scheduleMessageClear()
  }

  function reportError(error, autoDismiss = true) {
    setErrorMessage(error.message || '操作失败')
    setStatusMessage('')
    if (autoDismiss) scheduleMessageClear()
  }

  async function handleDocumentValueCopy(value, label) {
    if (!value) {
      return
    }

    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(value)
      } else {
        const textarea = document.createElement('textarea')
        textarea.value = value
        textarea.setAttribute('readonly', '')
        textarea.style.position = 'fixed'
        textarea.style.opacity = '0'
        document.body.appendChild(textarea)
        textarea.select()
        const copied = document.execCommand('copy')
        document.body.removeChild(textarea)
        if (!copied) throw new Error('复制失败')
      }
      reportSuccess(`${label}已复制`)
    } catch {
      reportError(new Error(`复制${label}失败`))
    }
  }
  function resetGraphViewport() {
    setGraphViewport({ x: 0, y: 0, scale: 1 })
  }

  function updateGraphScale(nextScale, anchorX = GRAPH_CANVAS_WIDTH / 2, anchorY = GRAPH_CANVAS_HEIGHT / 2) {
    setGraphViewport((current) => {
      const scale = Math.max(MIN_GRAPH_SCALE, Math.min(MAX_GRAPH_SCALE, nextScale))
      if (scale === current.scale) return current
      const ratio = scale / current.scale
      return {
        scale,
        x: anchorX - (anchorX - current.x) * ratio,
        y: anchorY - (anchorY - current.y) * ratio,
      }
    })
  }

  function handleGraphWheel(event) {
    event.preventDefault()
    const svg = event.currentTarget
    const rect = svg.getBoundingClientRect()
    const anchorX = ((event.clientX - rect.left) / rect.width) * GRAPH_CANVAS_WIDTH
    const anchorY = ((event.clientY - rect.top) / rect.height) * GRAPH_CANVAS_HEIGHT
    const nextScale = graphViewport.scale * (event.deltaY < 0 ? 1.12 : 0.88)
    updateGraphScale(nextScale, anchorX, anchorY)
  }

  function handleGraphPointerDown(event) {
    if (event.button != null && event.button !== 0) return
    graphDragStateRef.current = { x: event.clientX, y: event.clientY }
  }

  function handleGraphPointerMove(event) {
    if (!graphDragStateRef.current) return
    const previous = graphDragStateRef.current
    const svg = event.currentTarget
    const rect = svg.getBoundingClientRect()
    setGraphViewport((current) => ({
      ...current,
      x: current.x + ((event.clientX - previous.x) / rect.width) * GRAPH_CANVAS_WIDTH,
      y: current.y + ((event.clientY - previous.y) / rect.height) * GRAPH_CANVAS_HEIGHT,
    }))
    graphDragStateRef.current = { x: event.clientX, y: event.clientY }
  }

  function handleGraphPointerUp() {
    graphDragStateRef.current = null
  }

  function clearGraphSelection() {
    setSelectedEntityName('')
    setSelectedRelationId('')
    setHoveredEntityName('')
  }

  function showGraphEntityDetail(entityName) {
    setSelectedEntityName(entityName)
    setSelectedRelationId('')
    setGraphDetailVisible(true)
  }

  function showGraphRelationDetail(relationId) {
    setSelectedRelationId(relationId)
    setSelectedEntityName('')
    setGraphDetailVisible(true)
  }

  async function loadConfig(showFeedback = false) {
    if (showFeedback) resetMessages()
    try {
      const [metaPayload, valuePayload] = await Promise.all([requestJson('/config/meta'), requestJson('/config')])
      setConfigState((current) => ({ ...current, meta: metaPayload, values: valuePayload.values || {} }))
      if (showFeedback) reportSuccess('配置已重新加载', true)
    } catch (error) {
      reportError(error, showFeedback)
    }
  }

  async function loadDocuments(nextPage = 1, overrides = {}) {
    setDocumentState((current) => ({ ...current, loading: true }))
    try {
      const filters = { ...documentState.filters, ...overrides }
      const params = new URLSearchParams({
        page: String(nextPage),
        page_size: String(documentState.pagination.pageSize || 20),
        sort_field: filters.sortField,
        sort_direction: filters.sortDirection,
      })
      if (filters.status) params.set('status', filters.status)
      const [metaPayload, listPayload] = await Promise.all([
        documentState.meta ? Promise.resolve(documentState.meta) : requestJson('/documents/meta'),
        requestJson(`/documents?${params.toString()}`),
      ])
      setDocumentState((current) => ({
        ...current,
        meta: metaPayload,
        list: listPayload.items || [],
        pagination: listPayload.pagination || current.pagination,
        statusCounts: listPayload.statusCounts || {},
        filters,
        loading: false,
      }))
    } catch (error) {
      setDocumentState((current) => ({ ...current, loading: false }))
      reportError(error, true)
    }
  }

  async function loadQueryMeta() {
    try {
      const metaPayload = await requestJson('/query/meta')
      const defaults = metaPayload.defaults || {}
      const { include_references: _removedIncludeReferences, conversation_history: _removedConversationHistory, hl_keywords = [], ll_keywords = [], ...queryDefaults } = defaults
      const nextDefaults = createDefaultQueryForm({
        ...queryDefaults,
        hl_keywords: JSON.stringify(hl_keywords, null, 2),
        ll_keywords: JSON.stringify(ll_keywords, null, 2),
      })
      setQueryState((current) => ({
        ...current,
        meta: metaPayload,
        defaults: nextDefaults,
        sessions: current.sessions.map((session) => normalizeQuerySession({ ...session, form: { ...nextDefaults, ...(session.form || {}) } }, nextDefaults)),
      }))
    } catch (error) {
      reportError(error)
    }
  }

  async function loadQuerySessions(preferredSessionId = '') {
    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      const remoteSessions = await requestQuerySessions()
      let nextActiveSessionId = ''
      let shouldHydrateActiveSession = false
      setQueryState((current) => {
        const currentSessionMap = new Map(current.sessions.map((session) => [session.id, session]))
        const sessions = remoteSessions.length
          ? remoteSessions.map((session) => {
              const normalized = normalizeQuerySession(session, current.defaults)
              const previous = currentSessionMap.get(normalized.id)
              if (!previous) {
                return normalized
              }
              const shouldReuseMessages = (!Array.isArray(session.messages) || session.messages.length === 0) && previous.messages.length > 0
              return shouldReuseMessages
                ? normalizeQuerySession({ ...normalized, messages: previous.messages, draft: previous.draft }, current.defaults)
                : normalizeQuerySession({ ...normalized, draft: previous.draft }, current.defaults)
            })
          : []
        const candidateId = preferredSessionId || current.activeSessionId
        const activeSessionId = sessions.some((session) => session.id === candidateId) ? candidateId : sessions[0]?.id || ''
        nextActiveSessionId = activeSessionId
        shouldHydrateActiveSession = Boolean(activeSessionId)
        return {
          ...current,
          sessions,
          activeSessionId,
          sessionLoading: false,
          renamingSessionId: '',
          renamingTitle: '',
        }
      })
      if (shouldHydrateActiveSession && nextActiveSessionId) {
        await loadQuerySessionById(nextActiveSessionId)
      }
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    }
  }

  async function handleQuerySessionLookup() {
    const keyword = String(queryState.sessionLookupValue || '').trim()
    if (!keyword) {
      reportError(new Error('请输入会话 ID 或会话名'))
      return
    }

    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      const remoteSessions = await requestQuerySessions()
      const normalizedKeyword = keyword.toLowerCase()
      const normalizedSessions = remoteSessions.map((session) => normalizeQuerySession(session, queryState.defaults))
      const matchedSession =
        normalizedSessions.find((session) => session.id === keyword) ||
        normalizedSessions.find((session) => String(session.title || '').trim() === keyword) ||
        normalizedSessions.find((session) => session.id.toLowerCase().includes(normalizedKeyword)) ||
        normalizedSessions.find((session) => String(session.title || '').toLowerCase().includes(normalizedKeyword))

      if (!matchedSession) {
        setQueryState((current) => ({ ...current, sessionLoading: false }))
        reportError(new Error(`未找到匹配的会话：${keyword}`))
        return
      }

      await loadQuerySessionById(matchedSession.id, { showFeedback: true, preserveLookupValue: true })
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    }
  }

  async function loadQuerySessionById(sessionId, { showFeedback = false } = {}) {
    const normalizedSessionId = String(sessionId || '').trim()
    if (!normalizedSessionId) {
      reportError(new Error('请输入 session_id'))
      return
    }

    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      const session = await loadRemoteQuerySession(normalizedSessionId, queryState.defaults)
      setQueryState((current) => {
        const hasSession = current.sessions.some((item) => item.id === session.id)
        const sessions = hasSession
          ? current.sessions.map((item) => (item.id === session.id ? session : item))
          : [session, ...current.sessions]
        return {
          ...current,
          sessions,
          activeSessionId: session.id,
          sessionLoading: false,
          renamingSessionId: '',
          renamingTitle: '',
        }
      })
      if (showFeedback) reportSuccess(`已切换到会话 ${normalizedSessionId}`)
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    }
  }

  async function loadWorkspace() {
    try {
      const summaryPayload = await requestJson('/workspace')
      setWorkspaceState({ summary: summaryPayload })
    } catch (error) {
      reportError(error)
    }
  }

  async function loadGraph(search = '') {
    setLoadingGraph(true)
    try {
      const query = search ? `?search=${encodeURIComponent(search)}` : ''
      const [summaryPayload, graphPayload] = await Promise.all([requestJson('/graph/summary'), requestJson(`/graph${query}`)])
      setSummary(summaryPayload)
      setGraph(graphPayload)
      if (graphPayload.nodes.length && !graphPayload.nodes.some((node) => node.entityName === selectedEntityName)) setSelectedEntityName(graphPayload.nodes[0].entityName)
      if (graphPayload.edges.length && !graphPayload.edges.some((edge) => edge.id === selectedRelationId)) setSelectedRelationId(graphPayload.edges[0].id)
      if (!graphPayload.nodes.length) setSelectedEntityName('')
      if (!graphPayload.edges.length) setSelectedRelationId('')
    } catch (error) {
      reportError(error)
    } finally {
      setLoadingGraph(false)
    }
  }

  const activeQuerySession = useMemo(
    () => queryState.sessions.find((session) => session.id === queryState.activeSessionId) || null,
    [queryState.activeSessionId, queryState.sessions],
  )
  const queryMessageListRef = useRef(null)

  useEffect(() => {
    loadConfig()
    loadDocuments(1)
    loadQueryMeta()
    loadWorkspace()
    loadGraph()
  }, [])

  useEffect(() => {
    if (!queryState.meta) {
      return
    }
    loadQuerySessions(queryState.activeSessionId)
  }, [queryState.meta])

  useEffect(() => {
    const element = queryMessageListRef.current
    if (!element) {
      return
    }
    element.scrollTop = element.scrollHeight
  }, [activeQuerySession])

  useEffect(() => {
    return () => {
      if (messageTimerRef.current) clearTimeout(messageTimerRef.current)
    }
  }, [])

  useEffect(() => {
    const graphCanvas = graphCanvasRef.current
    if (!graphCanvas) {
      return undefined
    }

    graphCanvas.addEventListener('wheel', stopWheelScroll, { passive: false })
    return () => {
      graphCanvas.removeEventListener('wheel', stopWheelScroll)
    }
  }, [activeTab, graph.nodes.length, graph.edges.length])

  function syncSummary(nextSummary) {
    if (!nextSummary) return
    setSummary(nextSummary)
    setGraph((current) => ({ ...current, summary: { ...(current.summary || {}), ...nextSummary } }))
  }

  function updateConfigValue(key, value) {
    setConfigState((current) => ({ ...current, values: { ...current.values, [key]: value } }))
  }

  async function handleConfigAction(action) {
    resetMessages()
    setConfigState((current) => ({ ...current, saving: true }))
    try {
      const targetPath = action === 'validate' ? '/config/validate' : action === 'save' ? '/config/save' : '/config/apply'
      const payload = await requestJson(targetPath, { method: 'POST', body: JSON.stringify({ values: configState.values }) })
      if (action === 'validate') {
        setConfigState((current) => ({
          ...current,
          errors: payload.errors || [],
          values: payload.normalizedValues || current.values,
          saving: false,
        }))
        reportSuccess(payload.valid ? '配置校验通过' : '配置存在校验问题', true)
        return
      }
      setConfigState((current) => ({ ...current, errors: [], values: payload.values || current.values, saving: false }))
      reportSuccess(payload.message || '配置已更新', true)
      if (action === 'apply') await Promise.all([loadQueryMeta(), loadWorkspace(), loadGraph(graphSearch)])
    } catch (error) {
      setConfigState((current) => ({ ...current, saving: false }))
      reportError(error, true)
    }
  }

  function buildEmptyLookupPagination(current) {
    return createPaginationState(current.lookupPagination?.pageSize || current.pagination.pageSize || current.meta?.defaultPageSize || 20)
  }

  async function executeDocumentTableAction(action) {
    resetMessages()
    try {
      await action()
    } catch (error) {
      reportError(error)
    }
  }

  async function reloadCurrentDocumentTable({ normalPage, lookupPage, overrides = {}, showLookupFeedback = false } = {}) {
    if (documentState.activeLookupType && documentState.activeLookupValue) {
      return loadLookupDocuments(
        documentState.activeLookupType,
        documentState.activeLookupValue,
        lookupPage ?? documentState.lookupPagination?.page ?? 1,
        overrides,
        showLookupFeedback,
      )
    }
    await loadDocuments(normalPage ?? documentState.pagination.page ?? 1, overrides)
    return null
  }


  async function handleDocumentFilePick(event) {
    const file = event.target.files?.[0]
    if (!file) {
      return
    }

    resetMessages()

    if (!file.name.toLowerCase().endsWith('.txt')) {
      reportError(new Error('仅支持导入 .txt 文件'))
      event.target.value = ''
      return
    }

    try {
      const content = await file.text()
      const payload = await requestJson('/documents/file', {
        method: 'POST',
        body: JSON.stringify({
          file_path: file.name,
          content,
        }),
      })
      reportSuccess(payload.message)
      event.target.value = ''
      await Promise.all([reloadCurrentDocumentTable({ normalPage: 1, lookupPage: 1 }), loadWorkspace(), loadGraph(graphSearch)])
    } catch (error) {
      reportError(error)
    }
  }

  function triggerDocumentFilePick() {
    documentFileInputRef.current?.click()
  }

  async function loadLookupDocuments(lookupType, lookupValue, nextPage = 1, overrides = {}, showFeedback = false) {
    const normalizedLookupType = String(lookupType || 'doc_id').trim() || 'doc_id'
    const normalizedLookupValue = String(lookupValue || '').trim()
    if (!normalizedLookupValue) {
      setDocumentState((current) => ({
        ...current,
        lookupValue: '',
        activeLookupType: '',
        activeLookupValue: '',
        lookupDocs: [],
        lookupPagination: buildEmptyLookupPagination(current),
      }))
      return
    }

    const filters = { ...documentState.filters, ...overrides }
    const pageSize = documentState.lookupPagination?.pageSize || documentState.pagination.pageSize || documentState.meta?.defaultPageSize || 20

    setDocumentState((current) => ({
      ...current,
      loading: true,
      lookupType: normalizedLookupType,
      lookupValue: normalizedLookupValue,
    }))
    try {
      const params = new URLSearchParams({
        type: normalizedLookupType,
        value: normalizedLookupValue,
        page: String(nextPage),
        page_size: String(pageSize),
        sort_field: filters.sortField,
        sort_direction: filters.sortDirection,
      })
      if (filters.status) params.set('status', filters.status)
      const payload = await requestJson(`/document-lookup?${params.toString()}`)
      setDocumentState((current) => ({
        ...current,
        lookupType: normalizedLookupType,
        lookupValue: normalizedLookupValue,
        activeLookupType: payload.lookupType || normalizedLookupType,
        activeLookupValue: payload.lookupValue || normalizedLookupValue,
        lookupDocs: payload.documents || payload.items || [],
        lookupPagination: payload.pagination || current.lookupPagination,
        statusCounts: payload.statusCounts || current.statusCounts,
        filters: {
          ...current.filters,
          status: payload.statusFilter ?? filters.status,
          sortField: payload.sortField || filters.sortField,
          sortDirection: payload.sortDirection || filters.sortDirection,
        },
        loading: false,
      }))
      if (showFeedback) {
        const lookupLabel = normalizedLookupType === 'file_path' ? '文件路径' : 'Doc ID'
        const total = payload.pagination?.total ?? (payload.documents || payload.items || []).length
        reportSuccess(`${lookupLabel} 查询已完成，共 ${total} 条`)
      }
    } catch (error) {
      setDocumentState((current) => ({ ...current, loading: false }))
      throw error
    }
  }

  async function handleDocumentLookup() {
    await executeDocumentTableAction(() => loadLookupDocuments(documentState.lookupType, documentState.lookupValue, 1, {}, true))
  }

  async function handleDocumentLookupReset() {
    setDocumentState((current) => ({
      ...current,
      lookupValue: '',
      activeLookupType: '',
      activeLookupValue: '',
      lookupDocs: [],
      lookupPagination: buildEmptyLookupPagination(current),
    }))
    await executeDocumentTableAction(() => loadDocuments(documentState.pagination.page || 1))
  }

  async function handleDocumentFilterChange(overrides) {
    if (documentState.activeLookupType && documentState.activeLookupValue) {
      await executeDocumentTableAction(() => loadLookupDocuments(documentState.activeLookupType, documentState.activeLookupValue, 1, overrides))
      return
    }
    await executeDocumentTableAction(() => loadDocuments(1, overrides))
  }

  async function handleDocumentPageChange(nextPage) {
    if (documentState.activeLookupType && documentState.activeLookupValue) {
      await executeDocumentTableAction(() => loadLookupDocuments(documentState.activeLookupType, documentState.activeLookupValue, nextPage))
      return
    }
    await executeDocumentTableAction(() => loadDocuments(nextPage))
  }

  async function handleDocumentTableRefresh() {
    await executeDocumentTableAction(() => reloadCurrentDocumentTable())
  }

  function handleDocumentDeleteRequest(docId) {
    if (deletingDocId) {
      return
    }
    setDocumentDeleteTarget(docId)
  }

  function handleDocumentDeleteCancel() {
    if (deletingDocId) {
      return
    }
    setDocumentDeleteTarget(null)
  }

  async function handleDocumentDeleteConfirm() {
    if (!documentDeleteTarget || deletingDocId) {
      return
    }

    const docId = documentDeleteTarget
    const activeLookupType = documentState.activeLookupType
    const activeLookupValue = documentState.activeLookupValue
    const activeLookupPage = documentState.lookupPagination?.page || 1
    resetMessages()
    setDeletingDocId(docId)
    try {
      const payload = await requestJson(`/documents/${encodeURIComponent(docId)}`, { method: 'DELETE' })
      reportSuccess(payload.message)
      setDocumentDeleteTarget(null)
      await Promise.all([loadDocuments(documentState.pagination.page || 1), loadWorkspace(), loadGraph(graphSearch)])
      if (activeLookupType && activeLookupValue) {
        await loadLookupDocuments(activeLookupType, activeLookupValue, activeLookupPage)
      }
    } catch (error) {
      reportError(error)
    } finally {
      setDeletingDocId('')
    }
  }

  function updateActiveQuerySession(updater) {
    setQueryState((current) => ({
      ...current,
      sessions: current.sessions.map((session) => (session.id === current.activeSessionId ? normalizeQuerySession(updater(session), current.defaults) : session)),
    }))
  }

  function updateQuerySessionById(sessionId, updater) {
    setQueryState((current) => ({
      ...current,
      sessions: current.sessions.map((session) => (session.id === sessionId ? normalizeQuerySession(updater(session), current.defaults) : session)),
    }))
  }

  async function createNewQuerySession() {
    resetMessages()
    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      const session = await createRemoteQuerySession(queryState.defaults)
      setQueryState((current) => ({
        ...current,
        activeSessionId: session.id,
        renamingSessionId: '',
        renamingTitle: '',
        sessionLoading: false,
        sessions: [session, ...current.sessions.filter((item) => item.id !== session.id)],
      }))
      reportSuccess('会话已创建')
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    }
  }

  function updateActiveQueryDraft(value) {
    setQueryState((current) => {
      if (!current.activeSessionId) {
        return {
          ...current,
          standaloneDraft: value,
        }
      }

      return {
        ...current,
        sessions: current.sessions.map((session) =>
          session.id === current.activeSessionId
            ? normalizeQuerySession(
                {
                  ...session,
                  draft: value,
                  updatedAt: new Date().toISOString(),
                },
                current.defaults,
              )
            : session,
        ),
      }
    })
  }

  function updateActiveQueryField(key, value) {
    setQueryState((current) => {
      if (!current.activeSessionId) {
        return {
          ...current,
          defaults: createDefaultQueryForm({ ...current.defaults, [key]: value }),
        }
      }

      return {
        ...current,
        sessions: current.sessions.map((session) =>
          session.id === current.activeSessionId
            ? normalizeQuerySession(
                {
                  ...session,
                  updatedAt: new Date().toISOString(),
                  form: { ...session.form, [key]: value },
                },
                current.defaults,
              )
            : session,
        ),
      }
    })
  }

  function resetActiveQuerySettings() {
    setQueryState((current) => {
      if (!current.activeSessionId) {
        return {
          ...current,
          defaults: createDefaultQueryForm(),
        }
      }

      return {
        ...current,
        sessions: current.sessions.map((session) =>
          session.id === current.activeSessionId
            ? normalizeQuerySession({ ...session, form: createDefaultQueryForm(current.defaults) }, current.defaults)
            : session,
        ),
      }
    })
  }

  async function handleQuerySessionSwitch(sessionId) {
    if (!sessionId) {
      return
    }
    await loadQuerySessionById(sessionId)
  }

  function handleQuerySessionRenameStart(session) {
    setQueryState((current) => ({
      ...current,
      renamingSessionId: session.id,
      renamingTitle: session.title || '',
    }))
  }

  function handleQuerySessionRenameCancel() {
    setQueryState((current) => ({
      ...current,
      renamingSessionId: '',
      renamingTitle: '',
    }))
  }

  async function handleQuerySessionRenameSave(sessionId) {
    const title = buildSessionTitleFromText(queryState.renamingTitle)
    if (!title) {
      reportError(new Error('请输入会话标题'))
      return
    }

    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      const session = await renameRemoteQuerySession(sessionId, title, queryState.defaults)
      setQueryState((current) => ({
        ...current,
        sessionLoading: false,
        renamingSessionId: '',
        renamingTitle: '',
        sessions: current.sessions.map((item) => (item.id === sessionId ? session : item)),
      }))
      reportSuccess('会话已重命名')
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    }
  }

  function handleQuerySessionDeleteRequest(sessionId) {
    if (queryDeletingSessionId || queryState.sessionLoading) {
      return
    }
    setQueryDeleteTarget(sessionId)
  }

  function handleQuerySessionDeleteCancel() {
    if (queryDeletingSessionId) {
      return
    }
    setQueryDeleteTarget(null)
  }

  async function handleQuerySessionDeleteConfirm() {
    if (!queryDeleteTarget || queryDeletingSessionId) {
      return
    }

    const sessionId = queryDeleteTarget
    setQueryDeletingSessionId(sessionId)
    setQueryState((current) => ({ ...current, sessionLoading: true }))
    try {
      await deleteRemoteQuerySession(sessionId)
      setQueryState((current) => {
        const remainingSessions = current.sessions.filter((session) => session.id !== sessionId)
        const nextActiveSessionId = current.activeSessionId === sessionId ? remainingSessions[0]?.id || '' : current.activeSessionId
        return {
          ...current,
          sessions: remainingSessions,
          activeSessionId: nextActiveSessionId,
          sessionLoading: false,
          renamingSessionId: current.renamingSessionId === sessionId ? '' : current.renamingSessionId,
          renamingTitle: current.renamingSessionId === sessionId ? '' : current.renamingTitle,
          sessionLookupValue: current.activeSessionId === sessionId ? '' : current.sessionLookupValue,
        }
      })
      setQueryDeleteTarget(null)
      reportSuccess('会话已删除')
      if (queryState.activeSessionId === sessionId) {
        await loadQuerySessions()
      }
    } catch (error) {
      setQueryState((current) => ({ ...current, sessionLoading: false }))
      reportError(error)
    } finally {
      setQueryDeletingSessionId('')
    }
  }

  function handleQuerySessionDelete(sessionId) {
    handleQuerySessionDeleteRequest(sessionId)
  }

  function updateAssistantMessage(sessionId, messageId, updater) {
    updateQuerySessionById(sessionId, (session) => ({
      ...session,
      updatedAt: new Date().toISOString(),
      messages: session.messages.map((message) => (message.id === messageId ? updater(message) : message)),
    }))
  }

  function handleQueryDraftKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  async function handleQuerySubmit(event) {
    event.preventDefault()
    if (queryState.loading || queryState.sessionLoading) {
      return
    }

    const queryText = String(activeQuerySession ? activeQuerySession.draft : queryState.standaloneDraft).trim()
    if (!queryText) {
      reportError(new Error('请输入查询内容'))
      return
    }

    let activeSession = queryState.sessions.find((session) => session.id === queryState.activeSessionId) || null

    if (!activeSession) {
      setQueryState((current) => ({ ...current, sessionLoading: true }))
      try {
        const createdSession = await createRemoteQuerySession(queryState.defaults)
        activeSession = normalizeQuerySession(
          {
            ...createdSession,
            draft: queryText,
          },
          queryState.defaults,
        )
        setQueryState((current) => ({
          ...current,
          activeSessionId: activeSession.id,
          renamingSessionId: '',
          renamingTitle: '',
          sessionLoading: false,
          standaloneDraft: '',
          sessions: [activeSession, ...current.sessions.filter((item) => item.id !== activeSession.id)],
        }))
      } catch (error) {
        setQueryState((current) => ({ ...current, sessionLoading: false }))
        reportError(error)
        return
      }
    }

    resetMessages()

    const userMessage = createChatMessage('user', queryText)
    const assistantMessageId = createQueryMessageId()
    const assistantMessage = createChatMessage('assistant', '', {
      id: assistantMessageId,
      status: activeSession.form.stream ? 'streaming' : 'pending',
    })
    const nextTitle = !activeSession.manualTitle && !activeSession.messages.some((message) => message.role === 'user')
      ? buildSessionTitleFromText(queryText)
      : activeSession.title

    setQueryState((current) => ({
      ...current,
      loading: true,
      standaloneDraft: '',
      sessions: current.sessions.map((session) =>
        session.id === activeSession.id
          ? normalizeQuerySession(
              {
                ...session,
                title: nextTitle,
                draft: '',
                updatedAt: userMessage.createdAt,
                messages: [...session.messages, userMessage, assistantMessage],
              },
              current.defaults,
            )
          : session,
      ),
    }))

    try {
      const payload = {
        ...activeSession.form,
        query: queryText,
        session_id: activeSession.id,
        hl_keywords: JSON.parse(activeSession.form.hl_keywords || '[]'),
        ll_keywords: JSON.parse(activeSession.form.ll_keywords || '[]'),
      }
      delete payload.include_references

      const applyAssistantState = (streamResult, status) => {
        updateAssistantMessage(activeSession.id, assistantMessageId, (message) => ({
          ...message,
          content: streamResult?.llmResponse?.content || message.content || '',
          status,
        }))
      }

      const result = await requestQueryResult(payload, {
        onStart: (streamResult) => applyAssistantState(streamResult, 'streaming'),
        onChunk: (streamResult) => applyAssistantState(streamResult, 'streaming'),
        onDone: (streamResult) => applyAssistantState(streamResult, 'done'),
      })

      if (result) {
        updateAssistantMessage(activeSession.id, assistantMessageId, (message) => ({
          ...message,
          content: result?.llmResponse?.content || message.content || '',
          status: 'done',
        }))
      }

      try {
        const remoteSession = await loadRemoteQuerySession(activeSession.id, queryState.defaults)
        setQueryState((current) => ({
          ...current,
          sessions: current.sessions.map((session) => (session.id === activeSession.id ? remoteSession : session)),
        }))
      } catch {
      }

      setQueryState((current) => ({ ...current, loading: false }))
      reportSuccess(payload.stream ? '流式查询已完成' : '查询已完成')
    } catch (error) {
      updateAssistantMessage(activeSession.id, assistantMessageId, (message) => ({
        ...message,
        content: error.message || '查询失败',
        status: 'error',
      }))
      setQueryState((current) => ({ ...current, loading: false }))
      reportError(error)
    }
  }

  function fillEntityForm(node) {
    setEntityMode('edit')
    setEntityForm({ entity_name: node.entityName, entity_type: node.entityType, description: node.description, source_id: node.sourceId || '' })
  }

  function viewEntityDetail(node) {
    setEntityMode('view')
    setSelectedEntityName(node.entityName)
    setEntityForm({ entity_name: node.entityName, entity_type: node.entityType, description: node.description, source_id: node.sourceId || '' })
  }

  function fillRelationForm(edge) {
    setRelationMode('edit')
    setRelationForm({
      source_entity: edge.source,
      target_entity: edge.target,
      description: edge.description,
      keywords: edge.keywords,
      weight: String(edge.weight ?? 1),
      source_id: edge.sourceId || '',
    })
  }

  function viewRelationDetail(edge) {
    setRelationMode('view')
    setSelectedRelationId(edge.id || getRelationId(edge.source, edge.target))
    setRelationForm({
      source_entity: edge.source,
      target_entity: edge.target,
      description: edge.description,
      keywords: edge.keywords,
      weight: String(edge.weight ?? 1),
      source_id: edge.sourceId || '',
    })
  }

  async function handleEntitySubmit(event) {
    event.preventDefault()
    resetMessages()
    setSubmittingGraph(true)
    try {
      if (entityMode === 'create') {
        const payload = await requestJson('/graph/entities', { method: 'POST', body: JSON.stringify(entityForm) })
        reportSuccess(payload.message)
        setEntityForm(emptyEntityForm)
        syncSummary(payload.summary)
      } else {
        const originalName = selectedEntityName || entityForm.entity_name
        const payload = await requestJson(`/graph/entities/${encodeURIComponent(originalName)}`, { method: 'PATCH', body: JSON.stringify(entityForm) })
        reportSuccess(payload.message)
        setSelectedEntityName(payload.entity?.entityName || entityForm.entity_name)
        syncSummary(payload.summary)
      }
      await Promise.all([loadGraph(graphSearch), loadWorkspace()])
    } catch (error) {
      reportError(error)
    } finally {
      setSubmittingGraph(false)
    }
  }

  function handleDeleteEntityRequest(entityName) {
    if (submittingGraph || deletingEntityName || deletingRelationId) {
      return
    }
    setRelationDeleteTarget(null)
    setEntityDeleteTarget(entityName)
  }

  function handleDeleteEntityCancel() {
    if (deletingEntityName) {
      return
    }
    setEntityDeleteTarget(null)
  }

  async function handleDeleteEntityConfirm() {
    if (!entityDeleteTarget || deletingEntityName || deletingRelationId) {
      return
    }

    const entityName = entityDeleteTarget
    resetMessages()
    setSubmittingGraph(true)
    setDeletingEntityName(entityName)
    try {
      const payload = await requestJson(`/graph/entities/${encodeURIComponent(entityName)}`, { method: 'DELETE' })
      reportSuccess(payload.message)
      setEntityDeleteTarget(null)
      setEntityMode('create')
      setEntityForm(emptyEntityForm)
      syncSummary(payload.summary)
      await Promise.all([loadGraph(graphSearch), loadWorkspace()])
    } catch (error) {
      reportError(error)
    } finally {
      setDeletingEntityName('')
      setSubmittingGraph(false)
    }
  }

  async function handleRelationSubmit(event) {
    event.preventDefault()
    resetMessages()
    setSubmittingGraph(true)
    try {
      const path = '/graph/relations'
      const payload = await requestJson(path, {
        method: relationMode === 'create' ? 'POST' : 'PATCH',
        body: JSON.stringify({ ...relationForm, weight: Number(relationForm.weight || 1) }),
      })
      reportSuccess(payload.message)
      if (relationMode === 'create') {
        setRelationForm(emptyRelationForm)
      } else {
        setSelectedRelationId(payload.relation?.id || `${relationForm.source_entity}::${relationForm.target_entity}`)
      }
      syncSummary(payload.summary)
      await Promise.all([loadGraph(graphSearch), loadWorkspace()])
    } catch (error) {
      reportError(error)
    } finally {
      setSubmittingGraph(false)
    }
  }

  function handleDeleteRelationRequest(relation) {
    if (!relation || submittingGraph || deletingEntityName || deletingRelationId) {
      return
    }

    setEntityDeleteTarget(null)
    setRelationDeleteTarget({
      id: relation.id || getRelationId(relation.source, relation.target),
      source: relation.source,
      target: relation.target,
    })
  }

  function handleDeleteRelationCancel() {
    if (deletingRelationId) {
      return
    }
    setRelationDeleteTarget(null)
  }

  async function handleDeleteRelationConfirm() {
    if (!relationDeleteTarget || deletingEntityName || deletingRelationId) {
      return
    }

    const relation = relationDeleteTarget
    resetMessages()
    setSubmittingGraph(true)
    setDeletingRelationId(relation.id)
    try {
      const payload = await requestJson('/graph/relations', { method: 'DELETE', body: JSON.stringify({ source_entity: relation.source, target_entity: relation.target }) })
      reportSuccess(payload.message)
      setRelationDeleteTarget(null)
      setRelationMode('create')
      setRelationForm(emptyRelationForm)
      syncSummary(payload.summary)
      await Promise.all([loadGraph(graphSearch), loadWorkspace()])
    } catch (error) {
      reportError(error)
    } finally {
      setDeletingRelationId('')
      setSubmittingGraph(false)
    }
  }

  async function handleMergeSubmit(event) {
    event.preventDefault()
    resetMessages()
    setSubmittingGraph(true)
    try {
      const payload = await requestJson('/graph/entities/merge', {
        method: 'POST',
        body: JSON.stringify({
          source_entities: mergeForm.source_entities,
          target_entity: mergeForm.target_entity,
          target_entity_data: { description: mergeForm.description, entity_type: mergeForm.entity_type, source_id: mergeForm.source_id },
        }),
      })
      reportSuccess(payload.message)
      setMergeForm(emptyMergeForm)
      setSelectedEntityName(payload.entity?.entityName || mergeForm.target_entity)
      syncSummary(payload.summary)
      await Promise.all([loadGraph(graphSearch), loadWorkspace()])
    } catch (error) {
      reportError(error)
    } finally {
      setSubmittingGraph(false)
    }
  }

  function toggleMergeSource(entityName) {
    setMergeForm((current) => ({
      ...current,
      source_entities: current.source_entities.includes(entityName)
        ? current.source_entities.filter((item) => item !== entityName)
        : [...current.source_entities, entityName],
    }))
  }

  function addMergeSource(entityName) {
    setMergeForm((current) => {
      if (current.source_entities.includes(entityName)) {
        return current
      }

      return {
        ...current,
        source_entities: [...current.source_entities, entityName],
      }
    })
  }

  function removeMergeSource(entityName) {
    setMergeForm((current) => ({
      ...current,
      source_entities: current.source_entities.filter((item) => item !== entityName),
    }))
  }

  const configGroups = configState.meta?.groups || []
  const queryMeta = queryState.meta
  const processingStatusText = formatCountMap(documentState.statusCounts)
  const processedDocumentCount = documentState.statusCounts?.processed ?? 0
  const isLookupActive = Boolean(documentState.activeLookupType && documentState.activeLookupValue)
  const activePagination = isLookupActive ? (documentState.lookupPagination || documentState.pagination) : documentState.pagination
  const displayedDocuments = isLookupActive ? documentState.lookupDocs : documentState.list
  const documentTableSummary = `第 ${activePagination.page} / ${activePagination.totalPages} 页，共 ${activePagination.total} 条`

  return (
    <div className="app-shell">
      <header className="page-header">
        <div>
          <h1>LightRAG Web Console</h1>
          <p className="subtitle">统一管理配置、文档、查询、图谱和工作区。</p>
        </div>
      </header>

      <MessageBar status={statusMessage} error={errorMessage} />

      <section className="tab-bar">
        {tabs.map((tab) => (
          <button key={tab.key} className={activeTab === tab.key ? 'tab-button tab-button-active' : 'tab-button'} onClick={() => setActiveTab(tab.key)}>
            {tab.label}
          </button>
        ))}
      </section>

      {activeTab === 'config' && (
        <section className="panel-stack">
          <section className="stats-grid">
            <StatCard label="工作区" value={workspaceState.summary?.workspace || '-'} hint={workspaceState.summary?.workingDir || '-'} />
            <StatCard label="文档数" value={processedDocumentCount} hint={processingStatusText || '暂无处理状态'} />
            <StatCard label="实体数" value={summary?.entityCount ?? 0} hint={formatCountMap(summary?.entityTypes)} />
            <StatCard label="关系数" value={summary?.relationCount ?? 0} hint={summary?.topEntities?.map((item) => `${item.entityName}(${item.degree})`).join('、') || '暂无图谱数据'} />
          </section>

          <div className="panel panel-header-panel">
            <div className="panel-header panel-header-inline">
              <div>
                <h2>配置中心</h2>
                <p>覆盖模型、重排序、分词与工作区配置，并支持校验、保存、应用。</p>
              </div>
              <div className="action-row">
                <button className="secondary-button" onClick={() => loadConfig(true)} disabled={configState.saving}>重新加载</button>
                <button className="secondary-button" onClick={() => handleConfigAction('validate')} disabled={configState.saving}>校验配置</button>
                <button className="secondary-button" onClick={() => handleConfigAction('save')} disabled={configState.saving}>保存到 .env</button>
                <button className="primary-button" onClick={() => handleConfigAction('apply')} disabled={configState.saving}>应用到运行时</button>
              </div>
            </div>
            {configState.errors.length > 0 && (
              <div className="error-box">
                {configState.errors.map((item) => (
                  <div key={`${item.field}-${item.message}`}>{item.field}: {item.message}</div>
                ))}
              </div>
            )}
          </div>

          {configGroups.map((group) => (
            <div className="panel" key={group.key}>
              <div className="panel-header">
                <h2>{group.title}</h2>
                <p>{group.description}</p>
              </div>
              <div className="form-grid">
                {group.fields.map((field) => (
                  <FieldEditor key={field.key} field={field} value={configState.values[field.key]} onChange={(value) => updateConfigValue(field.key, value)} />
                ))}
              </div>
            </div>
          ))}
        </section>
      )}

      {activeTab === 'documents' && (
        <section className="panel-stack">
          <div className="panel document-workbench-panel">
            <div className="panel-header panel-header-inline document-workbench-header">
              <div>
                <h2>文档工作台</h2>
                <p>支持按状态筛选、按字段查询、分页查看和文件导入。</p>
              </div>
              <div className="action-row document-toolbar">
                <select className="text-input compact-input" value={documentState.filters.status} onChange={(event) => handleDocumentFilterChange({ status: event.target.value })}>
                  <option value="">全部状态</option>
                  {(documentState.meta?.statusOptions || []).map((option) => <option key={option} value={option}>{option}</option>)}
                </select>
                <select className="text-input compact-input" value={documentState.filters.sortDirection} onChange={(event) => handleDocumentFilterChange({ sortDirection: event.target.value })}>
                  {(documentState.meta?.sortDirectionOptions || ['desc', 'asc']).map((option) => <option key={option} value={option}>{option}</option>)}
                </select>
                <select className="text-input compact-input" value={documentState.lookupType} onChange={(event) => setDocumentState((current) => ({ ...current, lookupType: event.target.value }))}>
                  <option value="doc_id">按 Doc ID</option>
                  <option value="file_path">按文件路径</option>
                </select>
                <input className="text-input compact-input-wide" value={documentState.lookupValue} onChange={(event) => setDocumentState((current) => ({ ...current, lookupValue: event.target.value }))} placeholder={documentState.lookupType === 'file_path' ? '输入文件路径' : '输入 Doc ID'} />
                <button className="secondary-button" onClick={handleDocumentLookup} disabled={!documentState.lookupValue.trim() || documentState.loading}>查询文档</button>
                <button className="secondary-button" onClick={handleDocumentLookupReset} disabled={!documentState.activeLookupType && !documentState.lookupValue}>清除查询</button>
                <button className="secondary-button" onClick={handleDocumentTableRefresh} disabled={documentState.loading}>{documentState.loading ? '加载中...' : '刷新列表'}</button>
                <input ref={documentFileInputRef} type="file" accept=".txt,text/plain" style={{ display: 'none' }} onChange={handleDocumentFilePick} />
                <button className="primary-button" type="button" onClick={triggerDocumentFilePick}>文件导入</button>
              </div>
            </div>
            <div className="stats-inline document-stats-bar">
              <span>{documentTableSummary}</span>
              {isLookupActive ? <span className="helper-text">当前为查询结果视图</span> : null}
            </div>
            <DocumentTable documents={displayedDocuments} onDeleteRequest={handleDocumentDeleteRequest} onCopy={handleDocumentValueCopy} deletingDocId={deletingDocId} />
            <div className="action-row top-space document-pagination-row">
              <button className="secondary-button" onClick={() => handleDocumentPageChange(Math.max(1, activePagination.page - 1))} disabled={activePagination.page <= 1 || documentState.loading}>上一页</button>
              <button className="secondary-button" onClick={() => handleDocumentPageChange(Math.min(activePagination.totalPages, activePagination.page + 1))} disabled={activePagination.page >= activePagination.totalPages || documentState.loading}>下一页</button>
            </div>
          </div>


        </section>
      )}

      {activeTab === 'query' && (
        <section className={`query-workbench ${queryState.sidebarCollapsed ? 'query-workbench-sidebar-collapsed' : ''}`}>
          <aside className="panel query-sidebar">
            <div className="query-sidebar-header">
              <div>
                <h2>会话列表</h2>
                <p>使用后端会话接口加载并管理当前查询会话。</p>
              </div>
              <div className="query-sidebar-actions">
                <button className="secondary-button" type="button" onClick={() => setQueryState((current) => ({ ...current, sidebarCollapsed: !current.sidebarCollapsed }))}>
                  {queryState.sidebarCollapsed ? '展开' : '收起'}
                </button>
                {!queryState.sidebarCollapsed ? <button className="primary-button" type="button" onClick={createNewQuerySession} disabled={queryState.sessionLoading}>新建会话</button> : null}
              </div>
            </div>
            {!queryState.sidebarCollapsed ? (
              <>
                <div className="query-session-lookup">
                  <input
                    className="text-input"
                    value={queryState.sessionLookupValue}
                    onChange={(event) => setQueryState((current) => ({ ...current, sessionLookupValue: event.target.value }))}
                    placeholder="输入会话 ID 或会话名"
                    disabled={queryState.sessionLoading}
                  />
                  <div className="compact-action-row">
                    <button className="secondary-button" type="button" onClick={handleQuerySessionLookup} disabled={!String(queryState.sessionLookupValue || '').trim() || queryState.sessionLoading}>查询</button>
                    <button className="secondary-button" type="button" onClick={() => loadQuerySessions(queryState.activeSessionId)} disabled={queryState.sessionLoading}>刷新列表</button>
                  </div>
                </div>
                <div className="query-session-list">
                  {queryState.sessions.map((session) => {
                    const isActive = session.id === queryState.activeSessionId
                    const isRenaming = queryState.renamingSessionId === session.id
                    return (
                      <div key={session.id} className={isActive ? 'query-session-item query-session-item-active' : 'query-session-item'}>
                        {isRenaming ? (
                          <div className="query-session-rename">
                            <input
                              className="text-input"
                              value={queryState.renamingTitle}
                              onChange={(event) => setQueryState((current) => ({ ...current, renamingTitle: event.target.value }))}
                              onKeyDown={(event) => {
                                if (event.key === 'Enter') {
                                  event.preventDefault()
                                  handleQuerySessionRenameSave(session.id)
                                }
                                if (event.key === 'Escape') {
                                  event.preventDefault()
                                  handleQuerySessionRenameCancel()
                                }
                              }}
                              autoFocus
                            />
                            <div className="compact-action-row">
                              <button className="text-button" type="button" onClick={() => handleQuerySessionRenameSave(session.id)}>保存</button>
                              <button className="text-button" type="button" onClick={handleQuerySessionRenameCancel}>取消</button>
                            </div>
                          </div>
                        ) : (
                          <>
                            <button className="query-session-main" type="button" onClick={() => handleQuerySessionSwitch(session.id)} disabled={queryState.sessionLoading}>
                              <span className="query-session-title">{session.title || '新会话'}</span>
                              <span className="query-session-preview">{getSessionPreview(session)}</span>
                              <span className="query-session-meta">{session.id} · {formatDateTime(session.updatedAt)} · {session.messages.length} 条消息</span>
                            </button>
                            <div className="query-session-actions compact-action-row">
                              <button className="text-button" type="button" onClick={() => handleQuerySessionRenameStart(session)} disabled={queryState.sessionLoading}>重命名</button>
                              <button className="text-button danger-text" type="button" onClick={() => handleQuerySessionDeleteRequest(session.id)} disabled={queryState.sessionLoading || queryDeletingSessionId === session.id}>{queryDeletingSessionId === session.id ? '删除中...' : '删除'}</button>
                            </div>
                          </>
                        )}
                      </div>
                    )
                  })}
                </div>
              </>
            ) : (
              <div className="query-sidebar-collapsed-actions">
                <button className="primary-button" type="button" onClick={createNewQuerySession} disabled={queryState.sessionLoading}>+</button>
              </div>
            )}
          </aside>

          <div className="panel query-chat-panel">
            <div className="panel-header panel-header-inline">
              <div>
                <h2>{activeQuerySession?.title || '查询工作台'}</h2>
                <p>聊天式多轮问答，自动维护消息流与当前会话上下文。</p>
              </div>
              <div className="action-row">
                <button className="secondary-button" type="button" onClick={loadQueryMeta} disabled={queryState.loading || queryState.sessionLoading}>刷新默认设置</button>
                <button className="secondary-button" type="button" onClick={resetActiveQuerySettings} disabled={queryState.loading || queryState.sessionLoading || !activeQuerySession}>重置当前会话设置</button>
              </div>
            </div>

            <div className="query-chat-meta">
              <span className="status-pill">工作区：{workspaceState.summary?.workspace || '-'}</span>
              <span className="status-pill">会话：{activeQuerySession?.id || '-'}</span>
              <span className="status-pill">模式：{activeQuerySession?.form.mode || queryState.defaults.mode}</span>
              <span className={`status-pill ${queryState.loading || queryState.sessionLoading ? 'status-processing' : 'status-success'}`}>{queryState.loading ? '回答生成中' : queryState.sessionLoading ? '会话同步中' : '就绪'}</span>
            </div>

            <div className="query-message-list" ref={queryMessageListRef}>
              {activeQuerySession?.messages.length ? (
                activeQuerySession.messages.map((message) => (
                  <div key={message.id} className={`query-message-row query-message-row-${message.role}`}>
                    <div className={`query-message-bubble query-message-bubble-${message.role} ${message.status === 'error' ? 'query-message-bubble-error' : ''}`}>
                      <div className="query-message-header">
                        <span className="query-message-role">{message.role === 'user' ? '用户' : '助手'}</span>
                        <span className="query-message-time">{formatDateTime(message.createdAt)}</span>
                        {message.status === 'streaming' ? <span className="query-message-status">流式输出中...</span> : null}
                        {message.status === 'pending' ? <span className="query-message-status">等待响应...</span> : null}
                        {message.status === 'error' ? <span className="query-message-status">请求失败</span> : null}
                      </div>
                      <pre>{message.content || (message.status === 'streaming' ? '正在生成...' : ' ')}</pre>
                    </div>
                  </div>
                ))
              ) : (
                <div className="query-empty-state">
                  <h3>开始一个新会话</h3>
                  <p>在下方输入问题后发送，消息会按聊天流持续展示。</p>
                </div>
              )}
            </div>

            <form className="query-input-panel" onSubmit={handleQuerySubmit}>
              <textarea
                className="text-area query-input-textarea"
                rows={4}
                value={activeQuerySession ? activeQuerySession.draft : queryState.standaloneDraft}
                onChange={(event) => updateActiveQueryDraft(event.target.value)}
                onKeyDown={handleQueryDraftKeyDown}
                placeholder="输入你的问题，按 Enter 发送，Shift + Enter 换行"
                disabled={queryState.loading || queryState.sessionLoading}
              />
              <div className="query-input-toolbar">
                <span className="query-input-tip">当前会话消息数：{activeQuerySession?.messages.length || 0}</span>
                <button className="primary-button" type="submit" disabled={queryState.loading || queryState.sessionLoading || !String(activeQuerySession ? activeQuerySession.draft : queryState.standaloneDraft).trim()}>
                  {queryState.loading ? '发送中...' : queryState.sessionLoading ? '同步中...' : '发送'}
                </button>
              </div>
            </form>
          </div>

          <aside className="panel query-advanced-panel">
            <div className="panel-header panel-header-inline">
              <div>
                <h2>高级设置</h2>
                <p>{activeQuerySession ? '这些设置只影响当前会话后续查询。' : '当前没有激活会话，下面的设置会作为新会话默认参数。'}</p>
              </div>
              <button className="secondary-button" type="button" onClick={() => setQueryState((current) => ({ ...current, advancedExpanded: !current.advancedExpanded }))} disabled={queryState.sessionLoading}>
                {queryState.advancedExpanded ? '收起' : '展开'}
              </button>
            </div>

            {queryState.advancedExpanded ? (
              <div className="form-grid query-settings-grid">
                <label>
                  查询模式
                  <select className="text-input" value={activeQuerySession?.form.mode || queryState.defaults.mode} onChange={(event) => updateActiveQueryField('mode', event.target.value)} disabled={queryState.sessionLoading || queryState.loading}>
                    {(queryMeta?.modeOptions || []).map((option) => <option key={option} value={option}>{option}</option>)}
                  </select>
                </label>
                <label>
                  响应类型
                  <select className="text-input" value={activeQuerySession?.form.response_type || queryState.defaults.response_type} onChange={(event) => updateActiveQueryField('response_type', event.target.value)} disabled={queryState.sessionLoading || queryState.loading}>
                    {(queryMeta?.responseTypeOptions || []).map((option) => <option key={option} value={option}>{option}</option>)}
                  </select>
                </label>
                <label className="checkbox-field">
                  <span>stream</span>
                  <input type="checkbox" checked={Boolean(activeQuerySession ? activeQuerySession.form.stream : queryState.defaults.stream)} onChange={(event) => updateActiveQueryField('stream', event.target.checked)} disabled={queryState.sessionLoading || queryState.loading} />
                </label>
                <label className="checkbox-field">
                  <span>enable_rerank</span>
                  <input type="checkbox" checked={Boolean(activeQuerySession ? activeQuerySession.form.enable_rerank : queryState.defaults.enable_rerank)} onChange={(event) => updateActiveQueryField('enable_rerank', event.target.checked)} disabled={queryState.sessionLoading || queryState.loading} />
                </label>
                <label className="full-width">
                  高优先关键字 JSON 数组
                  <textarea className="text-area" rows={4} value={activeQuerySession?.form.hl_keywords || queryState.defaults.hl_keywords} onChange={(event) => updateActiveQueryField('hl_keywords', event.target.value)} disabled={queryState.sessionLoading || queryState.loading} />
                </label>
                <label className="full-width">
                  低优先关键字 JSON 数组
                  <textarea className="text-area" rows={4} value={activeQuerySession?.form.ll_keywords || queryState.defaults.ll_keywords} onChange={(event) => updateActiveQueryField('ll_keywords', event.target.value)} disabled={queryState.sessionLoading || queryState.loading} />
                </label>
                <label className="full-width">
                  用户补充提示词
                  <textarea className="text-area" rows={5} value={activeQuerySession?.form.user_prompt || queryState.defaults.user_prompt} onChange={(event) => updateActiveQueryField('user_prompt', event.target.value)} disabled={queryState.sessionLoading || queryState.loading} />
                </label>
              </div>
            ) : null}
          </aside>
        </section>
      )}

      {activeTab === 'graph' && (
        <section className="panel-stack">
          <div className="panel-grid graph-panel-grid">
            <div className="panel graph-panel">
              <div className="panel-header panel-header-inline">
                <div>
                  <h2>图谱画布</h2>
                  <div className="graph-legend"><span>节点大小：连接度</span><span>线条宽度：权重</span><span>选中节点：深色描边</span><span>滚轮缩放，拖动画布</span></div>
                </div>
                <div className="toolbar-row compact-toolbar">
                  <input className="text-input" placeholder="搜索实体 / 关系 / 描述" value={graphSearch} onChange={(event) => setGraphSearch(event.target.value)} />
                  <button className="primary-button" onClick={() => loadGraph(graphSearch)} disabled={loadingGraph || submittingGraph}>筛选图谱</button>
                </div>
              </div>
              <div className="graph-toolbar">
                <div className="graph-controls">
                  <button className="secondary-button" onClick={() => updateGraphScale(graphViewport.scale * 0.88)} type="button">缩小</button>
                  <button className="secondary-button" onClick={() => updateGraphScale(graphViewport.scale * 1.12)} type="button">放大</button>
                  <button className="secondary-button" onClick={resetGraphViewport} type="button">重置视图</button>
                  <button className="secondary-button" onClick={() => loadGraph(graphSearch)} disabled={loadingGraph || submittingGraph} type="button">刷新图谱</button>
                </div>
                <span className="graph-zoom-text">缩放：{Math.round(graphViewport.scale * 100)}%</span>
              </div>
              <div className="graph-stage">
                <svg
                  ref={graphCanvasRef}
                  viewBox={`0 0 ${GRAPH_CANVAS_WIDTH} ${GRAPH_CANVAS_HEIGHT}`}
                  className={`graph-canvas ${graphDragStateRef.current ? 'graph-canvas-dragging' : ''}`}
                  role="img"
                  onWheel={handleGraphWheel}
                  onMouseDown={handleGraphPointerDown}
                  onMouseMove={handleGraphPointerMove}
                  onMouseUp={handleGraphPointerUp}
                  onMouseLeave={handleGraphPointerUp}
                  onClick={(event) => {
                    if (event.target === event.currentTarget) {
                      clearGraphSelection()
                    }
                  }}
                >
                  <g transform={`translate(${graphViewport.x} ${graphViewport.y}) scale(${graphViewport.scale})`}>
                    {renderedEdges.map((edge) => (
                      <g key={edge.id} onClick={(event) => { event.stopPropagation(); showGraphRelationDetail(edge.id) }} className="graph-edge-group">
                        <path d={edge.path} strokeWidth={Math.max(edge.strokeWidth, 10)} className="graph-edge-hitbox" />
                        <path d={edge.path} strokeWidth={edge.strokeWidth} className={edge.isActive ? 'graph-edge graph-edge-active' : edge.isDimmed ? 'graph-edge graph-edge-dimmed' : 'graph-edge'} />
                        {edge.showLabel ? (
                          <text
                            x={edge.labelX}
                            y={edge.labelY}
                            className={edge.isActive ? 'graph-edge-label graph-edge-label-active' : edge.isDimmed ? 'graph-edge-label graph-edge-label-dimmed' : 'graph-edge-label'}
                            style={{ fontSize: `${graphLabelScale.edgeFontSize}px` }}
                          >
                            {edge.labelText}
                          </text>
                        ) : null}
                      </g>
                    ))}
                    {layoutNodes.map((node) => {
                      const isEntityActive = selectedEntityName === node.entityName
                      const isRelationNeighbor = selectedRelationNeighbors.has(node.entityName)
                      const isActive = isEntityActive || isRelationNeighbor
                      const hasSelection = Boolean(selectedEntityName || selectedRelationId)
                      const isRelated = selectedEntityName ? selectedEntityNeighbors.has(node.entityName) : selectedRelationId ? isRelationNeighbor : true
                      const isHovered = hoveredEntityName === node.entityName
                      const nodeLabel = isActive ? node.entityName : truncateGraphLabel(node.entityName, graphLabelScale.nodeLabelLimit)
                      return (
                        <g
                          key={node.entityName}
                          transform={`translate(${node.x}, ${node.y})`}
                          className={isRelated ? 'graph-node-group' : 'graph-node-group graph-node-group-dimmed'}
                          onClick={(event) => { event.stopPropagation(); showGraphEntityDetail(node.entityName) }}
                          onMouseEnter={() => setHoveredEntityName(node.entityName)}
                          onMouseLeave={() => setHoveredEntityName('')}
                        >
                          <title>{node.entityName}</title>
                          <circle r={node.size} className={isActive ? 'graph-node graph-node-active' : hasSelection && !isRelated ? 'graph-node graph-node-dimmed' : 'graph-node'} />
                          <text className={isRelated ? 'graph-node-text' : 'graph-node-text graph-node-text-dimmed'} style={{ fontSize: `${graphLabelScale.nodeFontSize}px` }}>{nodeLabel}</text>
                          {isHovered && !isActive ? (
                            <text className="graph-node-tooltip" y={node.size + 24}>
                              {node.entityName}
                            </text>
                          ) : null}
                        </g>
                      )
                    })}
                  </g>
                </svg>
                {graphDetailVisible ? (
                  <div className="panel graph-detail-overlay">
                    <div className="action-row graph-detail-actions">
                      <span className="graph-detail-status">{selectedEntity ? '\u9009\u4e2d\u5b9e\u4f53' : selectedRelation ? '\u9009\u4e2d\u5173\u7cfb' : '\u8be6\u60c5\u9762\u677f'}</span>
                      <button className="secondary-button detail-close-button" type="button" onClick={() => setGraphDetailVisible(false)}>{'\u5173\u95ed'}</button>
                    </div>
                    {selectedEntity ? (
                      <div className="detail-section">
                        <div className="detail-card detail-card-rows">
                          <div className="detail-row"><span className="detail-label">{'\u5b9e\u4f53\u540d\u79f0'}</span><div className="detail-value detail-value-strong">{selectedEntity.entityName}</div></div>
                          <div className="detail-row"><span className="detail-label">{'\u5b9e\u4f53\u7c7b\u578b'}</span><div className="detail-value"><span className="tag detail-value-tag">{selectedEntity.entityType || '\u6682\u65e0'}</span></div></div>
                          <div className="detail-row detail-row-stack"><span className="detail-label">{'\u5b9e\u4f53\u63cf\u8ff0'}</span><div className="detail-value detail-value-multiline">{selectedEntity.description || '\u6682\u65e0\u63cf\u8ff0'}</div></div>
                          <div className="detail-row"><span className="detail-label">{'\u8fde\u63a5\u5ea6'}</span><div className="detail-value">{selectedEntity.degree}</div></div>
                          <div className="detail-row"><span className="detail-label">{'Source ID \u6570'}</span><div className="detail-value">{selectedEntity.sourceCount}</div></div>
                        </div>
                        <div className="action-row detail-actions"><button className="secondary-button" onClick={() => fillEntityForm(selectedEntity)}>{'\u7f16\u8f91\u5b9e\u4f53'}</button><button className="danger-button" type="button" onClick={() => handleDeleteEntityRequest(selectedEntity.entityName)} disabled={submittingGraph || deletingEntityName === selectedEntity.entityName}>{deletingEntityName === selectedEntity.entityName ? '\u5220\u9664\u4e2d...' : '\u5220\u9664\u5b9e\u4f53'}</button></div>
                      </div>
                    ) : selectedRelation ? (
                      <div className="detail-section">
                        <div className="detail-card detail-card-rows">
                          <div className="detail-row detail-row-stack"><span className="detail-label">{'\u5173\u7cfb\u5bf9'}</span><div className="detail-value detail-value-strong">{`${selectedRelation.source} \u2192 ${selectedRelation.target}`}</div></div>
                          <div className="detail-row detail-row-stack"><span className="detail-label">{'\u5173\u7cfb\u63cf\u8ff0'}</span><div className="detail-value detail-value-multiline">{selectedRelation.description || '\u6682\u65e0\u63cf\u8ff0'}</div></div>
                          <div className="detail-row"><span className="detail-label">{'\u6743\u91cd'}</span><div className="detail-value">{selectedRelation.weight}</div></div>
                          <div className="detail-row detail-row-stack"><span className="detail-label">{'\u5173\u952e\u8bcd'}</span><div className="detail-value detail-value-multiline">{selectedRelation.keywords || '\u6682\u65e0'}</div></div>
                          <div className="detail-row"><span className="detail-label">{'Source ID \u6570'}</span><div className="detail-value">{selectedRelation.sourceCount}</div></div>
                        </div>
                        <div className="action-row detail-actions"><button className="secondary-button" onClick={() => fillRelationForm(selectedRelation)}>{'\u7f16\u8f91\u5173\u7cfb'}</button><button className="danger-button" type="button" onClick={() => handleDeleteRelationRequest(selectedRelation)} disabled={submittingGraph || deletingRelationId === (selectedRelation.id || getRelationId(selectedRelation.source, selectedRelation.target))}>{deletingRelationId === (selectedRelation.id || getRelationId(selectedRelation.source, selectedRelation.target)) ? '\u5220\u9664\u4e2d...' : '\u5220\u9664\u5173\u7cfb'}</button></div>
                      </div>
                    ) : <p className="empty-text">{'\u6682\u65e0\u9009\u4e2d\u5185\u5bb9'}</p>}
                  </div>
                ) : null}
              </div>
            </div>
          </div>

          <div className="panel-grid">
            <div className="panel">
              <div className="panel-header panel-header-inline"><div><h2>实体列表</h2><p>支持搜索、定位和快速编辑。</p></div><input className="text-input" placeholder="搜索实体" value={entitySearch} onChange={(event) => { setEntitySearch(event.target.value); setEntityPagination((current) => ({ ...current, page: 1 })) }} /></div>
              <div className="stats-inline"><span>{entityTableSummary}</span></div>
              <div className="table-wrapper graph-table-wrapper"><table className="data-table document-table graph-entity-table"><thead><tr><th>名称</th><th>类型</th><th>连接度</th><th>描述</th><th>操作</th></tr></thead><tbody>{pagedEntities.map((node) => <tr key={node.entityName} className={selectedEntityName === node.entityName ? 'is-selected' : ''}><td><span className="table-multiline-ellipsis table-multiline-ellipsis-3" title={node.entityName}>{node.entityName}</span></td><td><span className="table-multiline-ellipsis table-multiline-ellipsis-3" title={node.entityType}>{node.entityType}</span></td><td>{node.degree}</td><td><span className="table-multiline-ellipsis table-multiline-ellipsis-3" title={node.description || '-'}>{node.description || '-'}</span></td><td><div className="action-row compact-action-row"><button className="text-button" onClick={() => viewEntityDetail(node)}>查看</button><button className="text-button" onClick={() => fillEntityForm(node)}>编辑</button><button className="text-button danger-text" type="button" onClick={() => handleDeleteEntityRequest(node.entityName)} disabled={submittingGraph || deletingEntityName === node.entityName}>{deletingEntityName === node.entityName ? '删除中...' : '删除'}</button></div></td></tr>)}</tbody></table>{!pagedEntities.length && <p className="empty-text">暂无实体数据</p>}</div>
              <div className="pagination-bar"><span className="helper-text">每页 {entityPagination.pageSize} 条</span><div className="pagination-controls"><button className="secondary-button" type="button" onClick={() => setEntityPagination((current) => ({ ...current, page: Math.max(1, current.page - 1) }))} disabled={entityPagination.page <= 1}>上一页</button><button className="secondary-button" type="button" onClick={() => setEntityPagination((current) => ({ ...current, page: Math.min(entityTotalPages, current.page + 1) }))} disabled={entityPagination.page >= entityTotalPages}>下一页</button></div></div>
            </div>
            <div className="panel">
              <div className="panel-header panel-header-inline"><div><h2>{entityMode === 'create' ? '创建实体' : isEntityViewMode ? '查看实体' : '编辑实体'}</h2><p>{isEntityViewMode ? '查看实体详情，如需修改可切换到编辑。' : '可修改名称、类型、描述和源信息。'}</p></div>{entityMode !== 'create' && <div className="action-row">{isEntityViewMode && <button className="secondary-button" type="button" onClick={() => setEntityMode('edit')}>切换到编辑</button>}<button className="secondary-button" type="button" onClick={() => { setEntityMode('create'); setEntityForm(emptyEntityForm) }}>切换到创建</button></div>}</div>
              <form className="form-grid" onSubmit={handleEntitySubmit}><label>实体名称<input className="text-input" value={entityForm.entity_name} onChange={(event) => setEntityForm((current) => ({ ...current, entity_name: event.target.value }))} required disabled={isEntityViewMode} /></label><label>实体类型<input className="text-input" value={entityForm.entity_type} onChange={(event) => setEntityForm((current) => ({ ...current, entity_type: event.target.value }))} disabled={isEntityViewMode} /></label><label className="full-width">描述<textarea className="text-area" value={entityForm.description} onChange={(event) => setEntityForm((current) => ({ ...current, description: event.target.value }))} rows={4} disabled={isEntityViewMode} /></label><label className="full-width">Source ID<input className="text-input" value={entityForm.source_id} onChange={(event) => setEntityForm((current) => ({ ...current, source_id: event.target.value }))} disabled={isEntityViewMode} /></label>{isEntityViewMode ? <div className="helper-text full-width">当前为查看模式。如需修改，请先切换到编辑。</div> : <div className="action-row full-width"><button className="primary-button" type="submit" disabled={submittingGraph}>{submittingGraph ? '提交中...' : entityMode === 'create' ? '创建实体' : '保存实体'}</button></div>}</form>
            </div>
          </div>

          <div className="panel-grid">
            <div className="panel">
              <div className="panel-header panel-header-inline"><div><h2>关系列表</h2><p>支持搜索、定位和快速编辑。</p></div><input className="text-input" placeholder="搜索关系" value={relationSearch} onChange={(event) => { setRelationSearch(event.target.value); setRelationPagination((current) => ({ ...current, page: 1 })) }} /></div>
              <div className="stats-inline"><span>{relationTableSummary}</span></div>
              <div className="table-wrapper graph-table-wrapper"><table className="data-table document-table graph-relation-table"><thead><tr><th>源实体</th><th>目标实体</th><th>权重</th><th>关键词</th><th>操作</th></tr></thead><tbody>{pagedRelations.map((edge) => <tr key={edge.id} className={selectedRelationId === edge.id ? 'is-selected' : ''}><td><span className="table-multiline-ellipsis table-multiline-ellipsis-2" title={edge.source}>{edge.source}</span></td><td><span className="table-multiline-ellipsis table-multiline-ellipsis-2" title={edge.target}>{edge.target}</span></td><td>{edge.weight}</td><td><span className="table-multiline-ellipsis table-multiline-ellipsis-2" title={edge.keywords || '-'}>{edge.keywords || '-'}</span></td><td><div className="action-row compact-action-row"><button className="text-button" onClick={() => viewRelationDetail(edge)}>查看</button><button className="text-button" onClick={() => fillRelationForm(edge)}>编辑</button><button className="text-button danger-text" type="button" onClick={() => handleDeleteRelationRequest(edge)} disabled={submittingGraph || deletingRelationId === (edge.id || getRelationId(edge.source, edge.target))}>{deletingRelationId === (edge.id || getRelationId(edge.source, edge.target)) ? '删除中...' : '删除'}</button></div></td></tr>)}</tbody></table>{!pagedRelations.length && <p className="empty-text">暂无关系数据</p>}</div>
              <div className="pagination-bar"><span className="helper-text">每页 {relationPagination.pageSize} 条</span><div className="pagination-controls"><button className="secondary-button" type="button" onClick={() => setRelationPagination((current) => ({ ...current, page: Math.max(1, current.page - 1) }))} disabled={relationPagination.page <= 1}>上一页</button><button className="secondary-button" type="button" onClick={() => setRelationPagination((current) => ({ ...current, page: Math.min(relationTotalPages, current.page + 1) }))} disabled={relationPagination.page >= relationTotalPages}>下一页</button></div></div>
            </div>
            <div className="panel">
              <div className="panel-header panel-header-inline"><div><h2>{relationMode === 'create' ? '创建关系' : isRelationViewMode ? '查看关系' : '编辑关系'}</h2><p>{isRelationViewMode ? '查看关系详情，如需修改可切换到编辑。' : '编辑关系描述、关键词、权重与源信息。'}</p></div>{relationMode !== 'create' && <div className="action-row">{isRelationViewMode && <button className="secondary-button" type="button" onClick={() => setRelationMode('edit')}>切换到编辑</button>}<button className="secondary-button" type="button" onClick={() => { setRelationMode('create'); setRelationForm(emptyRelationForm) }}>切换到创建</button></div>}</div>
              <form className="form-grid" onSubmit={handleRelationSubmit}><label>源实体<input className="text-input" value={relationForm.source_entity} onChange={(event) => setRelationForm((current) => ({ ...current, source_entity: event.target.value }))} required disabled={isRelationViewMode} /></label><label>目标实体<input className="text-input" value={relationForm.target_entity} onChange={(event) => setRelationForm((current) => ({ ...current, target_entity: event.target.value }))} required disabled={isRelationViewMode} /></label><label className="full-width">描述<textarea className="text-area" value={relationForm.description} onChange={(event) => setRelationForm((current) => ({ ...current, description: event.target.value }))} rows={4} disabled={isRelationViewMode} /></label><label>关键词<input className="text-input" value={relationForm.keywords} onChange={(event) => setRelationForm((current) => ({ ...current, keywords: event.target.value }))} disabled={isRelationViewMode} /></label><label>权重<input className="text-input" type="number" min="0" step="0.1" value={relationForm.weight} onChange={(event) => setRelationForm((current) => ({ ...current, weight: event.target.value }))} disabled={isRelationViewMode} /></label><label className="full-width">Source ID<input className="text-input" value={relationForm.source_id} onChange={(event) => setRelationForm((current) => ({ ...current, source_id: event.target.value }))} disabled={isRelationViewMode} /></label>{isRelationViewMode ? <div className="helper-text full-width">当前为查看模式。如需修改，请先切换到编辑。</div> : <div className="action-row full-width"><button className="primary-button" type="submit" disabled={submittingGraph}>{submittingGraph ? '提交中...' : relationMode === 'create' ? '创建关系' : '保存关系'}</button></div>}</form>
            </div>
          </div>

          <div className="panel-grid">
            <div className="panel">
              <div className="panel-header"><h2>实体合并</h2><p>根据实体名称搜索，加入待合并实体后再执行合并。</p></div>
              <form className="form-grid" onSubmit={handleMergeSubmit}>
                <label className="full-width">
                  搜索实体
                  <input className="text-input" placeholder="输入实体名称实时搜索" value={mergeForm.search} onChange={(event) => setMergeForm((current) => ({ ...current, search: event.target.value }))} />
                </label>
                <div className="full-width merge-search-results">
                  {mergeForm.search.trim() ? (
                    mergeSearchResults.length ? (
                      mergeSearchResults.map((node) => (
                        <div key={node.entityName} className="merge-search-item">
                          <span className="merge-search-name" title={node.entityName}>{node.entityName}</span>
                          <button type="button" className="merge-search-add" onClick={() => addMergeSource(node.entityName)}>+</button>
                        </div>
                      ))
                    ) : (
                      <div className="empty-text">未搜索到匹配实体</div>
                    )
                  ) : (
                    <div className="helper-text">输入实体名称后，将在下方实时显示搜索结果。</div>
                  )}
                </div>
                <div className="full-width">
                  <div className="merge-selected-header">待合并实体</div>
                  <div className="selectable-list">
                    {mergeForm.source_entities.length ? (
                      mergeForm.source_entities.map((entityName) => (
                        <button type="button" key={entityName} className="select-chip select-chip-active" onClick={() => removeMergeSource(entityName)}>
                          {entityName} ×
                        </button>
                      ))
                    ) : (
                      <span className="empty-text">尚未添加待合并实体</span>
                    )}
                  </div>
                </div>
                <label>目标实体<input className="text-input" value={mergeForm.target_entity} onChange={(event) => setMergeForm((current) => ({ ...current, target_entity: event.target.value }))} required /></label><label>目标类型<input className="text-input" value={mergeForm.entity_type} onChange={(event) => setMergeForm((current) => ({ ...current, entity_type: event.target.value }))} /></label><label className="full-width">目标描述<textarea className="text-area" rows={4} value={mergeForm.description} onChange={(event) => setMergeForm((current) => ({ ...current, description: event.target.value }))} /></label><label className="full-width">目标 Source ID<input className="text-input" value={mergeForm.source_id} onChange={(event) => setMergeForm((current) => ({ ...current, source_id: event.target.value }))} /></label><div className="action-row full-width"><button className="primary-button" type="submit" disabled={submittingGraph || mergeForm.source_entities.length < 2}>{submittingGraph ? '合并中...' : '执行实体合并'}</button></div></form>
            </div>
          </div>
        </section>
      )}

      {queryDeleteTarget ? (
        <div className="confirm-overlay" onClick={handleQuerySessionDeleteCancel}>
          <div className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="query-delete-confirm-title" onClick={(event) => event.stopPropagation()}>
            <h3 id="query-delete-confirm-title">确认删除会话</h3>
            <p>确认删除会话 {queryDeleteTarget} 吗？此操作不可恢复。</p>
            <div className="confirm-actions">
              <button className="secondary-button" type="button" onClick={handleQuerySessionDeleteCancel} disabled={Boolean(queryDeletingSessionId)}>取消</button>
              <button className="danger-button" type="button" onClick={handleQuerySessionDeleteConfirm} disabled={Boolean(queryDeletingSessionId)}>{queryDeletingSessionId ? '删除中...' : '确认删除'}</button>
            </div>
          </div>
        </div>
      ) : null}

      {documentDeleteTarget ? (
        <div className="confirm-overlay" onClick={handleDocumentDeleteCancel}>
          <div className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="document-delete-confirm-title" onClick={(event) => event.stopPropagation()}>
            <h3 id="document-delete-confirm-title">确认删除文档</h3>
            <p>确认删除文档 {documentDeleteTarget} 吗？此操作不可恢复。</p>
            <div className="confirm-actions">
              <button className="secondary-button" type="button" onClick={handleDocumentDeleteCancel} disabled={Boolean(deletingDocId)}>取消</button>
              <button className="danger-button" type="button" onClick={handleDocumentDeleteConfirm} disabled={Boolean(deletingDocId)}>{deletingDocId ? '删除中...' : '确认删除'}</button>
            </div>
          </div>
        </div>
      ) : null}

      {entityDeleteTarget ? (
        <div className="confirm-overlay" onClick={handleDeleteEntityCancel}>
          <div className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="entity-delete-confirm-title" onClick={(event) => event.stopPropagation()}>
            <h3 id="entity-delete-confirm-title">确认删除实体</h3>
            <p>确认删除实体 {entityDeleteTarget} 吗？此操作不可恢复。</p>
            <div className="confirm-actions">
              <button className="secondary-button" type="button" onClick={handleDeleteEntityCancel} disabled={Boolean(deletingEntityName)}>取消</button>
              <button className="danger-button" type="button" onClick={handleDeleteEntityConfirm} disabled={Boolean(deletingEntityName)}>{deletingEntityName ? '删除中...' : '确认删除'}</button>
            </div>
          </div>
        </div>
      ) : null}

      {relationDeleteTarget ? (
        <div className="confirm-overlay" onClick={handleDeleteRelationCancel}>
          <div className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="relation-delete-confirm-title" onClick={(event) => event.stopPropagation()}>
            <h3 id="relation-delete-confirm-title">确认删除关系</h3>
            <p>确认删除关系 {relationDeleteTarget.source} → {relationDeleteTarget.target} 吗？此操作不可恢复。</p>
            <div className="confirm-actions">
              <button className="secondary-button" type="button" onClick={handleDeleteRelationCancel} disabled={Boolean(deletingRelationId)}>取消</button>
              <button className="danger-button" type="button" onClick={handleDeleteRelationConfirm} disabled={Boolean(deletingRelationId)}>{deletingRelationId ? '删除中...' : '确认删除'}</button>
            </div>
          </div>
        </div>
      ) : null}

    </div>
  )
}
