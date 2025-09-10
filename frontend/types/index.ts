// Database Types
export type DBType = 'postgres' | 'db2'

export type ColumnRole = 'time' | 'metric' | 'dimension' | 'id'

// API Response Types
export interface DBConnection {
  id: number
  owner_id: string
  type: DBType
  host: string
  port: number
  database: string
  ro_user: string
  created_at: string
  meta: Record<string, any>
}

export interface CatalogTable {
  schema: string
  table: string
  comment?: string
  tags: Record<string, any>
  user_modified: boolean
  ai_suggested: boolean
  selected: boolean
}

export interface CatalogColumn {
  schema: string
  table: string
  column: string
  dtype: string
  comment?: string
  role?: ColumnRole
  synonyms: string[]
  user_modified: boolean
  ai_suggested: boolean
  selected: boolean
}

export interface CatalogJoin {
  id?: number
  from_schema: string
  from_table: string
  from_col: string
  to_schema: string
  to_table: string
  to_col: string
  join_type: 'INNER' | 'LEFT' | 'RIGHT' | 'FULL OUTER' | 'CROSS'
  cardinality?: string
  note?: string
  approved: boolean
}

export interface CatalogScanResponse {
  version: number
  version_id: number  // Phase 3: 임베딩 생성 시 필요
  tables: CatalogTable[]
  columns: CatalogColumn[]
  joins: CatalogJoin[]
}

export interface Bot {
  id: number
  owner_id: string
  name: string
  description?: string
  db_conn_id: number
  enabled_features: string[]
  model_profile: Record<string, any>
  guards: Record<string, any>
  embed_mode: string
  embed_key?: string
  embed_url: string
  created_at: string
}

export interface QueryResponse {
  id: number
  question: string
  answer?: string
  table?: Array<Record<string, any>>
  chart?: Record<string, any>
  forecast?: Record<string, any>
  evidence: Record<string, any>
  meta: Record<string, any>
  status: string
  latency_ms: number
} 