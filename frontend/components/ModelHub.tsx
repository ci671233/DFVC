'use client'

import { useState, useEffect } from 'react'
import { getModelsByRole, getDefaultModelProfile, validateModelProfile, updateBotSettings, saveApiKey, getProvidersStatus } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

interface ModelSpec {
  id: string
  name: string
  provider: string
  provider_name: string
  description: string
  json_strict: boolean
  context_length: number
  cost_per_1k: number
  enabled: boolean
}

interface RoleDescription {
  title: string
  description: string
  input: string
  output: string
  recommended: string[]
}

interface ModelHubProps {
  botId: number
  currentProfile?: Record<string, string>
  onUpdate?: () => void
}

const MODEL_ROLES = [
  { 
    key: 'planner', 
    label: 'Planner', 
    required: true,
    color: 'bg-blue-50 border-blue-200'
  },
  { 
    key: 'refiner', 
    label: 'Refiner', 
    required: true,
    color: 'bg-green-50 border-green-200'
  },
  { 
    key: 'summarizer', 
    label: 'Summarizer', 
    required: true,
    color: 'bg-purple-50 border-purple-200'
  }
]

const PROVIDER_INFO = {
  'openai': { name: 'OpenAI', placeholder: 'sk-...' },
  'anthropic': { name: 'Anthropic', placeholder: 'sk-ant-...' },
  'google': { name: 'Google', placeholder: 'AI...' },
  'cohere': { name: 'Cohere', placeholder: 'co_...' },
  'ollama': { name: 'Ollama', placeholder: '로컬 설치' },
  'local': { name: 'Local', placeholder: '로컬' }
}

