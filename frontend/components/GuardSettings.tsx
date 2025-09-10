'use client'

import { useState, useEffect } from 'react'
import { updateBotSettings } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

interface GuardSettingsProps {
  botId: number
  currentSettings?: {
    max_rows?: number
    timeout_seconds?: number
    blocked_keywords?: string[]
  }
  onUpdate?: () => void
}

export default function GuardSettings({ botId, currentSettings = {}, onUpdate }: GuardSettingsProps) {
  const [settings, setSettings] = useState({
    max_rows: currentSettings.max_rows || 1000,
    timeout_seconds: currentSettings.timeout_seconds || 30,
    blocked_keywords: (currentSettings.blocked_keywords || ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'TRUNCATE']).join(', ')
  })
  
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    setSaving(true)
    try {
      await updateBotSettings(botId, {
        guards: {
          max_rows: settings.max_rows,
          timeout_seconds: settings.timeout_seconds,
          blocked_keywords: settings.blocked_keywords.split(',').map(k => k.trim()).filter(k => k)
        }
      })
      
      onUpdate?.()
      alert('가드 설정이 저장되었습니다!')
    } catch (err) {
      console.error('Failed to save guard settings:', err)
      alert('가드 설정 저장에 실패했습니다.')
    } finally {
      setSaving(false)
    }
  }

  const resetToDefault = () => {
    setSettings({
      max_rows: 1000,
      timeout_seconds: 30,
      blocked_keywords: 'DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE'
    })
  }

  return (
    <div className="space-y-6">
      {/* 헤더 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            🛡️ 보안 가드 설정
          </CardTitle>
          <CardDescription>
            챗봇의 보안과 성능을 위한 기본 제한 사항을 설정하세요.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2">
            <Button onClick={handleSave} disabled={saving}>
              {saving ? '저장 중...' : '설정 저장'}
            </Button>
            <Button variant="outline" onClick={resetToDefault}>
              기본값으로 초기화
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* 성능 제한 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">성능 제한</CardTitle>
          <CardDescription>
            쿼리 실행 시 성능과 리소스 사용량을 제한합니다.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="max-rows">최대 결과 행 수</Label>
              <Input
                id="max-rows"
                type="number"
                value={settings.max_rows}
                onChange={(e) => setSettings(prev => ({ ...prev, max_rows: parseInt(e.target.value) || 1000 }))}
                min="1"
                max="10000"
              />
              <p className="text-xs text-gray-600 mt-1">
                쿼리 결과로 반환할 수 있는 최대 행 수입니다.
              </p>
            </div>
            
            <div>
              <Label htmlFor="timeout">쿼리 타임아웃 (초)</Label>
              <Input
                id="timeout"
                type="number"
                value={settings.timeout_seconds}
                onChange={(e) => setSettings(prev => ({ ...prev, timeout_seconds: parseInt(e.target.value) || 30 }))}
                min="5"
                max="300"
              />
              <p className="text-xs text-gray-600 mt-1">
                쿼리 실행 최대 대기 시간입니다.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 보안 설정 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">보안 설정</CardTitle>
          <CardDescription>
            위험한 SQL 키워드를 차단합니다.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label htmlFor="blocked-keywords">차단 키워드</Label>
            <Textarea
              id="blocked-keywords"
              value={settings.blocked_keywords}
              onChange={(e) => setSettings(prev => ({ ...prev, blocked_keywords: e.target.value }))}
              placeholder="DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE"
              rows={3}
            />
            <p className="text-xs text-gray-600 mt-1">
              쉼표로 구분하여 입력하세요. 대소문자 구분하지 않습니다.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* 현재 설정 미리보기 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">설정 미리보기</CardTitle>
          <CardDescription>
            현재 설정된 가드 규칙을 확인하세요.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="bg-gray-50 rounded-lg p-4 space-y-2 text-sm">
            <div><strong>최대 결과:</strong> {settings.max_rows.toLocaleString()}행</div>
            <div><strong>타임아웃:</strong> {settings.timeout_seconds}초</div>
            <div><strong>차단 키워드:</strong> {settings.blocked_keywords || '없음'}</div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
