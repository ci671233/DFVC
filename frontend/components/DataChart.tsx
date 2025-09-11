'use client'

import React from 'react'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'
import { Bar, Line, Pie, Doughnut, Scatter } from 'react-chartjs-2'

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
)

interface ChartData {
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
}

interface DataChartProps {
  chartData: ChartData
}

export default function DataChart({ chartData }: DataChartProps) {
  // 강력한 안전성 검사
  if (!chartData || !chartData.data || !chartData.data.labels || !chartData.data.datasets) {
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
  }

  const { type, data, config } = chartData
  const { title, description } = config

  // Chart.js 옵션 설정
  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top' as const,
      },
      title: {
        display: true,
        text: title || "차트",
      },
      tooltip: {
        mode: 'index' as const,
        intersect: false,
      },
    },
    scales: type === 'pie' || type === 'doughnut' ? undefined : {
      x: {
        display: true,
        title: {
          display: true,
          text: config.x_axis || 'X축'
        }
      },
      y: {
        display: true,
        title: {
          display: true,
          text: config.y_axis || 'Y축'
        }
      }
    }
  }

  // 차트 렌더링
  const renderChart = () => {
    switch (type) {
      case 'bar':
        return <Bar data={data} options={chartOptions} />
      case 'line':
        return <Line data={data} options={chartOptions} />
      case 'pie':
        return <Pie data={data} options={{
          ...chartOptions,
          plugins: {
            ...chartOptions.plugins,
            legend: {
              position: 'right' as const,
            }
          }
        }} />
      case 'doughnut':
        return <Doughnut data={data} options={{
          ...chartOptions,
          plugins: {
            ...chartOptions.plugins,
            legend: {
              position: 'right' as const,
            }
          }
        }} />
      case 'scatter':
        return <Scatter data={data} options={chartOptions} />
      default:
        return (
          <div className="text-center text-gray-500">
            지원하지 않는 차트 타입: {type}
          </div>
        )
    }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
        {description && (
          <p className="text-sm text-gray-600 mt-1">{description}</p>
        )}
      </div>
      <div className="h-96">
        {renderChart()}
      </div>
    </div>
  )
}