'use client'

import { useState, useEffect } from 'react'
import { getCatalog, updateCatalogSelection } from '@/lib/api'
import { CatalogScanResponse, CatalogTable, CatalogColumn } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'

interface CatalogSelectorProps {
  dbConnId: number
  botId?: number
  onUpdate?: (catalog?: CatalogScanResponse) => void
}

interface SchemaGroup {
  schema: string
  tables: (CatalogTable & { expanded?: boolean })[]
  columns: CatalogColumn[]
  expanded: boolean
}

export default function CatalogSelector({ dbConnId, botId, onUpdate }: CatalogSelectorProps) {
  const [catalog, setCatalog] = useState<CatalogScanResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [schemaGroups, setSchemaGroups] = useState<Record<string, SchemaGroup>>({})
  const [searchTerm, setSearchTerm] = useState('')

  useEffect(() => {
    fetchCatalog()
  }, [dbConnId])

  const fetchCatalog = async () => {
    try {
      setLoading(true)
      const data = await getCatalog(dbConnId, botId)
      setCatalog(data)
      
      // 스키마별로 그룹화
      const groups: Record<string, SchemaGroup> = {}
      
      // 테이블 그룹화
      data.tables.forEach(table => {
        if (!groups[table.schema]) {
          groups[table.schema] = {
            schema: table.schema,
            tables: [],
            columns: [],
            expanded: false
          }
        }
        groups[table.schema].tables.push({ ...table, expanded: false })
      })
      
      // 컬럼 그룹화
      data.columns.forEach(column => {
        if (groups[column.schema]) {
          groups[column.schema].columns.push(column)
        }
      })
      
      setSchemaGroups(groups)
    } catch (err) {
      setError('Failed to fetch catalog')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const toggleSchema = (schema: string) => {
    setSchemaGroups(prev => ({
      ...prev,
      [schema]: {
        ...prev[schema],
        expanded: !prev[schema].expanded
      }
    }))
  }

  const toggleTable = (schema: string, tableName: string) => {
    setSchemaGroups(prev => ({
      ...prev,
      [schema]: {
        ...prev[schema],
        tables: prev[schema].tables.map(table =>
          table.table === tableName
            ? { ...table, expanded: !table.expanded }
            : table
        )
      }
    }))
  }

  const toggleSchemaSelection = async (schema: string) => {
    if (!catalog) return
    
    const schemaGroup = schemaGroups[schema]
    const hasSelectedItems = schemaGroup.tables.some(t => t.selected) || 
                            schemaGroup.columns.some(c => c.selected)
    
    const newSelected = !hasSelectedItems
    
    try {
      setSaving(true)
      
      // 스키마의 모든 테이블과 컬럼 선택/해제
      const tableUpdates = schemaGroup.tables.map(table => ({
        schema: table.schema,
        table: table.table,
        selected: newSelected
      }))
      
      const columnUpdates = schemaGroup.columns.map(column => ({
        schema: column.schema,
        table: column.table,
        column: column.column,
        selected: newSelected
      }))
      
      // API 호출
      await updateCatalogSelection(dbConnId, botId, {
        tables: tableUpdates,
        columns: columnUpdates
      })
      
      // 로컬 상태 업데이트
      const updatedGroups = {
        ...schemaGroups,
        [schema]: {
          ...schemaGroups[schema],
          tables: schemaGroups[schema].tables.map(t => ({ ...t, selected: newSelected })),
          columns: schemaGroups[schema].columns.map(c => ({ ...c, selected: newSelected }))
        }
      }
      
      setSchemaGroups(updatedGroups)
      
      // 업데이트된 카탈로그를 부모에게 전달
      if (catalog && onUpdate) {
        const updatedCatalog = {
          ...catalog,
          tables: Object.values(updatedGroups).flatMap(g => g.tables),
          columns: Object.values(updatedGroups).flatMap(g => g.columns)
        }
        onUpdate(updatedCatalog)
      }
    } catch (err) {
      console.error('Failed to update schema selection:', err)
      setError('Failed to update selection')
    } finally {
      setSaving(false)
    }
  }

  const toggleTableSelection = async (table: CatalogTable) => {
    if (!catalog) return
    
    const newSelected = !table.selected
    
    try {
      setSaving(true)
      
      // 테이블 선택 시 해당 테이블의 모든 컬럼도 함께 선택/해제
      const tableColumns = schemaGroups[table.schema].columns.filter(
        col => col.table === table.table
      )
      
      const columnUpdates = tableColumns.map(col => ({
        schema: col.schema,
        table: col.table,
        column: col.column,
        selected: newSelected
      }))
      
      // API 호출
      await updateCatalogSelection(dbConnId, botId, {
        tables: [{
          schema: table.schema,
          table: table.table,
          selected: newSelected
        }],
        columns: columnUpdates
      })
      
      // 로컬 상태 업데이트
      const updatedGroups = {
        ...schemaGroups,
        [table.schema]: {
          ...schemaGroups[table.schema],
          tables: schemaGroups[table.schema].tables.map(t => 
            t.table === table.table ? { ...t, selected: newSelected } : t
          ),
          columns: schemaGroups[table.schema].columns.map(c => 
            c.table === table.table ? { ...c, selected: newSelected } : c
          )
        }
      }
      
      setSchemaGroups(updatedGroups)
      
      // 업데이트된 카탈로그를 부모에게 전달
      if (catalog && onUpdate) {
        const updatedCatalog = {
          ...catalog,
          tables: Object.values(updatedGroups).flatMap(g => g.tables),
          columns: Object.values(updatedGroups).flatMap(g => g.columns)
        }
        onUpdate(updatedCatalog)
      }
    } catch (err) {
      console.error('Failed to update table selection:', err)
      setError('Failed to update selection')
    } finally {
      setSaving(false)
    }
  }

  const toggleColumnSelection = async (column: CatalogColumn) => {
    if (!catalog) return
    
    const newSelected = !column.selected
    
    try {
      setSaving(true)
      
      // API 호출
      await updateCatalogSelection(dbConnId, botId, {
        columns: [{
          schema: column.schema,
          table: column.table,
          column: column.column,
          selected: newSelected
        }]
      })
      
      // 로컬 상태 업데이트
      let updatedGroups = {
        ...schemaGroups,
        [column.schema]: {
          ...schemaGroups[column.schema],
          columns: schemaGroups[column.schema].columns.map(c => 
            c.table === column.table && c.column === column.column 
              ? { ...c, selected: newSelected } : c
          )
        }
      }
      
      // 컬럼 선택 시 해당 테이블도 자동 선택
      if (newSelected) {
        const tableIndex = updatedGroups[column.schema].tables.findIndex(
          t => t.table === column.table
        )
        if (tableIndex !== -1 && !updatedGroups[column.schema].tables[tableIndex].selected) {
          // 테이블이 선택되지 않았다면 선택
          updatedGroups[column.schema].tables[tableIndex] = {
            ...updatedGroups[column.schema].tables[tableIndex],
            selected: true
          }
          
          // 백엔드에도 테이블 선택 업데이트
          updateCatalogSelection(dbConnId, botId, {
            tables: [{
              schema: column.schema,
              table: column.table,
              selected: true
            }]
          }).catch(err => console.error('Failed to auto-select table:', err))
        }
      } else {
        // 컬럼 선택 해제 시, 해당 테이블의 다른 컬럼이 선택되어 있는지 확인
        const tableColumns = updatedGroups[column.schema].columns.filter(
          c => c.table === column.table
        )
        const hasSelectedColumns = tableColumns.some(c => c.selected)
        
        if (!hasSelectedColumns) {
          // 선택된 컬럼이 없으면 테이블도 선택 해제
          const tableIndex = updatedGroups[column.schema].tables.findIndex(
            t => t.table === column.table
          )
          if (tableIndex !== -1) {
            updatedGroups[column.schema].tables[tableIndex] = {
              ...updatedGroups[column.schema].tables[tableIndex],
              selected: false
            }
            
            // 백엔드에도 테이블 선택 해제 업데이트
            updateCatalogSelection(dbConnId, botId, {
              tables: [{
                schema: column.schema,
                table: column.table,
                selected: false
              }]
            }).catch(err => console.error('Failed to auto-deselect table:', err))
          }
        }
      }
      
      setSchemaGroups(updatedGroups)
      
      // 업데이트된 카탈로그를 부모에게 전달
      if (catalog && onUpdate) {
        const updatedCatalog = {
          ...catalog,
          tables: Object.values(updatedGroups).flatMap(g => g.tables),
          columns: Object.values(updatedGroups).flatMap(g => g.columns)
        }
        onUpdate(updatedCatalog)
      }
    } catch (err) {
      console.error('Failed to update column selection:', err)
      setError('Failed to update selection')
    } finally {
      setSaving(false)
    }
  }

  const getSelectedCounts = () => {
    const selectedTables = Object.values(schemaGroups).reduce(
      (count, group) => count + group.tables.filter(t => t.selected).length, 0
    )
    const selectedColumns = Object.values(schemaGroups).reduce(
      (count, group) => count + group.columns.filter(c => c.selected).length, 0
    )
    return { tables: selectedTables, columns: selectedColumns }
  }

  if (loading) return <div className="p-4">Loading catalog...</div>
  if (error) return <div className="p-4 text-red-600">Error: {error}</div>
  if (!catalog) return <div className="p-4">No catalog data</div>

  const counts = getSelectedCounts()

  return (
    <div className="space-y-6">
      {/* 헤더 */}
      <div className="flex justify-between items-center">
        <div>
          <h3 className="text-lg font-semibold">카탈로그 선택</h3>
          <p className="text-sm text-gray-600">
            봇에서 사용할 테이블과 컬럼을 선택하세요
          </p>
          <p className="text-xs text-gray-500 mt-1">
            선택됨: 테이블 {counts.tables}개, 컬럼 {counts.columns}개
          </p>
        </div>
        {saving && (
          <div className="text-blue-600 text-sm">저장 중...</div>
        )}
      </div>

      {/* 검색 */}
      <Input
        placeholder="스키마, 테이블, 컬럼명으로 검색..."
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        className="w-full"
      />

      {/* 스키마 목록 */}
      <div className="space-y-3">
        {Object.values(schemaGroups).map(group => (
          <Card key={group.schema} className="border">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <input
                    type="checkbox"
                    checked={group.tables.some(t => t.selected) || group.columns.some(c => c.selected)}
                    onChange={() => toggleSchemaSelection(group.schema)}
                    className="rounded"
                    onClick={(e) => e.stopPropagation()}
                  />
                  <div 
                    className="flex items-center cursor-pointer flex-1"
                    onClick={() => toggleSchema(group.schema)}
                  >
                    <CardTitle className="text-base">
                      📁 {group.schema}
                      <span className="ml-2 text-sm text-gray-500 font-normal">
                        ({group.tables.filter(t => t.selected).length}/{group.tables.length} 테이블, {group.columns.filter(c => c.selected).length}/{group.columns.length} 컬럼)
                      </span>
                    </CardTitle>
                  </div>
                </div>
                <span 
                  className="text-gray-400 cursor-pointer"
                  onClick={() => toggleSchema(group.schema)}
                >
                  {group.expanded ? '▼' : '▶'}
                </span>
              </div>
            </CardHeader>
            
            {group.expanded && (
              <CardContent className="pt-0">
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {group.tables.map(table => {
                    const tableColumns = group.columns.filter(c => c.table === table.table)
                    const selectedColumnsCount = tableColumns.filter(c => c.selected).length
                    
                    return (
                      <div key={`${table.schema}.${table.table}`} className="border rounded p-2">
                        <div className="flex items-center justify-between mb-1">
                          <div className="flex items-center space-x-2 flex-1">
                            <input
                              type="checkbox"
                              checked={table.selected}
                              onChange={() => toggleTableSelection(table)}
                              className="rounded"
                            />
                            <span className="text-sm font-medium">
                              📋 {table.table}
                            </span>
                            {table.comment && (
                              <span className="text-xs text-gray-500">
                                - {table.comment}
                              </span>
                            )}
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="text-xs text-gray-500">
                              {selectedColumnsCount}/{tableColumns.length} 컬럼
                            </span>
                            {tableColumns.length > 0 && (
                              <span 
                                className="text-gray-400 cursor-pointer text-xs"
                                onClick={() => toggleTable(table.schema, table.table)}
                              >
                                {table.expanded ? '▼' : '▶'}
                              </span>
                            )}
                          </div>
                        </div>
                        
                        {/* 컬럼 목록 (테이블이 펼쳐진 경우) */}
                        {table.expanded && tableColumns.length > 0 && (
                          <div className="ml-4 space-y-1 max-h-32 overflow-y-auto">
                            {tableColumns.map(column => (
                              <label 
                                key={`${column.schema}.${column.table}.${column.column}`}
                                className="flex items-center space-x-2 cursor-pointer text-xs"
                              >
                                <input
                                  type="checkbox"
                                  checked={column.selected}
                                  onChange={() => toggleColumnSelection(column)}
                                  className="rounded"
                                />
                                <span>📝 {column.column}</span>
                                <span className="text-gray-500">({column.dtype})</span>
                              </label>
                            ))}
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </CardContent>
            )}
          </Card>
        ))}
      </div>
    </div>
  )
} 