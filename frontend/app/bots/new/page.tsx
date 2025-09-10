'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { getDBConnections, createBot, createDBConnection } from '@/lib/api'
import { DBConnection, DBType } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

export default function NewBotPage() {
  const router = useRouter()
  const [dbConnections, setDbConnections] = useState<DBConnection[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showNewConnection, setShowNewConnection] = useState(false)
  
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    db_conn_id: '',
    enabled_features: ['lookup'] as string[],
    embed_mode: 'public'
  })

  const [newConnection, setNewConnection] = useState({
    type: 'postgres' as DBType,
    host: '',
    port: 5432,
    database: '',
    ro_user: '',
    ro_password: '',
    meta: {}
  })

  useEffect(() => {
    const fetchDBConnections = async () => {
      try {
        const data = await getDBConnections()
        setDbConnections(data)
      } catch (err) {
        setError('Failed to fetch database connections')
        console.error(err)
      }
    }

    fetchDBConnections()
  }, [])

  const handleFeatureToggle = (feature: string) => {
    // 조회는 필수 기능이므로 비활성화 불가
    if (feature === 'lookup') return
    
    setFormData(prev => ({
      ...prev,
      enabled_features: prev.enabled_features.includes(feature)
        ? prev.enabled_features.filter(f => f !== feature)
        : [...prev.enabled_features, feature]
    }))
  }

  const handleCreateConnection = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!newConnection.host.trim() || !newConnection.database.trim() || 
        !newConnection.ro_user.trim() || !newConnection.ro_password.trim()) {
      setError('모든 연결 정보를 입력해주세요')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const connection = await createDBConnection(newConnection)
      
      // 새 연결을 목록에 추가
      setDbConnections(prev => [...prev, connection])
      
      // 새로 생성된 연결을 자동 선택
      setFormData(prev => ({ ...prev, db_conn_id: connection.id.toString() }))
      
      // 폼 초기화 및 닫기
      setNewConnection({
        type: 'postgres',
        host: '',
        port: 5432,
        database: '',
        ro_user: '',
        ro_password: '',
        meta: {}
      })
      setShowNewConnection(false)
      
    } catch (error) {
      console.error('DB 연결 생성 실패:', error)
      setError('데이터베이스 연결 생성에 실패했습니다')
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.name.trim()) {
      setError('봇 이름을 입력해주세요')
      return
    }
    
    if (!formData.db_conn_id) {
      setError('데이터베이스 연결을 선택해주세요')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const bot = await createBot({
        name: formData.name.trim(),
        description: formData.description.trim() || undefined,
        db_conn_id: parseInt(formData.db_conn_id),
        enabled_features: formData.enabled_features,
        embed_mode: formData.embed_mode
      })

      router.push(`/bots/${bot.id}/settings`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create bot')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">새 봇 만들기</h1>
        <p className="text-gray-600">데이터베이스에 연결된 챗봇을 생성하세요</p>
      </div>

      {dbConnections.length === 0 && !error && !showNewConnection && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="text-yellow-600">데이터베이스 연결이 필요합니다</CardTitle>
            <CardDescription>
              봇을 생성하기 전에 먼저 데이터베이스 연결을 설정해야 합니다.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={() => setShowNewConnection(true)}>
              새 데이터베이스 연결 만들기
            </Button>
          </CardContent>
        </Card>
      )}

      {showNewConnection && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle>데이터베이스 연결 생성</CardTitle>
            <CardDescription>
              연결할 데이터베이스 정보를 입력하세요
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreateConnection} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="db_type">데이터베이스 타입</Label>
                  <select
                    id="db_type"
                    value={newConnection.type}
                    onChange={(e) => setNewConnection(prev => ({ 
                      ...prev, 
                      type: e.target.value as DBType,
                      port: e.target.value === 'postgres' ? 5432 : 50000 // DB2 기본 포트
                    }))}
                    className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="postgres">PostgreSQL</option>
                    <option value="db2">IBM DB2</option>
                  </select>
                </div>
                <div>
                  <Label htmlFor="db_host">호스트</Label>
                  <Input
                    id="db_host"
                    type="text"
                    value={newConnection.host}
                    onChange={(e) => setNewConnection(prev => ({ ...prev, host: e.target.value }))}
                    placeholder="localhost"
                    required
                  />
                </div>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="db_port">포트</Label>
                  <Input
                    id="db_port"
                    type="number"
                    value={newConnection.port}
                    onChange={(e) => setNewConnection(prev => ({ ...prev, port: parseInt(e.target.value) || 5432 }))}
                    placeholder="5432"
                    min="1"
                    max="65535"
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="db_database">데이터베이스명</Label>
                  <Input
                    id="db_database"
                    type="text"
                    value={newConnection.database}
                    onChange={(e) => setNewConnection(prev => ({ ...prev, database: e.target.value }))}
                    placeholder="mydb"
                    required
                  />
                </div>
              </div>
              
              <div>
                <Label htmlFor="db_user">사용자명 (읽기 전용)</Label>
                <Input
                  id="db_user"
                  type="text"
                  value={newConnection.ro_user}
                  onChange={(e) => setNewConnection(prev => ({ ...prev, ro_user: e.target.value }))}
                  placeholder="readonly_user"
                  required
                />
              </div>

              <div>
                <Label htmlFor="db_password">비밀번호</Label>
                <Input
                  id="db_password"
                  type="password"
                  value={newConnection.ro_password}
                  onChange={(e) => setNewConnection(prev => ({ ...prev, ro_password: e.target.value }))}
                  placeholder="비밀번호를 입력하세요"
                  required
                />
              </div>

              <div className="flex space-x-3">
                <Button type="submit" disabled={loading}>
                  {loading ? '연결 중...' : '연결 생성'}
                </Button>
                <Button 
                  type="button" 
                  variant="outline" 
                  onClick={() => setShowNewConnection(false)}
                >
                  취소
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>봇 정보</CardTitle>
          <CardDescription>기본 정보를 입력하세요</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">
                {error}
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="name">봇 이름 *</Label>
              <Input
                id="name"
                value={formData.name}
                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                placeholder="예: 매출 분석 봇"
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="description">설명</Label>
              <Textarea
                id="description"
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                placeholder="봇의 용도나 기능을 설명해주세요"
                rows={3}
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="db_conn_id">데이터베이스 연결 *</Label>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setShowNewConnection(true)}
                >
                  + 새 연결 추가
                </Button>
              </div>
              <select
                id="db_conn_id"
                value={formData.db_conn_id}
                onChange={(e) => setFormData(prev => ({ ...prev, db_conn_id: e.target.value }))}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                required
              >
                <option value="">데이터베이스를 선택하세요</option>
                {dbConnections.map((conn) => (
                  <option key={conn.id} value={conn.id}>
                    {conn.type.toUpperCase()} - {conn.host}:{conn.port}/{conn.database}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-3">
              <Label>활성화할 기능</Label>
              <div className="space-y-2">
                {[
                  { id: 'lookup', label: '조회 (필수)', description: '데이터 검색 및 질의 - 기본 기능', required: true },
                  { id: 'visualization', label: '시각화', description: '차트, 그래프 자동 생성', required: false },
                  { id: 'forecast', label: '예측', description: '시계열 데이터 기반 미래 예측', required: false }
                ].map((feature) => (
                  <div key={feature.id} className="flex items-start space-x-3">
                    <input
                      type="checkbox"
                      id={feature.id}
                      checked={formData.enabled_features.includes(feature.id)}
                      onChange={() => handleFeatureToggle(feature.id)}
                      disabled={feature.required}
                      className={`mt-1 ${feature.required ? 'cursor-not-allowed opacity-75' : ''}`}
                    />
                    <div>
                      <Label htmlFor={feature.id} className={feature.required ? 'cursor-default' : 'cursor-pointer'}>
                        {feature.label}
                      </Label>
                      <p className="text-sm text-gray-600">{feature.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="embed_mode">임베드 모드</Label>
              <select
                id="embed_mode"
                value={formData.embed_mode}
                onChange={(e) => setFormData(prev => ({ ...prev, embed_mode: e.target.value }))}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="public">Public - 키 없이 허용 도메인에서 접근</option>
                <option value="protected">Protected - 키 필요, 레이트 리밋 적용</option>
              </select>
            </div>

            <div className="flex gap-4 pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => router.back()}
                disabled={loading}
              >
                취소
              </Button>
              <Button
                type="submit"
                disabled={loading || dbConnections.length === 0}
              >
                {loading ? '생성 중...' : '봇 생성'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
} 