'use client'

import { useState, useEffect, useRef } from 'react'
import { useParams } from 'next/navigation'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { getBot, queryChatbot } from '@/lib/api'
import DataChart from '@/components/DataChart'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  sql?: string
  results?: any[]
  chart?: any
  forecast?: any
  error?: string
}

import type { Bot } from '@/types'

export default function ChatPage() {
  const params = useParams()
  const botId = parseInt(params.id as string)
  
  const [bot, setBot] = useState<Bot | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    loadBot()
    // 환영 메시지 추가
    setMessages([{
      id: 'welcome',
      role: 'assistant',
      content: '안녕하세요! 저는 SQL 분석 챗봇입니다. 데이터에 대해 궁금한 것을 자연어로 물어보세요.',
      timestamp: new Date()
    }])
  }, [botId])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const loadBot = async () => {
    try {
      const data = await getBot(botId)
      setBot(data)
    } catch (err) {
      console.error('Failed to load bot:', err)
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      // 실제 챗봇 API 호출
      const response = await queryChatbot(botId, input.trim())
      
      const assistantMessage: Message = {
        id: response.id.toString(),
        role: 'assistant',
        content: response.answer || '응답을 생성할 수 없습니다.',
        timestamp: new Date(),
        sql: response.evidence?.sql || undefined,
        results: response.table || undefined,
        chart: response.chart || undefined,
        forecast: response.forecast || undefined,
        error: response.status === 'error' ? '쿼리 처리 중 오류가 발생했습니다.' : undefined
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (err: any) {
      console.error('Chatbot query failed:', err)
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: '죄송합니다. 질문 처리 중 오류가 발생했습니다. 다시 시도해주세요.',
        timestamp: new Date(),
        error: err.response?.data?.detail || err.message || '알 수 없는 오류'
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  if (!bot) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-2 text-gray-600">챗봇을 로딩 중...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* 헤더 */}
      <div className="bg-white border-b px-6 py-4">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center text-white font-semibold">
            {bot.name.charAt(0)}
          </div>
          <div>
            <h1 className="font-semibold text-lg">{bot.name}</h1>
            <p className="text-sm text-gray-600">{bot.description || '설명 없음'}</p>
          </div>
        </div>
      </div>

      {/* 메시지 영역 */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((message) => (
          <div
            key={`${message.id}-${message.timestamp.getTime()}`}
            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div className={`max-w-3xl ${message.role === 'user' ? 'w-fit' : 'w-full'}`}>
              <Card className={message.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white'}>
                <CardContent className="p-4">
                  <div className="space-y-3">
                    {/* 메시지 내용 */}
                    <div className="whitespace-pre-wrap">
                      {message.content}
                    </div>
                    
                    {/* SQL 쿼리 (Assistant만) */}
                    {message.role === 'assistant' && message.sql && (
                      <div className="border-t pt-3">
                        <div className="text-sm font-medium mb-2">생성된 SQL:</div>
                        <div className="bg-gray-100 rounded p-3 font-mono text-sm">
                          {message.sql}
                        </div>
                      </div>
                    )}
                    
                    {/* 결과 테이블 (Assistant만) */}
                    {message.role === 'assistant' && message.results && (
                      <div className="border-t pt-3">
                        <div className="text-sm font-medium mb-2">결과 ({message.results.length}행):</div>
                        <div className="overflow-x-auto">
                          <table className="min-w-full bg-gray-50 rounded">
                            <thead>
                              <tr className="border-b">
                                {Object.keys(message.results[0] || {}).map(key => (
                                  <th key={key} className="px-3 py-2 text-left text-sm font-medium">
                                    {key}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {message.results.slice(0, 10).map((row, idx) => (
                                <tr key={idx} className="border-b">
                                  {Object.values(row).map((value, i) => (
                                    <td key={i} className="px-3 py-2 text-sm">
                                      {String(value)}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                          {message.results.length > 10 && (
                            <div className="text-xs text-gray-500 mt-2 px-3">
                              ... 그리고 {message.results.length - 10}개 행 더
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                    
                    {/* 시각화 (Assistant만) */}
                    {message.role === 'assistant' && message.chart && (
                      <div className="border-t pt-3">
                        <div className="text-sm font-medium mb-2">시각화:</div>
                        <DataChart chartData={message.chart} />
                      </div>
                    )}
                    
                    {/* 예측 결과 (Assistant만) */}
                    {message.role === 'assistant' && message.forecast && (
                      <div className="border-t pt-3">
                        <div className="text-sm font-medium mb-2">예측 분석:</div>
                        <div className="bg-gradient-to-r from-green-50 to-blue-50 border border-green-200 rounded-lg p-4">
                          <div className="text-sm text-gray-700 mb-3 font-medium">
                            {message.forecast.description}
                          </div>
                          
                          {/* 분석 정보 (고급 예측인 경우) */}
                          {message.forecast.analysis && (
                            <div className="bg-white rounded-lg p-3 mb-4 border">
                              <div className="text-sm font-medium text-gray-800 mb-2">통계 분석</div>
                              <div className="grid grid-cols-2 gap-3 text-xs">
                                <div>
                                  <span className="text-gray-500">트렌드:</span>
                                  <span className={`ml-1 font-medium ${
                                    message.forecast.analysis.trend_direction === '증가' ? 'text-green-600' :
                                    message.forecast.analysis.trend_direction === '감소' ? 'text-red-600' : 'text-gray-600'
                                  }`}>
                                    {message.forecast.analysis.trend_direction}
                                  </span>
                                </div>
                                <div>
                                  <span className="text-gray-500">데이터 품질:</span>
                                  <span className={`ml-1 font-medium ${
                                    message.forecast.analysis.data_quality === '높음' ? 'text-green-600' :
                                    message.forecast.analysis.data_quality === '보통' ? 'text-yellow-600' : 'text-red-600'
                                  }`}>
                                    {message.forecast.analysis.data_quality}
                                  </span>
                                </div>
                                {message.forecast.analysis.seasonality_detected && (
                                  <div className="col-span-2">
                                    <span className="text-gray-500">계절성:</span>
                                    <span className="ml-1 font-medium text-blue-600">
                                      {message.forecast.analysis.seasonal_period}주기 패턴 감지됨
                                    </span>
                                  </div>
                                )}
                              </div>
                            </div>
                          )}
                          
                          {/* 예측값 */}
                          <div className="space-y-2">
                            {message.forecast.predictions?.map((pred: any, idx: number) => (
                              <div key={idx} className="bg-white rounded-lg px-4 py-3 border">
                                <div className="flex justify-between items-center">
                                  <div className="flex items-center gap-3">
                                    <span className="font-medium text-gray-800">{pred.period}</span>
                                    {pred.trend && (
                                      <span className={`text-xs px-2 py-1 rounded-full ${
                                        pred.trend === '증가' ? 'bg-green-100 text-green-700' :
                                        pred.trend === '감소' ? 'bg-red-100 text-red-700' : 'bg-gray-100 text-gray-700'
                                      }`}>
                                        {pred.trend}
                                      </span>
                                    )}
                                  </div>
                                  <div className="text-right">
                                    <div className="text-lg font-bold text-blue-600">
                                      {pred.predicted_value?.toLocaleString()}
                                    </div>
                                    <div className="text-xs text-gray-500">
                                      신뢰도: {Math.round(pred.confidence * 100)}%
                                    </div>
                                  </div>
                                </div>
                                
                                {/* 신뢰구간 (고급 예측인 경우) */}
                                {pred.confidence_interval && (
                                  <div className="mt-2 pt-2 border-t border-gray-100">
                                    <div className="text-xs text-gray-600">
                                      예측 범위: {pred.confidence_interval.lower?.toLocaleString()} ~ {pred.confidence_interval.upper?.toLocaleString()}
                                    </div>
                                    <div className="mt-1 bg-gray-200 rounded-full h-1">
                                      <div 
                                        className="bg-blue-500 h-1 rounded-full" 
                                        style={{ width: `${pred.confidence * 100}%` }}
                                      ></div>
                                    </div>
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                          
                          {/* 메타데이터 */}
                          {message.forecast.metadata && (
                            <div className="text-xs text-gray-600 mt-4 pt-3 border-t border-gray-200">
                              <div className="flex flex-wrap gap-4">
                                <span>데이터: {message.forecast.metadata.base_data_points}개 포인트</span>
                                <span>방법: {message.forecast.metadata.forecast_method}</span>
                                {message.forecast.metadata.model_accuracy && (
                                  <span>정확도: {Math.round(message.forecast.metadata.model_accuracy * 100)}%</span>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                    
                    {/* 오류 (Assistant만) */}
                    {message.role === 'assistant' && message.error && (
                      <div className="border-t pt-3">
                        <div className="text-sm font-medium mb-2 text-red-600">오류:</div>
                        <div className="bg-red-50 border border-red-200 rounded p-3 text-sm text-red-700">
                          {message.error}
                        </div>
                      </div>
                    )}
                    
                    {/* 타임스탬프 */}
                    <div className={`text-xs ${message.role === 'user' ? 'text-blue-200' : 'text-gray-500'}`}>
                      {message.timestamp.toLocaleTimeString()}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        ))}
        
        {/* 로딩 표시 */}
        {loading && (
          <div className="flex justify-start">
            <Card className="bg-white">
              <CardContent className="p-4">
                <div className="flex items-center gap-2">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                  <span className="text-sm text-gray-600">분석 중...</span>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* 입력 영역 */}
      <div className="bg-white border-t p-4">
        <div className="flex gap-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="데이터에 대해 궁금한 것을 물어보세요..."
            disabled={loading}
            className="flex-1"
          />
          <Button 
            onClick={handleSend} 
            disabled={loading || !input.trim()}
            className="px-6"
          >
            전송
          </Button>
        </div>
        <div className="text-xs text-gray-500 mt-2">
          Enter로 전송, Shift+Enter로 줄바꿈
        </div>
      </div>
    </div>
  )
} 