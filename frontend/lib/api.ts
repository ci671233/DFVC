import axios from 'axios'
import { API_BASE_URL } from './utils'
import type { DBConnection, CatalogScanResponse, Bot, QueryResponse, CatalogJoin } from '@/types'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// DB Connections
export const createDBConnection = async (data: {
  type: 'postgres' | 'db2'
  host: string
  database: string
  ro_user: string
  ro_password: string
  meta?: Record<string, any>
}): Promise<DBConnection> => {
  const response = await api.post('/db-connections', data)
  return response.data
}

export const getDBConnections = async (): Promise<DBConnection[]> => {
  const response = await api.get('/db-connections')
  return response.data
}

// Catalog
export const scanCatalog = async (dbConnId: number, botId?: number): Promise<CatalogScanResponse> => {
  const params = new URLSearchParams({ db_conn_id: dbConnId.toString() })
  if (botId) {
    params.append('bot_id', botId.toString())
  }
  const response = await api.post(`/catalog/scan?${params}`)
  return response.data
}

export const getCatalog = async (dbConnId: number, botId?: number): Promise<CatalogScanResponse> => {
  const params = botId ? `?bot_id=${botId}` : ''
  const response = await api.get(`/catalog/${dbConnId}${params}`)
  return response.data
}

export const updateCatalog = async (versionId: number, data: any) => {
  const response = await api.patch(`/catalog/${versionId}`, data)
  return response.data
}

// Bots
export const createBot = async (data: {
  name: string
  description?: string
  db_conn_id: number
  enabled_features?: string[]
  model_profile?: Record<string, any>
  guards?: Record<string, any>
  embed_mode?: string
}): Promise<Bot> => {
  const response = await api.post('/bots', data)
  return response.data
}

export const getBots = async (): Promise<Bot[]> => {
  const response = await api.get('/bots')
  return response.data
}

export const getBot = async (botId: number): Promise<Bot> => {
  const response = await api.get(`/bots/${botId}`)
  return response.data
}

export const deleteBot = async (botId: number): Promise<void> => {
  await api.delete(`/bots/${botId}`)
}

// 카탈로그 선택 상태 및 메타데이터 업데이트
export const updateCatalogSelection = async (
  dbConnId: number,
  botId: number | undefined,
  selection: {
    tables?: Array<Record<string, any>>  // 메타데이터 포함 가능
    columns?: Array<Record<string, any>>  // 메타데이터 포함 가능
  }
): Promise<void> => {
  const params = botId ? `?bot_id=${botId}` : ''
  await api.patch(`/catalog/${dbConnId}/selection${params}`, selection)
}

// Join management
export const addCatalogJoin = async (dbConnId: number, botId: number | undefined, joinData: CatalogJoin): Promise<{join_id: number}> => {
  const params = botId ? `?bot_id=${botId}` : ''
  const response = await api.post(`/catalog/${dbConnId}/joins${params}`, joinData)
  return response.data
}

export const updateCatalogJoin = async (dbConnId: number, botId: number | undefined, joinId: number, joinData: CatalogJoin): Promise<void> => {
  const params = botId ? `?bot_id=${botId}` : ''
  await api.put(`/catalog/${dbConnId}/joins/${joinId}${params}`, joinData)
}

export const deleteCatalogJoin = async (dbConnId: number, botId: number | undefined, joinId: number): Promise<void> => {
  const params = botId ? `?bot_id=${botId}` : ''
  await api.delete(`/catalog/${dbConnId}/joins/${joinId}${params}`)
}

export const updateBotSettings = async (botId: number, data: {
  enabled_features?: string[]
  model_profile?: Record<string, any>
  guards?: Record<string, any>
  embed_mode?: string
}) => {
  const response = await api.patch(`/bots/${botId}/settings`, data)
  return response.data
}

// Phase 4: Model Hub APIs
export const getModelsByRole = async (role: string) => {
  const response = await api.get(`/models/roles/${role}`)
  return response.data
}

export const getDefaultModelProfile = async () => {
  const response = await api.get(`/models/profile/default`)
  return response.data
}

export const validateModelProfile = async (profile: Record<string, string>) => {
  const response = await api.post(`/models/profile/validate`, profile)
  return response.data
}

export const testModel = async (modelId: string, messages: any[] = []) => {
  const response = await api.post(`/models/test/${modelId}`, { messages })
  return response.data
}

export const saveApiKey = async (provider: string, apiKey: string) => {
  const response = await api.post(`/models/credentials/${provider}`, { api_key: apiKey })
  return response.data
}

export const getProvidersStatus = async () => {
  const response = await api.get(`/models/providers/status`)
  return response.data
}

export const queryBot = async (botId: number, data: {
  question: string
  preview?: boolean
}): Promise<QueryResponse> => {
  const response = await api.post(`/bots/${botId}/query`, data)
  return response.data
}

// Phase 3: BGE-M3 Embedding APIs

export const generateCatalogEmbeddings = async (dbConnId: number, botId?: number): Promise<{
  message: string
  version_id: number
  db_conn_id: number
  bot_id: number | null
  generated: { tables: number; columns: number }
}> => {
  const params = botId ? `?bot_id=${botId}` : ''
  const response = await api.post(`/catalog/${dbConnId}/embeddings/generate${params}`)
  return response.data
}

export const searchCatalog = async (
  dbConnId: number,
  query: string,
  options: {
    botId?: number
    tableLimit?: number
    columnLimit?: number
  } = {}
): Promise<{
  query: string
  version_id: number
  tables: Array<{
    schema: string
    table: string
    content: string
    column_count: number
    has_primary_key: boolean
    similarity: number
  }>
  columns: Array<{
    schema: string
    table: string
    column: string
    content: string
    role: string | null
    data_type: string
    is_primary_key: boolean
    is_foreign_key: boolean
    synonyms_count: number
    similarity: number
    role_weight: number
  }>
  total_results: number
}> => {
  const params = new URLSearchParams()
  params.append('query', query)
  
  if (options.botId) params.append('bot_id', options.botId.toString())
  if (options.tableLimit) params.append('table_limit', options.tableLimit.toString())
  if (options.columnLimit) params.append('column_limit', options.columnLimit.toString())
  
  const response = await api.get(`/catalog/${dbConnId}/search?${params}`)
  return response.data
}

export const getEmbeddingStatus = async (dbConnId: number, botId?: number): Promise<{
  version_id: number
  db_conn_id: number
  bot_id: number | null
  embedding_model: string
  embeddings: {
    tables: { generated: number; total: number }
    columns: { generated: number; total: number }
  }
  ready: boolean
}> => {
  const params = botId ? `?bot_id=${botId}` : ''
  const response = await api.get(`/catalog/${dbConnId}/embeddings/status${params}`)
  return response.data
}

// Chatbot
export const queryChatbot = async (botId: number, question: string, preview: boolean = false): Promise<QueryResponse> => {
  const response = await api.post(`/bots/${botId}/query`, {
    question,
    preview
  })
  return response.data
} 