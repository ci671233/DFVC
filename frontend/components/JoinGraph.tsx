'use client'

import { useState, useEffect, useRef } from 'react'
import { CatalogScanResponse, CatalogJoin, CatalogTable, CatalogColumn } from '@/types'
import { addCatalogJoin, updateCatalogJoin, deleteCatalogJoin } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

interface JoinGraphProps {
  catalog: CatalogScanResponse | null
  dbConnId: number
  botId?: number
  onUpdate?: () => void
}

interface TablePosition {
  x: number
  y: number
  width: number
  height: number
}

interface JoinConnection {
  from: { table: string, column: string, x: number, y: number }
  to: { table: string, column: string, x: number, y: number }
  join: CatalogJoin
}

export default function JoinGraph({ catalog, dbConnId, botId, onUpdate }: JoinGraphProps) {
  const [tablePositions, setTablePositions] = useState<Record<string, TablePosition>>({})
  const [selectedTables, setSelectedTables] = useState<CatalogTable[]>([])
  const [selectedColumns, setSelectedColumns] = useState<CatalogColumn[]>([])
  const [joins, setJoins] = useState<CatalogJoin[]>([])
  const [showAddJoinModal, setShowAddJoinModal] = useState(false)
  const [editingJoin, setEditingJoin] = useState<CatalogJoin | null>(null)
  const [draggedTable, setDraggedTable] = useState<string | null>(null)
  const [dragOffset, setDragOffset] = useState({ x: 0, y: 0 })
  
  const graphRef = useRef<HTMLDivElement>(null)
  const svgRef = useRef<SVGSVGElement>(null)

  useEffect(() => {
    if (catalog) {
      setSelectedTables(catalog.tables.filter(t => t.selected))
      setSelectedColumns(catalog.columns.filter(c => c.selected))
      setJoins(catalog.joins || [])
      initializeTablePositions(catalog.tables.filter(t => t.selected))
    }
  }, [catalog])

  const initializeTablePositions = (tables: CatalogTable[]) => {
    const positions: Record<string, TablePosition> = {}
    const gridCols = Math.ceil(Math.sqrt(tables.length))
    
    tables.forEach((table, index) => {
      const tableKey = `${table.schema}.${table.table}`
      const row = Math.floor(index / gridCols)
      const col = index % gridCols
      
      positions[tableKey] = {
        x: 50 + col * 320,
        y: 50 + row * 280,
        width: 280,
        height: 200
      }
    })
    
    setTablePositions(positions)
  }

  const getTableColumns = (schema: string, tableName: string) => {
    return selectedColumns.filter(col => 
      col.schema === schema && col.table === tableName
    )
  }

  const handleTableDragStart = (e: React.MouseEvent, tableKey: string) => {
    const rect = e.currentTarget.getBoundingClientRect()
    setDraggedTable(tableKey)
    setDragOffset({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top
    })
  }

  const handleTableDrag = (e: React.MouseEvent) => {
    if (!draggedTable || !graphRef.current) return
    
    const graphRect = graphRef.current.getBoundingClientRect()
    const newX = e.clientX - graphRect.left - dragOffset.x
    const newY = e.clientY - graphRect.top - dragOffset.y
    
    setTablePositions(prev => ({
      ...prev,
      [draggedTable]: {
        ...prev[draggedTable],
        x: Math.max(0, newX),
        y: Math.max(0, newY)
      }
    }))
  }

  const handleTableDragEnd = () => {
    setDraggedTable(null)
    setDragOffset({ x: 0, y: 0 })
  }

  const calculateJoinConnections = (): JoinConnection[] => {
    return joins.map(join => {
      const fromTableKey = `${join.from_schema}.${join.from_table}`
      const toTableKey = `${join.to_schema}.${join.to_table}`
      
      const fromPos = tablePositions[fromTableKey]
      const toPos = tablePositions[toTableKey]
      
      if (!fromPos || !toPos) return null
      
      // 컬럼의 위치 정확히 계산
      const fromColumns = getTableColumns(join.from_schema, join.from_table)
      const toColumns = getTableColumns(join.to_schema, join.to_table)
      
      const fromColIndex = fromColumns.findIndex(col => col.column === join.from_col)
      const toColIndex = toColumns.findIndex(col => col.column === join.to_col)
      
      // 헤더 높이(40px) + 컬럼 높이(24px) + 컬럼 중앙(12px)
      const fromY = fromPos.y + 40 + (fromColIndex >= 0 ? (fromColIndex * 24) + 12 : 12)
      const toY = toPos.y + 40 + (toColIndex >= 0 ? (toColIndex * 24) + 12 : 12)
      
      return {
        from: {
          table: fromTableKey,
          column: join.from_col,
          x: fromPos.x + fromPos.width, // 테이블 오른쪽에서 시작
          y: fromY
        },
        to: {
          table: toTableKey,
          column: join.to_col,
          x: toPos.x, // 테이블 왼쪽으로 연결
          y: toY
        },
        join
      }
    }).filter(Boolean) as JoinConnection[]
  }

  const handleAddJoin = async (joinData: Omit<CatalogJoin, 'id'>) => {
    if (!catalog) return
    
    try {
      const result = await addCatalogJoin(dbConnId, botId, joinData as CatalogJoin)
      setJoins(prev => [...prev, { ...joinData, id: result.join_id } as CatalogJoin])
      setShowAddJoinModal(false)
      onUpdate?.()
    } catch (error) {
      console.error('Failed to add join:', error)
    }
  }

  const handleUpdateJoin = async (joinData: CatalogJoin) => {
    if (!catalog || !joinData.id) return
    
    try {
      await updateCatalogJoin(dbConnId, botId, joinData.id, joinData)
      setJoins(prev => prev.map(j => j.id === joinData.id ? joinData : j))
      setEditingJoin(null)
      onUpdate?.()
    } catch (error) {
      console.error('Failed to update join:', error)
    }
  }

  const handleDeleteJoin = async (joinId: number) => {
    if (!catalog) return
    
    try {
      await deleteCatalogJoin(dbConnId, botId, joinId)
      setJoins(prev => prev.filter(j => j.id !== joinId))
      onUpdate?.()
    } catch (error) {
      console.error('Failed to delete join:', error)
    }
  }

  if (!catalog) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-8">
          <div className="text-center">
            <p className="text-gray-600">카탈로그 데이터가 없습니다.</p>
            <p className="text-sm text-gray-500 mt-1">먼저 데이터베이스를 스캔해주세요.</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (selectedTables.length === 0) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-8">
          <div className="text-center">
            <p className="text-gray-600">선택된 테이블이 없습니다.</p>
            <p className="text-sm text-gray-500 mt-1">먼저 테이블을 선택해주세요.</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  const joinConnections = calculateJoinConnections()

  return (
    <div className="space-y-4 min-h-screen">
      {/* 헤더 */}
      <Card>
        <CardHeader>
          <div className="flex justify-between items-center">
            <div>
              <CardTitle>조인 그래프</CardTitle>
              <CardDescription>
                선택된 테이블 간의 조인 관계를 시각적으로 관리합니다.
              </CardDescription>
            </div>
            <div className="flex gap-2">
              <Button 
                onClick={() => setShowAddJoinModal(true)}
                disabled={selectedTables.length < 2}
              >
                조인 추가
              </Button>
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* 그래프 영역 */}
      <Card>
        <CardContent className="p-0">
          <div 
            ref={graphRef}
            className="relative bg-gray-50 h-[900px] overflow-auto"
            onMouseMove={handleTableDrag}
            onMouseUp={handleTableDragEnd}
            onMouseLeave={handleTableDragEnd}
          >
            {/* SVG for join connections */}
            <svg
              ref={svgRef}
              className="absolute inset-0 w-full h-full pointer-events-none"
              style={{ zIndex: 1 }}
            >
              {joinConnections.map((connection, index) => (
                <g key={index}>
                  {/* Join line */}
                  <path
                    d={`M ${connection.from.x} ${connection.from.y} 
                        C ${connection.from.x + 50} ${connection.from.y} 
                          ${connection.to.x - 50} ${connection.to.y} 
                          ${connection.to.x} ${connection.to.y}`}
                    stroke="#3b82f6"
                    strokeWidth="2"
                    fill="none"
                    markerEnd="url(#arrowhead)"
                  />
                  {/* Join type label */}
                  <text
                    x={(connection.from.x + connection.to.x) / 2}
                    y={(connection.from.y + connection.to.y) / 2 - 5}
                    className="fill-blue-600 text-xs font-medium"
                    textAnchor="middle"
                  >
                    {connection.join.join_type}
                  </text>
                </g>
              ))}
              {/* Arrow marker definition */}
              <defs>
                <marker
                  id="arrowhead"
                  markerWidth="10"
                  markerHeight="7"
                  refX="9"
                  refY="3.5"
                  orient="auto"
                >
                  <polygon
                    points="0 0, 10 3.5, 0 7"
                    fill="#3b82f6"
                  />
                </marker>
              </defs>
            </svg>

            {/* Tables */}
            {selectedTables.map((table) => {
              const tableKey = `${table.schema}.${table.table}`
              const position = tablePositions[tableKey]
              const tableColumns = getTableColumns(table.schema, table.table)
              
              if (!position) return null

              return (
                <div
                  key={tableKey}
                  className="absolute bg-white border-2 border-gray-300 rounded-lg shadow-lg cursor-move"
                  style={{
                    left: position.x,
                    top: position.y,
                    width: position.width,
                    zIndex: 2
                  }}
                  onMouseDown={(e) => handleTableDragStart(e, tableKey)}
                >
                  {/* Table header */}
                  <div className="bg-blue-100 px-3 py-2 border-b border-gray-200 rounded-t-lg">
                    <h3 className="font-semibold text-blue-900">
                      📋 {table.table}
                    </h3>
                    <p className="text-xs text-blue-700">{table.schema}</p>
                  </div>
                  
                  {/* Columns list */}
                  <div className="max-h-40 overflow-y-auto">
                    {tableColumns.length > 0 ? (
                      tableColumns.map((column, index) => {
                        // 이 컬럼이 조인에 참여하는지 확인
                        const isJoinColumn = joins.some(join => 
                          (join.from_schema === column.schema && join.from_table === column.table && join.from_col === column.column) ||
                          (join.to_schema === column.schema && join.to_table === column.table && join.to_col === column.column)
                        )
                        
                        return (
                          <div 
                            key={`${column.schema}.${column.table}.${column.column}`}
                            className={`px-3 py-1 text-sm border-b border-gray-100 last:border-b-0 hover:bg-gray-50 relative ${
                              isJoinColumn ? 'bg-blue-50 border-l-4 border-l-blue-400' : ''
                            }`}
                          >
                            <div className="flex items-center justify-between">
                              <span className={`font-medium ${isJoinColumn ? 'text-blue-800' : ''}`}>
                                {isJoinColumn && '🔗 '}{column.column}
                              </span>
                              <span className="text-xs text-gray-500">{column.dtype}</span>
                            </div>
                            {column.role && (
                              <span className={`inline-block px-1 py-0.5 text-xs rounded mt-1 ${
                                column.role === 'time' ? 'bg-blue-100 text-blue-800' :
                                column.role === 'metric' ? 'bg-green-100 text-green-800' :
                                column.role === 'dimension' ? 'bg-purple-100 text-purple-800' :
                                'bg-gray-100 text-gray-800'
                              }`}>
                                {column.role}
                              </span>
                            )}
                            {/* 조인 포인트 표시 */}
                            {isJoinColumn && (
                              <div className="absolute right-0 top-1/2 transform -translate-y-1/2 w-2 h-2 bg-blue-500 rounded-full"></div>
                            )}
                          </div>
                        )
                      })
                    ) : (
                      <div className="px-3 py-2 text-sm text-gray-500">
                        선택된 컬럼이 없습니다
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>

      {/* 조인 목록 */}
      {joins.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>조인 관계 ({joins.length}개)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {joins.map((join) => (
                <div key={join.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex-1">
                    <div className="font-medium text-sm">
                      {join.from_schema}.{join.from_table}.{join.from_col}
                      <span className="mx-2 text-blue-600 font-bold">{join.join_type}</span>
                      {join.to_schema}.{join.to_table}.{join.to_col}
                    </div>
                    {join.note && (
                      <p className="text-xs text-gray-600 mt-1">{join.note}</p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setEditingJoin(join)}
                    >
                      편집
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => join.id && handleDeleteJoin(join.id)}
                      className="text-red-600 hover:text-red-800"
                    >
                      삭제
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* 조인 추가/편집 모달 */}
      {(showAddJoinModal || editingJoin) && (
        <JoinModal
          isOpen={showAddJoinModal || !!editingJoin}
          onClose={() => {
            setShowAddJoinModal(false)
            setEditingJoin(null)
          }}
          selectedTables={selectedTables}
          selectedColumns={selectedColumns}
          initialJoin={editingJoin}
          onSave={editingJoin ? handleUpdateJoin : handleAddJoin}
        />
      )}
    </div>
  )
}

// 조인 추가/편집 모달 컴포넌트
interface JoinModalProps {
  isOpen: boolean
  onClose: () => void
  selectedTables: CatalogTable[]
  selectedColumns: CatalogColumn[]
  initialJoin?: CatalogJoin | null
  onSave: (join: CatalogJoin) => void
}

function JoinModal({ isOpen, onClose, selectedTables, selectedColumns, initialJoin, onSave }: JoinModalProps) {
  const [fromSchema, setFromSchema] = useState(initialJoin?.from_schema || '')
  const [fromTable, setFromTable] = useState(initialJoin?.from_table || '')
  const [fromCol, setFromCol] = useState(initialJoin?.from_col || '')
  const [toSchema, setToSchema] = useState(initialJoin?.to_schema || '')
  const [toTable, setToTable] = useState(initialJoin?.to_table || '')
  const [toCol, setToCol] = useState(initialJoin?.to_col || '')
  const [joinType, setJoinType] = useState<CatalogJoin['join_type']>(initialJoin?.join_type || 'INNER')
  const [note, setNote] = useState(initialJoin?.note || '')

  const fromTableColumns = selectedColumns.filter(col => 
    col.schema === fromSchema && col.table === fromTable
  )
  const toTableColumns = selectedColumns.filter(col => 
    col.schema === toSchema && col.table === toTable
  )

  const handleSave = () => {
    if (!fromSchema || !fromTable || !fromCol || !toSchema || !toTable || !toCol) {
      alert('모든 필드를 입력해주세요.')
      return
    }

    const joinData: CatalogJoin = {
      id: initialJoin?.id,
      from_schema: fromSchema,
      from_table: fromTable,
      from_col: fromCol,
      to_schema: toSchema,
      to_table: toTable,
      to_col: toCol,
      join_type: joinType,
      note: note || undefined,
      approved: true
    }

    onSave(joinData)
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
                  <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <CardTitle>{initialJoin ? '조인 편집' : '조인 추가'}</CardTitle>
          <CardDescription>
            두 테이블 간의 조인 관계를 설정합니다.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            {/* TO 테이블 */}
            <div className="space-y-3">
              <h3 className="font-medium">TO 테이블 (왼쪽)</h3>
              
              <div>
                <Label>테이블 선택</Label>
                <select
                  value={`${toSchema}.${toTable}`}
                  onChange={(e) => {
                    const [schema, table] = e.target.value.split('.')
                    setToSchema(schema)
                    setToTable(table)
                    setToCol('') // 컬럼 초기화
                  }}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                >
                  <option value="">테이블 선택</option>
                  {selectedTables.map(table => (
                    <option key={`${table.schema}.${table.table}`} value={`${table.schema}.${table.table}`}>
                      {table.schema}.{table.table}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <Label>컬럼 선택</Label>
                <select
                  value={toCol}
                  onChange={(e) => setToCol(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  disabled={!toTable}
                >
                  <option value="">컬럼 선택</option>
                  {toTableColumns.map(column => (
                    <option key={column.column} value={column.column}>
                      {column.column} ({column.dtype})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* FROM 테이블 */}
            <div className="space-y-3">
              <h3 className="font-medium">FROM 테이블 (오른쪽)</h3>
              
              <div>
                <Label>테이블 선택</Label>
                <select
                  value={`${fromSchema}.${fromTable}`}
                  onChange={(e) => {
                    const [schema, table] = e.target.value.split('.')
                    setFromSchema(schema)
                    setFromTable(table)
                    setFromCol('') // 컬럼 초기화
                  }}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                >
                  <option value="">테이블 선택</option>
                  {selectedTables.map(table => (
                    <option key={`${table.schema}.${table.table}`} value={`${table.schema}.${table.table}`}>
                      {table.schema}.{table.table}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <Label>컬럼 선택</Label>
                <select
                  value={fromCol}
                  onChange={(e) => setFromCol(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  disabled={!fromTable}
                >
                  <option value="">컬럼 선택</option>
                  {fromTableColumns.map(column => (
                    <option key={column.column} value={column.column}>
                      {column.column} ({column.dtype})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* 조인 타입 */}
          <div>
            <Label>조인 타입</Label>
            <select
              value={joinType}
              onChange={(e) => setJoinType(e.target.value as CatalogJoin['join_type'])}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              <option value="INNER">INNER JOIN</option>
              <option value="LEFT">LEFT JOIN</option>
              <option value="RIGHT">RIGHT JOIN</option>
              <option value="FULL OUTER">FULL OUTER JOIN</option>
              <option value="CROSS">CROSS JOIN</option>
            </select>
          </div>

          {/* 노트 */}
          <div>
            <Label>메모 (선택사항)</Label>
            <Textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="조인에 대한 설명을 입력하세요"
              rows={2}
            />
          </div>

          {/* 버튼 */}
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" onClick={onClose}>
              취소
            </Button>
            <Button onClick={handleSave}>
              {initialJoin ? '수정' : '추가'}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
} 