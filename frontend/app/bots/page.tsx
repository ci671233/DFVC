'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { getBots, deleteBot } from '@/lib/api'
import { Bot } from '@/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export default function BotsPage() {
  const [bots, setBots] = useState<Bot[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchBots = async () => {
      try {
        const data = await getBots()
        setBots(data)
      } catch (err) {
        setError('Failed to fetch bots')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }

    fetchBots()
  }, [])

  const handleDeleteBot = async (botId: number, botName: string) => {
    if (!confirm(`정말로 "${botName}" 봇을 삭제하시겠습니까?`)) {
      return
    }

    try {
      await deleteBot(botId)
      setBots(prev => prev.filter(bot => bot.id !== botId))
    } catch (err) {
      console.error('Bot deletion failed:', err)
      setError('봇 삭제에 실패했습니다')
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-lg">Loading bots...</div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-lg text-red-600">{error}</div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">내 봇</h1>
          <p className="text-gray-600">생성한 챗봇들을 관리하세요</p>
        </div>
        <Link href="/bots/new">
          <Button size="lg">새 봇 만들기</Button>
        </Link>
      </div>

      {bots.length === 0 ? (
        <div className="text-center py-12">
          <div className="text-gray-500 mb-4">
            <svg className="w-16 h-16 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <h3 className="text-xl font-semibold mb-2">아직 봇이 없습니다</h3>
          <p className="text-gray-600 mb-6">첫 번째 챗봇을 만들어 보세요!</p>
          <Link href="/bots/new">
            <Button>새 봇 만들기</Button>
          </Link>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {bots.map((bot) => (
            <Card key={bot.id} className="hover:shadow-lg transition-shadow">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>{bot.name}</span>
                  <span className={`px-2 py-1 text-xs rounded-full ${
                    bot.enabled_features.length > 0 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-gray-100 text-gray-800'
                  }`}>
                    {bot.enabled_features.length > 0 ? '활성' : '비활성'}
                  </span>
                </CardTitle>
                <CardDescription>
                  {bot.description || '설명이 없습니다'}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 mb-4">
                  <div className="text-sm">
                    <span className="font-medium">기능:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {bot.enabled_features.length > 0 ? (
                        bot.enabled_features.map((feature) => (
                          <span key={feature} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                            {feature}
                          </span>
                        ))
                      ) : (
                        <span className="text-gray-500 text-xs">없음</span>
                      )}
                    </div>
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">임베드 모드:</span> {bot.embed_mode}
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">생성일:</span> {new Date(bot.created_at).toLocaleDateString()}
                  </div>
                </div>
                
                <div className="flex gap-2">
                  <Link href={`/bots/${bot.id}/chat`} className="flex-1">
                    <Button variant="default" size="sm" className="w-full">
                      채팅
                    </Button>
                  </Link>
                  <Link href={`/bots/${bot.id}/settings`} className="flex-1">
                    <Button variant="outline" size="sm" className="w-full">
                      설정
                    </Button>
                  </Link>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={() => handleDeleteBot(bot.id, bot.name)}
                    className="text-red-600 hover:text-red-700 hover:border-red-300"
                  >
                    삭제
                  </Button>
                </div>

                {bot.embed_url && (
                  <div className="mt-3 pt-3 border-t">
                    <div className="text-xs text-gray-500 mb-1">임베드 URL:</div>
                    <code className="text-xs bg-gray-100 p-2 rounded block overflow-x-auto">
                      {bot.embed_url}
                    </code>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
} 