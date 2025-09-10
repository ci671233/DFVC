'use client'

import { useState, useEffect } from 'react'
import { getCatalog, updateCatalog, updateCatalogSelection } from '@/lib/api'
import { CatalogScanResponse, CatalogTable, CatalogColumn, CatalogJoin, ColumnRole } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

interface CatalogEditorProps {
  dbConnId: number
  botId?: number
  catalog?: CatalogScanResponse | null
  onUpdate?: () => void
}

export default function CatalogEditor({ dbConnId, botId, catalog: externalCatalog, onUpdate }: CatalogEditorProps) {
  const [catalog, setCatalog] = useState<CatalogScanResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'tables' | 'columns'>('tables')
  const [editingItem, setEditingItem] = useState<string | null>(null)
  const [changes, setChanges] = useState<{
    tables: Record<string, Partial<CatalogTable>>
    columns: Record<string, Partial<CatalogColumn>>
    joins: Record<string, Partial<CatalogJoin>>
  }>({
    tables: {},
    columns: {},
    joins: {}
  })
  const [synonymsText, setSynonymsText] = useState<Record<string, string>>({})

  useEffect(() => {
    fetchCatalog()
  }, [dbConnId])

  // external catalog prop이 외부에서 업데이트될 때 반영
  useEffect(() => {
    if (externalCatalog) {
      setCatalog(externalCatalog)
      setLoading(false)
      // 기존 변경사항 초기화 (새로운 카탈로그 데이터로 덮어쓰기)
      setChanges({ tables: {}, columns: {}, joins: {} })
      setEditingItem(null)
    }
  }, [externalCatalog])

  const fetchCatalog = async () => {
    try {
      setLoading(true)
      const data = await getCatalog(dbConnId, botId)
      setCatalog(data)
    } catch (err) {
      setError('Failed to fetch catalog')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleEdit = (type: 'tables' | 'columns', key: string, field: string, value: any) => {
    setChanges(prev => ({
      ...prev,
      [type]: {
        ...prev[type],
        [key]: {
          ...prev[type][key],
          [field]: value,
          user_modified: true
        }
      }
    }))
  }

  const saveChanges = async () => {
    if (!catalog) return
    
    try {
      setSaving(true)
      
      // 변경된 테이블들을 업데이트
      const tableUpdates = Object.entries(changes.tables).map(([key, changes]) => {
        const [schema, table] = key.split('.')
        return { 
          schema, 
          table, 
          ...changes,
          user_modified: true  // 사용자가 수정했음을 표시
        }
      })
      
      // 변경된 컬럼들을 업데이트  
      const columnUpdates = Object.entries(changes.columns).map(([key, changes]) => {
        const [schema, table, column] = key.split('.')
        return { 
          schema, 
          table, 
          column, 
          ...changes,
          user_modified: true  // 사용자가 수정했음을 표시
        }
      })
      
      // API 호출 (올바른 API 사용)
      await updateCatalogSelection(dbConnId, botId, {
        tables: tableUpdates,
        columns: columnUpdates
      })
      
      setChanges({ tables: {}, columns: {}, joins: {} })
      setEditingItem(null)
      
      // 카탈로그 다시 로드
      await fetchCatalog()
      onUpdate?.()
    } catch (err) {
      setError('Failed to save changes')
      console.error(err)
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-8">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-900 mx-auto"></div>
            <p className="mt-2 text-gray-600">카탈로그 로딩 중...</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-8">
          <div className="text-center">
            <p className="text-red-600">{error}</p>
            <Button onClick={fetchCatalog} className="mt-2">다시 시도</Button>
          </div>
        </CardContent>
      </Card>
    )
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

  const selectedTables = catalog.tables.filter(table => table.selected)
  const selectedColumns = catalog.columns.filter(column => column.selected)
  const hasChanges = Object.keys(changes.tables).length > 0 || Object.keys(changes.columns).length > 0

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle>카탈로그 편집</CardTitle>
            <CardDescription>
              선택된 테이블과 컬럼의 메타데이터를 편집할 수 있습니다.
            </CardDescription>
          </div>
          {hasChanges && (
            <Button onClick={saveChanges} disabled={saving}>
              {saving ? '저장 중...' : '변경사항 저장'}
            </Button>
          )}
        </div>
      </CardHeader>
      
      <CardContent>
        {/* Tab Navigation */}
        <div className="flex space-x-1 mb-6 border-b">
          <button
            onClick={() => setActiveTab('tables')}
            className={`px-4 py-2 font-medium text-sm rounded-t-lg ${
              activeTab === 'tables'
                ? 'bg-blue-50 text-blue-700 border-b-2 border-blue-700'
                : 'text-gray-500 hover:text-gray-700'
            }`}
          >
            테이블 ({selectedTables.length}/{catalog.tables.length})
          </button>
          <button
            onClick={() => setActiveTab('columns')}
            className={`px-4 py-2 font-medium text-sm rounded-t-lg ${
              activeTab === 'columns'
                ? 'bg-blue-50 text-blue-700 border-b-2 border-blue-700'
                : 'text-gray-500 hover:text-gray-700'
            }`}
          >
            컬럼 ({selectedColumns.length}/{catalog.columns.length})
          </button>
        </div>

        {/* Tables Tab */}
        {activeTab === 'tables' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-medium">
                선택된 테이블 ({selectedTables.length}/{catalog.tables.length})
              </h3>
              {selectedTables.length === 0 && (
                <p className="text-sm text-gray-500">편집할 테이블을 먼저 선택해주세요.</p>
              )}
            </div>
            
            {/* 스키마별로 그룹화 */}
            {Object.entries(
              selectedTables.reduce((acc, table) => {
                if (!acc[table.schema]) acc[table.schema] = []
                acc[table.schema].push(table)
                return acc
              }, {} as Record<string, typeof selectedTables>)
            ).map(([schema, schemaTables]) => (
              <Card key={schema} className="mb-4">
                <CardHeader className="pb-2">
                  <CardTitle className="text-lg">
                    {schema} 스키마
                    <span className="ml-2 text-sm font-normal text-gray-500">
                      ({schemaTables.length}개 테이블)
                    </span>
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <div className="space-y-3">
                    {schemaTables.map((table) => {
                      const tableKey = `${table.schema}.${table.table}`
                      const tableChanges = changes.tables[tableKey] || {}
                      const isEditing = editingItem === tableKey
                      
                      return (
                        <div key={tableKey} className="border rounded-lg p-3 bg-gray-50">
                          <div className="flex items-center justify-between mb-2">
                            <div className="flex-1">
                              <h4 className="font-medium text-gray-900">
                                📋 {table.table}
                                {(table.user_modified || tableChanges.user_modified) && (
                                  <span className="ml-2 text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">수정됨</span>
                                )}
                                {table.ai_suggested && (
                                  <span className="ml-2 text-xs bg-green-100 text-green-800 px-2 py-1 rounded">AI 제안</span>
                                )}
                              </h4>
                              {(tableChanges.comment || table.comment) && (
                                <p className="text-sm text-gray-600 mt-1">
                                  {tableChanges.comment || table.comment}
                                </p>
                              )}
                            </div>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => setEditingItem(isEditing ? null : tableKey)}
                            >
                              {isEditing ? '완료' : '편집'}
                            </Button>
                          </div>
                          
                          {isEditing && (
                            <div className="space-y-4 mt-3 pt-3 border-t">
                              <div>
                                <Label htmlFor={`comment-${tableKey}`}>설명</Label>
                                <Textarea
                                  id={`comment-${tableKey}`}
                                  value={tableChanges.comment ?? table.comment ?? ''}
                                  onChange={(e) => handleEdit('tables', tableKey, 'comment', e.target.value)}
                                  placeholder="테이블 설명을 입력하세요"
                                  rows={2}
                                />
                              </div>
                              
                              <div>
                                <Label htmlFor={`tags-${tableKey}`}>태그</Label>
                                <p className="text-xs text-gray-500 mb-2">
                                  테이블의 특성을 설명하는 태그를 선택하세요. 이 정보는 AI가 더 정확한 SQL을 생성하는데 도움이 됩니다.
                                </p>
                                <div className="space-y-3">
                                  {/* 간단하고 직관적인 태그들 */}
                                  {[
                                    { 
                                      key: 'table_type', 
                                      label: '테이블 종류', 
                                      values: [
                                        '사용자 (고객, 회원, 직원 정보)', 
                                        '거래 (주문, 결제, 판매 내역)', 
                                        '상품 (제품, 서비스, 재고)', 
                                        '지역 (주소, 지역코드, 매핑)',
                                        '로그 (접속, 이벤트, 시스템)',
                                        '코드 (분류, 상태, 설정값)',
                                        '통계 (집계, 요약, 분석)',
                                        '기타 (미분류, 임시, 테스트)'
                                      ] 
                                    },
                                    { 
                                      key: 'importance', 
                                      label: '중요도', 
                                      values: [
                                        '핵심 (자주 사용하는 주요 데이터)', 
                                        '보통 (가끔 사용하는 데이터)', 
                                        '참고용 (드물게 사용하는 데이터)'
                                      ] 
                                    },
                                                                         { 
                                       key: 'data_pattern', 
                                       label: '데이터 특성', 
                                       values: [
                                         '실시간 (계속 변경되는 데이터)', 
                                         '배치 (정기적으로 업데이트)', 
                                         '마스터 (기준정보, 드물게 변경)', 
                                         '이력 (과거 데이터, 변경 없음)',
                                         '임시 (테스트용, 일시적 사용)'
                                       ] 
                                     }
                                  ].map(tagGroup => {
                                    const currentTags = tableChanges.tags ?? table.tags ?? {}
                                    return (
                                      <div key={tagGroup.key} className="space-y-1">
                                        <div className="text-sm font-medium text-gray-700">{tagGroup.label}</div>
                                        <div className="flex flex-wrap gap-2">
                                          {tagGroup.values.map(value => {
                                            const isSelected = currentTags[tagGroup.key] === value.split(' ')[0]
                                            return (
                                              <button
                                                key={value}
                                                type="button"
                                                onClick={() => {
                                                  const newTags = { ...currentTags }
                                                  const actualValue = value.split(' ')[0]
                                                  if (isSelected) {
                                                    delete newTags[tagGroup.key]
                                                  } else {
                                                    newTags[tagGroup.key] = actualValue
                                                  }
                                                  handleEdit('tables', tableKey, 'tags', newTags)
                                                }}
                                                className={`px-3 py-1 text-sm rounded-full border transition-colors ${
                                                  isSelected 
                                                    ? 'bg-blue-100 border-blue-300 text-blue-800' 
                                                    : 'bg-gray-50 border-gray-200 text-gray-600 hover:bg-gray-100'
                                                }`}
                                              >
                                                {value}
                                              </button>
                                            )
                                          })}
                                        </div>
                                      </div>
                                    )
                                  })}
                                  
                                  {/* 선택된 태그 미리보기 */}
                                  {Object.keys(tableChanges.tags ?? table.tags ?? {}).length > 0 && (
                                    <div className="mt-2 p-2 bg-gray-50 rounded text-xs text-gray-600">
                                      <strong>선택된 태그:</strong> {JSON.stringify(tableChanges.tags ?? table.tags ?? {})}
                                    </div>
                                  )}
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Columns Tab */}
        {activeTab === 'columns' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-medium">
                선택된 컬럼 ({selectedColumns.length}/{catalog.columns.length})
              </h3>
              {selectedColumns.length === 0 && (
                <p className="text-sm text-gray-500">편집할 컬럼을 먼저 선택해주세요.</p>
              )}
            </div>
            
            {/* 스키마별로 그룹화 */}
            {Object.entries(
              selectedColumns.reduce((acc, column) => {
                if (!acc[column.schema]) acc[column.schema] = {}
                if (!acc[column.schema][column.table]) acc[column.schema][column.table] = []
                acc[column.schema][column.table].push(column)
                return acc
              }, {} as Record<string, Record<string, typeof selectedColumns>>)
            ).map(([schema, schemaTables]) => (
              <Card key={schema} className="mb-4">
                <CardHeader className="pb-2">
                  <CardTitle className="text-lg">
                    {schema} 스키마
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <div className="space-y-4">
                    {Object.entries(schemaTables).map(([tableName, tableColumns]) => (
                      <div key={`${schema}.${tableName}`} className="border rounded-lg p-3 bg-gray-50">
                        <h4 className="font-medium text-gray-900 mb-3">
                          📋 {tableName} ({tableColumns.length}개 컬럼)
                        </h4>
                        <div className="space-y-2">
                          {tableColumns.map((column) => {
                            const columnKey = `${column.schema}.${column.table}.${column.column}`
                            const columnChanges = changes.columns[columnKey] || {}
                            const isEditing = editingItem === columnKey
                            
                            return (
                              <div key={columnKey} className="border rounded p-2 bg-white">
                                <div className="flex items-center justify-between mb-1">
                                  <div className="flex-1">
                                    <h5 className="font-medium text-sm">
                                      📝 {column.column}
                                      <span className="ml-2 text-xs text-gray-500">({column.dtype})</span>
                                      {(column.user_modified || columnChanges.user_modified) && (
                                        <span className="ml-2 text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">수정됨</span>
                                      )}
                                      {column.ai_suggested && (
                                        <span className="ml-2 text-xs bg-green-100 text-green-800 px-2 py-1 rounded">AI 제안</span>
                                      )}
                                    </h5>
                                    {(columnChanges.role ?? column.role) && (
                                      <div className="mt-1">
                                        <span className={`px-2 py-1 text-xs rounded ${
                                          (columnChanges.role ?? column.role) === 'time' ? 'bg-blue-100 text-blue-800' :
                                          (columnChanges.role ?? column.role) === 'metric' ? 'bg-green-100 text-green-800' :
                                          (columnChanges.role ?? column.role) === 'dimension' ? 'bg-purple-100 text-purple-800' :
                                          'bg-gray-100 text-gray-800'
                                        }`}>
                                          {columnChanges.role ?? column.role}
                                        </span>
                                      </div>
                                    )}
                                  </div>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => setEditingItem(isEditing ? null : columnKey)}
                                  >
                                    {isEditing ? '완료' : '편집'}
                                  </Button>
                                </div>
                                
                                {isEditing && (
                                  <div className="space-y-4 mt-3 pt-3 border-t">
                                    <div>
                                      <Label htmlFor={`comment-${columnKey}`}>설명</Label>
                                      <Textarea
                                        id={`comment-${columnKey}`}
                                        value={columnChanges.comment ?? column.comment ?? ''}
                                        onChange={(e) => handleEdit('columns', columnKey, 'comment', e.target.value)}
                                        placeholder="컬럼 설명을 입력하세요"
                                        rows={2}
                                      />
                                    </div>
                                    <div>
                                      <Label htmlFor={`role-${columnKey}`}>역할</Label>
                                      <p className="text-xs text-gray-500 mb-1">
                                        컬럼의 데이터 분석 역할을 지정하세요.
                                      </p>
                                      <select
                                        id={`role-${columnKey}`}
                                        value={columnChanges.role ?? column.role ?? ''}
                                        onChange={(e) => handleEdit('columns', columnKey, 'role', e.target.value || null)}
                                        className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                                      >
                                        <option value="">역할 없음</option>
                                        <option value="id">식별자 (ID, 코드, 키값)</option>
                                        <option value="time">날짜시간 (생성일, 수정일, 기간)</option>
                                        <option value="metric">수치 (매출, 수량, 금액, 점수)</option>
                                        <option value="dimension">분류 (카테고리, 상태, 지역, 타입)</option>
                                      </select>
                                    </div>
                                    <div>
                                      <Label htmlFor={`synonyms-${columnKey}`}>동의어 (쉼표로 구분)</Label>
                                      <p className="text-xs text-gray-500 mb-1">
                                        이 컬럼을 다른 이름으로 부를 수 있는 단어들 (예: 매출액, 판매금액, 수익)
                                      </p>
                                      <input
                                        id={`synonyms-${columnKey}`}
                                        type="text"
                                        className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                                        value={synonymsText[columnKey] ?? (columnChanges.synonyms ?? column.synonyms ?? []).join(', ')}
                                        onChange={(e) => {
                                          setSynonymsText(prev => ({ ...prev, [columnKey]: e.target.value }))
                                        }}
                                        onBlur={(e) => {
                                          const synonymsArray = e.target.value.split(',').map(s => s.trim()).filter(s => s.length > 0)
                                          handleEdit('columns', columnKey, 'synonyms', synonymsArray)
                                        }}
                                        placeholder="매출, 판매액, revenue"
                                      />
                                    </div>
                                  </div>
                                )}
                              </div>
                            )
                          })}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
} 