import re

# 파일 읽기
with open('frontend/components/DataChart.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 컴포넌트 시작 부분에 더 강력한 안전성 검사 추가
old_component_start = '''export default function DataChart({ chartData }: DataChartProps) {
  if (!chartData || !chartData.data || chartData.data.length === 0) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded p-4 text-center text-gray-500">
        시각화할 데이터가 없습니다.
      </div>
    )
  }'''

new_component_start = '''export default function DataChart({ chartData }: DataChartProps) {
  // 강력한 안전성 검사
  if (!chartData || !chartData.data || chartData.data.length === 0) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded p-4 text-center text-gray-500">
        시각화할 데이터가 없습니다.
      </div>
    )
  }

  // config 안전성 검사
  if (!chartData.config) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded p-4 text-center text-gray-500">
        차트 설정이 없습니다.
      </div>
    )
  }'''

# 교체 실행
new_content = content.replace(old_component_start, new_component_start)

# 파일 쓰기
with open('frontend/components/DataChart.tsx', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("DataChart 포괄적 안전성 검사 추가 완료!")
