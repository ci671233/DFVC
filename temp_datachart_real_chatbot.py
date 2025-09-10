import re

# 파일 읽기
with open('frontend/components/DataChart.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# DataChart 컴포넌트를 실제 챗봇답게 수정
old_interface = '''interface ChartData {
  type: string
  data: any[]
  config: {
    x_axis?: string
    y_axis?: string
    title: string
    description: string
  }
}'''

new_interface = '''interface ChartData {
  type: string
  data: {
    labels: string[]
    datasets: Array<{
      label: string
      data: number[]
      backgroundColor?: string | string[]
      borderColor?: string
      borderWidth?: number
      fill?: boolean
    }>
  }
  config: {
    x_axis?: string
    y_axis?: string
    title: string
    description: string
  }
}'''

# 교체 실행
new_content = content.replace(old_interface, new_interface)

# 차트 렌더링 로직도 수정
old_chart_rendering = '''  const processedData = {
    labels: data.labels || [],
    datasets: data.datasets || []
  }'''

new_chart_rendering = '''  const processedData = {
    labels: data.labels || [],
    datasets: data.datasets || [{
      label: '데이터',
      data: [],
      backgroundColor: 'rgba(59, 130, 246, 0.5)',
      borderColor: 'rgba(59, 130, 246, 1)',
      borderWidth: 1
    }]
  }'''

# 교체 실행
new_content = new_content.replace(old_chart_rendering, new_chart_rendering)

# 파일 쓰기
with open('frontend/components/DataChart.tsx', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("DataChart 실제 챗봇 스타일로 수정 완료!")