export default function ModelHub({ botId, currentProfile = {}, onUpdate }: ModelHubProps) {
  const [profile, setProfile] = useState<Record<string, string>>(currentProfile)
  const [roleData, setRoleData] = useState<Record<string, { description: RoleDescription, models: ModelSpec[] }>>({})
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [validation, setValidation] = useState<any>(null)
  const [expandedRole, setExpandedRole] = useState<string | null>(null)
  
  // API 키 모달 관련
  const [showApiKeyModal, setShowApiKeyModal] = useState(false)
  const [selectedModel, setSelectedModel] = useState<{role: string, model: ModelSpec} | null>(null)
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [savingApiKey, setSavingApiKey] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    if (Object.keys(profile).length > 0) {
      validateProfile()
    }
  }, [profile])

  const loadData = async () => {
    setLoading(true)
    try {
      // 기본 프로필 로드
      const defaultData = await getDefaultModelProfile()
      if (Object.keys(currentProfile).length === 0) {
        setProfile(defaultData.profile)
      }

      // 모든 역할별 모델 데이터 로드
      await loadModelData()
    } catch (err) {
      console.error('Failed to load data:', err)
    } finally {
      setLoading(false)
    }
  }

  const loadModelData = async () => {
    try {
      const roleDataTemp: Record<string, any> = {}
      
      await Promise.all(
        MODEL_ROLES.map(async (role) => {
          try {
            const data = await getModelsByRole(role.key)
            roleDataTemp[role.key] = {
              description: data.description,
              models: data.models
            }
          } catch (err) {
            console.error(`Failed to load models for role ${role.key}:`, err)
            roleDataTemp[role.key] = {
              description: { title: role.label, description: 'Loading failed' },
              models: []
            }
          }
        })
      )
      
      setRoleData(roleDataTemp)
    } catch (err) {
      console.error('Failed to load model data:', err)
    }
  }

  const validateProfile = async () => {
    try {
      const result = await validateModelProfile(profile)
      setValidation(result)
    } catch (err) {
      console.error('Validation failed:', err)
    }
  }

  const handleModelSelect = async (role: string, model: ModelSpec) => {
    // 이미 활성화된 모델이거나 로컬 모델인 경우 바로 선택
    if (model.enabled || model.provider === 'local' || model.provider === 'ollama') {
      setProfile(prev => ({
        ...prev,
        [role]: model.id === prev[role] ? '' : model.id
      }))
      return
    }

    // API 키가 필요한 모델인 경우 모달 표시
    setSelectedModel({ role, model })
    setShowApiKeyModal(true)
    setApiKeyInput('')
  }

  const handleApiKeySubmit = async () => {
    if (!selectedModel || !apiKeyInput.trim()) return

    setSavingApiKey(true)
    try {
      await saveApiKey(selectedModel.model.provider, apiKeyInput.trim())
      
      // 모델 데이터 새로고침
      await loadModelData()
      
      // 모델 선택
      setProfile(prev => ({
        ...prev,
        [selectedModel.role]: selectedModel.model.id
      }))
      
      setShowApiKeyModal(false)
      setSelectedModel(null)
      setApiKeyInput('')
      
      alert(`${PROVIDER_INFO[selectedModel.model.provider as keyof typeof PROVIDER_INFO]?.name} API 키가 저장되고 모델이 선택되었습니다!`)
    } catch (err) {
      console.error('Failed to save API key:', err)
      alert('API 키 저장에 실패했습니다.')
    } finally {
      setSavingApiKey(false)
    }
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await updateBotSettings(botId, {
        model_profile: profile
      })
      
      onUpdate?.()
      alert('모델 설정이 저장되었습니다!')
    } catch (err) {
      console.error('Failed to save model profile:', err)
      alert('모델 설정 저장에 실패했습니다.')
    } finally {
      setSaving(false)
    }
  }

  const resetToDefault = async () => {
    try {
      const defaultData = await getDefaultModelProfile()
      setProfile(defaultData.profile)
    } catch (err) {
      console.error('Failed to reset to default:', err)
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-center">
              <div className="text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                <p className="text-gray-600">모델 정보를 로딩 중...</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* 헤더 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            Model Hub 설정
            {validation && !validation.valid && (
              <span className="px-2 py-1 bg-red-100 text-red-800 text-xs rounded">설정 오류</span>
            )}
            {validation && validation.valid && (
              <span className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">설정 완료</span>
            )}
          </CardTitle>
          <CardDescription>
            각 역할별로 사용할 LLM 모델을 선택하세요. API 키가 필요한 모델을 선택하면 키 입력을 요청합니다.
            임베딩은 BGE-M3 모델로 고정되어 있습니다.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2 mb-4">
            <Button onClick={handleSave} disabled={saving || (validation && !validation.valid)}>
              {saving ? '저장 중...' : '모델 설정 저장'}
            </Button>
            <Button variant="outline" onClick={resetToDefault}>
              기본값으로 초기화
            </Button>
          </div>
          
          {/* 검증 결과 */}
          {validation && (
            <div className="mb-4">
              {validation.errors?.length > 0 && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-2">
                  <h4 className="font-medium text-red-800 mb-2">❌ 오류</h4>
                  <ul className="text-sm text-red-700 space-y-1">
                    {validation.errors.map((error: string, idx: number) => (
                      <li key={idx}>• {error}</li>
                    ))}
                  </ul>
                </div>
              )}
              
              {validation.warnings?.length > 0 && (
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                  <h4 className="font-medium text-yellow-800 mb-2">⚠️ 경고</h4>
                  <ul className="text-sm text-yellow-700 space-y-1">
                    {validation.warnings.map((warning: string, idx: number) => (
                      <li key={idx}>• {warning}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* 역할별 모델 선택 */}
      {MODEL_ROLES.map((role) => {
        const data = roleData[role.key]
        const selectedModel = profile[role.key]
        const selectedModelData = data?.models?.find(m => m.id === selectedModel)
        
        return (
          <Card key={role.key} className={`${role.color} transition-all duration-200`}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-lg">
                    {data?.description?.title || role.label}
                    <span className="text-red-500 ml-1">*</span>
                  </CardTitle>
                  <CardDescription className="mt-1">
                    {data?.description?.description || 'Loading...'}
                  </CardDescription>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setExpandedRole(expandedRole === role.key ? null : role.key)}
                >
                  {expandedRole === role.key ? '접기' : '자세히'}
                </Button>
              </div>
            </CardHeader>
            
            <CardContent>
              {/* 현재 선택된 모델 */}
              {selectedModelData ? (
                <div className="mb-4 p-3 bg-white rounded-lg border">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-medium">{selectedModelData.name}</div>
                      <div className="text-sm text-gray-600">
                        {selectedModelData.provider_name} • {selectedModelData.description}
                      </div>
                      <div className="flex gap-2 mt-2">
                        {selectedModelData.json_strict && (
                          <span className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">JSON 지원</span>
                        )}
                        <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">
                          {selectedModelData.context_length.toLocaleString()} tokens
                        </span>
                        {selectedModelData.cost_per_1k > 0 && (
                          <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">
                            ${selectedModelData.cost_per_1k}/1K
                          </span>
                        )}
                      </div>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setProfile(prev => ({ ...prev, [role.key]: '' }))}
                    >
                      선택 해제
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="mb-4 p-3 bg-yellow-50 rounded-lg border border-yellow-200">
                  <p className="text-yellow-800 text-sm">
                    ⚠️ 필수 역할입니다. 모델을 선택해주세요.
                  </p>
                </div>
              )}

              {/* 상세 정보 (확장 시) */}
              {expandedRole === role.key && data?.description && (
                <div className="mb-4 p-3 bg-blue-50 rounded-lg border border-blue-200">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div>
                      <strong>입력:</strong> {data.description.input}
                    </div>
                    <div>
                      <strong>출력:</strong> {data.description.output}
                    </div>
                    <div className="md:col-span-2">
                      <strong>추천 모델:</strong> {data.description.recommended?.join(', ') || 'N/A'}
                    </div>
                  </div>
                </div>
              )}

              {/* 사용 가능한 모델 목록 */}
              <div className="space-y-2">
                <h4 className="font-medium text-sm text-gray-700 mb-2">사용 가능한 모델</h4>
                {data?.models?.length > 0 ? (
                  <div className="grid gap-2">
                    {data.models.map((model) => (
                      <div
                        key={model.id}
                        className={`p-3 rounded-lg border cursor-pointer transition-all ${
                          selectedModel === model.id
                            ? 'bg-blue-100 border-blue-300'
                            : 'bg-white border-gray-200 hover:border-gray-300'
                        }`}
                        onClick={() => handleModelSelect(role.key, model)}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex-1">
                            <div className="flex items-center gap-2">
                              <span className="font-medium">{model.name}</span>
                              <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">
                                {model.provider_name}
                              </span>
                              {!model.enabled && model.provider !== 'local' && model.provider !== 'ollama' && (
                                <span className="px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded">API 키 필요</span>
                              )}
                            </div>
                            <p className="text-sm text-gray-600 mt-1">{model.description}</p>
                            <div className="flex gap-2 mt-2">
                              {model.json_strict && (
                                <span className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">JSON</span>
                              )}
                              <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">
                                {model.context_length.toLocaleString()}T
                              </span>
                              {model.cost_per_1k > 0 && (
                                <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">
                                  ${model.cost_per_1k}/1K
                                </span>
                              )}
                            </div>
                          </div>
                          {selectedModel === model.id && (
                            <div className="text-blue-600 font-medium">✓</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-gray-500 text-sm">사용 가능한 모델이 없습니다.</p>
                )}
              </div>
            </CardContent>
          </Card>
        )
      })}

      {/* API 키 입력 모달 */}
      {showApiKeyModal && selectedModel && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-medium mb-4">
              {PROVIDER_INFO[selectedModel.model.provider as keyof typeof PROVIDER_INFO]?.name} API 키 입력
            </h3>
            <p className="text-sm text-gray-600 mb-4">
              <strong>{selectedModel.model.name}</strong> 모델을 사용하려면 API 키가 필요합니다.
            </p>
            
            <div className="space-y-4">
              <div>
                <Label htmlFor="api-key">API 키</Label>
                <Input
                  id="api-key"
                  type="password"
                  placeholder={PROVIDER_INFO[selectedModel.model.provider as keyof typeof PROVIDER_INFO]?.placeholder}
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  className="font-mono text-sm"
                />
              </div>
              
              <div className="flex gap-2 justify-end">
                <Button
                  variant="outline"
                  onClick={() => {
                    setShowApiKeyModal(false)
                    setSelectedModel(null)
                    setApiKeyInput('')
                  }}
                  disabled={savingApiKey}
                >
                  취소
                </Button>
                <Button
                  onClick={handleApiKeySubmit}
                  disabled={!apiKeyInput.trim() || savingApiKey}
                >
                  {savingApiKey ? '저장 중...' : '저장하고 선택'}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
} 