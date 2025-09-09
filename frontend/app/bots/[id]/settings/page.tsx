'use client'

import { useState, useEffect } from 'react'
import { useParams } from 'next/navigation'
import { getBot, getCatalog, scanCatalog } from '@/lib/api'
import { Bot, CatalogScanResponse } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import CatalogEditor from '@/components/CatalogEditor'
import CatalogSelector from '@/components/CatalogSelector'
import JoinGraph from '@/components/JoinGraph'

export default function BotSettingsPage() {
  const params = useParams()
  const botId = parseInt(params.id as string)
  
  const [bot, setBot] = useState<Bot | null>(null)
  const [catalog, setCatalog] = useState<CatalogScanResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'catalog' | 'graph' | 'models' | 'guards'>('catalog')

  useEffect(() => {
    fetchData()
  }, [botId])

  const fetchData = async () => {
    try {
      setLoading(true)
      const botData = await getBot(botId)
      setBot(botData)
      
      try {
        const catalogData = await getCatalog(botData.db_conn_id, botData.id)
        setCatalog(catalogData)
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
                      await scanCatalog(bot.db_conn_id, bot.id)
                      await fetchData() // 스캔 후 데이터 다시 로드
                      setError(null) // 에러 상태도 초기화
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

      {activeTab === 'models' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Model Hub 설정</CardTitle>
              <CardDescription>
                각 역할별로 사용할 LLM 모델을 선택하세요
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                {[
                  { role: 'planner', label: 'Planner', description: 'Plan JSON 생성' },
                  { role: 'refiner', label: 'Refiner', description: 'SQL 형식 교정' },
                  { role: 'summarizer', label: 'Summarizer', description: '결과 요약 및 설명' },
                  { role: 'embedding', label: 'Embedding', description: '스키마/컬럼 임베딩' },
                  { role: 'reranker', label: 'Reranker', description: '검색 결과 재순위' }
                ].map((modelRole) => (
                  <div key={modelRole.role} className="border rounded-lg p-4">
                    <div className="flex justify-between items-start mb-3">
                      <div>
                        <h3 className="font-medium">{modelRole.label}</h3>
                        <p className="text-sm text-gray-600">{modelRole.description}</p>
                      </div>
                      <span className="px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded">
                        Phase 4
                      </span>
                    </div>
                    <select
                      disabled
                      className="w-full px-3 py-2 border rounded-md bg-gray-50 text-gray-400"
                    >
                      <option>모델을 선택하세요 (Phase 4에서 구현)</option>
                    </select>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === 'guards' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>보안 가드 설정</CardTitle>
              <CardDescription>
                쿼리 실행 시 적용될 보안 정책을 설정하세요
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-medium mb-2">쿼리 타임아웃 (ms)</label>
                    <input
                      type="number"
                      defaultValue="8000"
                      disabled
                      className="w-full px-3 py-2 border rounded-md bg-gray-50"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">최대 행 수</label>
                    <input
                      type="number"
                      defaultValue="1000"
                      disabled
                      className="w-full px-3 py-2 border rounded-md bg-gray-50"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">최대 GROUP BY 차원</label>
                    <input
                      type="number"
                      defaultValue="3"
                      disabled
                      className="w-full px-3 py-2 border rounded-md bg-gray-50"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">기본 조인 홉 수</label>
                    <input
                      type="number"
                      defaultValue="4"
                      disabled
                      className="w-full px-3 py-2 border rounded-md bg-gray-50"
                    />
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="flex items-center space-x-2">
                    <input type="checkbox" id="ban_select_star" defaultChecked disabled />
                    <label htmlFor="ban_select_star" className="text-sm">SELECT * 금지</label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <input type="checkbox" id="grain_auto_relax" defaultChecked disabled />
                    <label htmlFor="grain_auto_relax" className="text-sm">그레인 자동 완화 (day→month→year)</label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <input type="checkbox" id="allow_full_history" defaultChecked disabled />
                    <label htmlFor="allow_full_history" className="text-sm">사용자 확인 시 전체 이력 허용</label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <input type="checkbox" id="pii_masking" defaultChecked disabled />
                    <label htmlFor="pii_masking" className="text-sm">PII 마스킹 활성화</label>
                  </div>
                </div>

                <div className="pt-4 border-t">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">
                      가드 설정은 Phase 5에서 구현될 예정입니다
                    </span>
                    <Button disabled variant="outline">
                      설정 저장
                    </Button>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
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