'use client'

import { useState, useEffect } from 'react'
import { useParams } from 'next/navigation'
import { getBot, getCatalog, scanCatalog, generateCatalogEmbeddings, getEmbeddingStatus, searchCatalog } from '@/lib/api'
import { Bot, CatalogScanResponse } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import CatalogEditor from '@/components/CatalogEditor'
import CatalogSelector from '@/components/CatalogSelector'
import JoinGraph from '@/components/JoinGraph'
import ModelHub from '@/components/ModelHub'
import GuardSettings from '@/components/GuardSettings'

export default function BotSettingsPage() {
  const params = useParams()
  const botId = parseInt(params.id as string)
  
  const [bot, setBot] = useState<Bot | null>(null)
  const [catalog, setCatalog] = useState<CatalogScanResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'catalog' | 'graph' | 'models' | 'guards' | 'embeddings'>('catalog')
  
  // Phase 3: 임베딩 관련 상태
  const [embeddingStatus, setEmbeddingStatus] = useState<any>(null)
  const [embeddingLoading, setEmbeddingLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any>(null)
  const [searchLoading, setSearchLoading] = useState(false)

  useEffect(() => {
    fetchData()
  }, [botId])

  // 탭 변경 시 임베딩 상태 조회
  useEffect(() => {
    if (activeTab === 'embeddings' && bot) {
      fetchEmbeddingStatus(bot.db_conn_id, bot.id)
    }
  }, [activeTab, bot])

  const fetchData = async () => {
    try {
      setLoading(true)
      const botData = await getBot(botId)
      setBot(botData)
      
      try {
              const catalogData = await getCatalog(botData.db_conn_id, botData.id)
      setCatalog(catalogData)
      
      // 임베딩 상태는 벡터 검색 탭에서만 조회
      if (activeTab === 'embeddings') {
        await fetchEmbeddingStatus(botData.db_conn_id, botData.id)
      }
      } catch (catalogErr) {
        console.log('No catalog found - need to scan database first')
        // 카탈로그가 없을 때는 에러로 처리하지 않음
        setCatalog(null)
      }
    } catch (err) {
      setError('Failed to fetch bot data')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  // Phase 3: 임베딩 관련 함수들
  const fetchEmbeddingStatus = async (dbConnId: number, botId: number) => {
    try {
      const status = await getEmbeddingStatus(dbConnId, botId)
      setEmbeddingStatus(status)
    } catch (err) {
      console.log('No embedding status found')
      setEmbeddingStatus(null)
    }
  }

  const handleGenerateEmbeddings = async () => {
    if (!bot || !catalog) return
    
    // 선택된 테이블/컬럼이 있는지 확인
    const selectedTables = catalog.tables?.filter(t => t.selected) || []
    const selectedColumns = catalog.columns?.filter(c => c.selected) || []
    
    if (selectedTables.length === 0) {
      alert(`❌ 임베딩을 생성할 수 없습니다!\n\n선택된 테이블이 없습니다. (총 ${catalog.tables?.length || 0}개 테이블 중 0개 선택)\n\n✅ 올바른 워크플로우:\n1. 카탈로그 편집 탭에서 테이블/컬럼 선택\n2. 설명, 태그, 역할 편집\n3. 조인 관계 설정\n4. 임베딩 생성`)
      return
    }
    
    if (selectedColumns.length === 0) {
      alert(`❌ 임베딩을 생성할 수 없습니다!\n\n선택된 컬럼이 없습니다. (총 ${catalog.columns?.length || 0}개 컬럼 중 0개 선택)\n\n선택된 테이블: ${selectedTables.length}개\n\n✅ 선택된 테이블의 컬럼들을 체크해주세요.`)
      return
    }
    
    setEmbeddingLoading(true)
    try {
      await generateCatalogEmbeddings(bot.db_conn_id, bot.id)
      await fetchEmbeddingStatus(bot.db_conn_id, bot.id)
      alert(`임베딩 생성이 완료되었습니다!\n\n생성된 임베딩:\n- 테이블: ${selectedTables.length}개\n- 컬럼: ${selectedColumns.length}개`)
    } catch (err) {
      console.error('Failed to generate embeddings:', err)
      alert('임베딩 생성에 실패했습니다.')
    } finally {
      setEmbeddingLoading(false)
    }
  }

  const handleSearch = async () => {
    if (!bot || !searchQuery.trim()) return
    
    setSearchLoading(true)
    try {
      const results = await searchCatalog(bot.db_conn_id, searchQuery, { botId: bot.id })
      setSearchResults(results)
    } catch (err) {
      console.error('Search failed:', err)
      alert('검색에 실패했습니다.')
    } finally {
      setSearchLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-lg">Loading...</div>
        </div>
      </div>
    )
  }

  if (error || !bot) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-lg text-red-600">{error || 'Bot not found'}</div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">{bot.name} 설정</h1>
        <p className="text-gray-600">봇의 동작을 세부적으로 조정하세요</p>
      </div>

      {/* Tabs */}
      <div className="border-b mb-8">
        <nav className="-mb-px flex space-x-8">
          {[
            { id: 'catalog', label: '카탈로그 편집', description: '스키마 설명 및 동의어 관리' },
            { id: 'graph', label: '조인 그래프', description: '테이블 관계 시각화 편집' },
            { id: 'embeddings', label: '벡터 검색', description: 'BGE-M3 임베딩 및 검색' },
            { id: 'models', label: 'Model Hub', description: 'LLM 모델 설정' },
            { id: 'guards', label: '가드 설정', description: '보안 및 제한 설정' }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`py-4 px-1 border-b-2 font-medium text-sm ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <div>
                <div>{tab.label}</div>
                <div className="text-xs text-gray-400 mt-1">{tab.description}</div>
              </div>
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'catalog' && (
        <div className="space-y-6">
          {/* 데이터베이스 스캔 섹션 - 항상 표시 */}
          <Card>
            <CardHeader>
              <CardTitle>데이터베이스 스캔</CardTitle>
              <CardDescription>
                데이터베이스를 스캔하여 최신 테이블과 컬럼 정보를 가져옵니다.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-600">
                    마지막 스캔: {catalog ? '스캔됨' : '스캔 필요'}
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    {catalog ? `테이블 ${catalog.tables.length}개, 컬럼 ${catalog.columns.length}개 발견` : '데이터베이스를 스캔하여 구조를 분석합니다.'}
                  </p>
                </div>
                <Button
                  onClick={async () => {
                    // 재스캔 시 경고 메시지
                    if (catalog) {
                      const confirmMessage = `⚠️ 주의: 다시 스캔하면 다음 데이터가 모두 초기화됩니다:

• 기존 조인 관계 (${catalog.joins?.length || 0}개)
• 테이블 선택 상태 및 태그 설정
• 테이블/컬럼 설명 (comment)
• 컬럼 동의어 및 역할 설정

새로 스캔된 데이터로 완전히 교체됩니다.
계속하시겠습니까?`
                      
                      if (!confirm(confirmMessage)) {
                        return
                      }
                    }

                    try {
                      setLoading(true)
                      // 기존 상태 초기화
                      setCatalog(null)
                      setEmbeddingStatus(null)
                      
                      await scanCatalog(bot.db_conn_id, bot.id)
                      await fetchData() // 스캔 후 데이터 다시 로드 (임베딩 상태 포함)
                      setError(null) // 에러 상태도 초기화
                      
                      // 스캔 완료 후 다음 단계 안내
                      alert('카탈로그 스캔이 완료되었습니다!\n\n다음 단계:\n1. 사용할 테이블/컬럼 선택\n2. 설명, 태그, 역할 편집\n3. 조인 관계 설정\n4. 임베딩 생성')
                    } catch (err) {
                      console.error('Scan failed:', err)
                      setError('데이터베이스 스캔에 실패했습니다')
                    } finally {
                      setLoading(false)
                    }
                  }}
                  disabled={loading}
                  variant={catalog ? "outline" : "default"}
                  className={catalog ? "border-orange-300 text-orange-700 hover:bg-orange-50" : ""}
                >
                  {loading ? '스캔 중...' : catalog ? '⚠️ 다시 스캔' : '데이터베이스 스캔'}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* 카탈로그 선택 및 편집 - 스캔 후에만 표시 */}
          {catalog && (
            <>
              {/* 카탈로그 선택 UI */}
              <Card>
                <CardHeader>
                  <CardTitle>테이블 및 컬럼 선택</CardTitle>
                  <CardDescription>
                    봇에서 사용할 테이블과 컬럼을 선택하세요. 선택되지 않은 항목은 쿼리에서 제외됩니다.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                                          <CatalogSelector 
                          dbConnId={bot.db_conn_id}
                          botId={bot.id}
                          onUpdate={(updatedCatalog) => {
                            if (updatedCatalog) {
                              setCatalog(updatedCatalog)
                            }
                          }}
                        />
                </CardContent>
              </Card>
              
              {/* 카탈로그 편집 UI */}
                                  <CatalogEditor 
                      dbConnId={bot.db_conn_id}
                      botId={bot.id}
                      catalog={catalog}
                      onUpdate={() => fetchData()}
                    />
            </>
          )}
        </div>
      )}

      {activeTab === 'graph' && catalog && (
        <JoinGraph 
          catalog={catalog}
          dbConnId={bot.db_conn_id}
          botId={bot.id}
          onUpdate={() => fetchData()}
        />
      )}

      {activeTab === 'embeddings' && (
        <div className="space-y-6">
          {/* 임베딩 상태 */}
          <Card>
            <CardHeader>
              <CardTitle>BGE-M3 임베딩 상태</CardTitle>
              <CardDescription>
                카탈로그의 테이블과 컬럼이 Qdrant에 벡터로 저장된 상태를 확인합니다. 
                임베딩 모델은 BGE-M3로 고정되어 있습니다.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {embeddingStatus ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-blue-50 p-4 rounded-lg">
                      <div className="text-sm text-blue-600 font-medium">테이블 임베딩</div>
                      <div className="text-2xl font-bold text-blue-900">
                        {embeddingStatus.embeddings.tables.generated} / {embeddingStatus.embeddings.tables.total}
                      </div>
                    </div>
                    <div className="bg-green-50 p-4 rounded-lg">
                      <div className="text-sm text-green-600 font-medium">컬럼 임베딩</div>
                      <div className="text-2xl font-bold text-green-900">
                        {embeddingStatus.embeddings.columns.generated} / {embeddingStatus.embeddings.columns.total}
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center space-x-4">
                    <div className="flex items-center">
                      <div className={`w-3 h-3 rounded-full mr-2 ${
                        embeddingStatus.ready ? 'bg-green-500' : 'bg-yellow-500'
                      }`}></div>
                      <span className="text-sm">
                        {embeddingStatus.ready ? '임베딩 준비 완료' : '임베딩 미완료'}
                      </span>
                    </div>
                    <div className="text-sm text-gray-500">
                      모델: {embeddingStatus.embedding_model}
                    </div>
                  </div>
                  
                  {embeddingStatus.updated_at && (
                    <div className="text-xs text-gray-400">
                      마지막 업데이트: {new Date(embeddingStatus.updated_at).toLocaleString()}
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-8">
                  <div className="text-gray-500 mb-4">임베딩이 생성되지 않았습니다</div>
                  <div className="text-sm text-gray-400">먼저 카탈로그를 스캔한 후 임베딩을 생성하세요</div>
                </div>
              )}
              
              <div className="mt-6 flex space-x-3">
                <Button 
                  onClick={handleGenerateEmbeddings}
                  disabled={!catalog || embeddingLoading}
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  {embeddingLoading ? '임베딩 생성 중...' : '임베딩 생성'}
                </Button>
                
                <Button 
                  variant="outline" 
                  onClick={() => bot && fetchEmbeddingStatus(bot.db_conn_id, bot.id)}
                >
                  상태 새로고침
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* 벡터 검색 테스트 */}
          <Card>
            <CardHeader>
              <CardTitle>벡터 검색 테스트</CardTitle>
              <CardDescription>
                자연어로 관련 테이블과 컬럼을 검색해보세요
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex space-x-3">
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="예: 월별 매출, 고객 정보, 주문 통계..."
                    className="flex-1 px-3 py-2 border rounded-md"
                    onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                  />
                  <Button 
                    onClick={handleSearch}
                    disabled={!searchQuery.trim() || searchLoading || !embeddingStatus?.ready}
                  >
                    {searchLoading ? '검색 중...' : '검색'}
                  </Button>
                </div>
                
                {!embeddingStatus?.ready && (
                  <div className="text-sm text-yellow-600 bg-yellow-50 p-3 rounded-md">
                    벡터 검색을 사용하려면 먼저 임베딩을 생성하세요
                  </div>
                )}
                
                {searchResults && (
                  <div className="space-y-4">
                    <div className="text-sm font-medium text-gray-700">
                      검색 결과 (총 {searchResults.total_results}개)
                    </div>
                    
                    {/* 테이블 결과 */}
                    {searchResults.tables.length > 0 && (
                      <div>
                        <h4 className="font-medium text-sm text-blue-700 mb-2">관련 테이블</h4>
                        <div className="space-y-2">
                          {searchResults.tables.map((table: any, idx: number) => (
                            <div key={idx} className="border rounded-lg p-3 bg-blue-50">
                              <div className="flex justify-between items-start">
                                <div>
                                  <div className="font-medium">{table.schema}.{table.table}</div>
                                  <div className="text-sm text-gray-600 mt-1">{table.content}</div>
                                </div>
                                <div className="text-xs text-blue-600 font-medium">
                                  {(table.similarity * 100).toFixed(1)}%
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    {/* 컬럼 결과 */}
                    {searchResults.columns.length > 0 && (
                      <div>
                        <h4 className="font-medium text-sm text-green-700 mb-2">관련 컬럼</h4>
                        <div className="space-y-2">
                          {searchResults.columns.slice(0, 10).map((column: any, idx: number) => (
                            <div key={idx} className="border rounded-lg p-3 bg-green-50">
                              <div className="flex justify-between items-start">
                                <div>
                                  <div className="font-medium">
                                    {column.schema}.{column.table}.{column.column}
                                    {column.role && (
                                      <span className="ml-2 px-2 py-1 bg-gray-200 text-xs rounded">
                                        {column.role}
                                      </span>
                                    )}
                                  </div>
                                  <div className="text-sm text-gray-600 mt-1">{column.content}</div>
                                </div>
                                <div className="text-xs text-green-600 font-medium">
                                  {(column.similarity * 100).toFixed(1)}%
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === 'models' && (
        <ModelHub 
          botId={botId} 
          currentProfile={bot?.model_profile || {}}
          onUpdate={fetchData}
        />
      )}

      {activeTab === 'guards' && (
        <GuardSettings 
          botId={bot?.id || 0}
          currentSettings={bot?.guards || {}}
          onUpdate={fetchData}
        />
      )}

      {/* 봇 기본 정보 */}
      <div className="mt-12 pt-8 border-t">
        <h2 className="text-xl font-semibold mb-4">봇 정보</h2>
        <div className="grid grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">기본 정보</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <div>
                  <span className="font-medium">이름:</span> {bot.name}
                </div>
                <div>
                  <span className="font-medium">설명:</span> {bot.description || '없음'}
                </div>
                <div>
                  <span className="font-medium">생성일:</span> {new Date(bot.created_at).toLocaleDateString()}
                </div>
                <div>
                  <span className="font-medium">활성 기능:</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {bot.enabled_features.map(feature => (
                      <span key={feature} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                        {feature}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">임베드 설정</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <div>
                  <span className="font-medium">모드:</span> {bot.embed_mode}
                </div>
                <div>
                  <span className="font-medium">임베드 URL:</span>
                  <code className="block text-xs bg-gray-100 p-2 rounded mt-1 overflow-x-auto">
                    {bot.embed_url}
                  </code>
                </div>
                <Button variant="outline" size="sm" className="w-full">
                  임베드 코드 복사
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
} 