import re

# 파일 읽기
with open('backend/services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _generate_visualization 메서드를 실제 챗봇처럼 수정
old_method = '''    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:
        """결과를 시각화합니다."""
        if not results or len(results) < 2:
            return None
        
        try:
            # 데이터 분석
            columns = list(results[0].keys())
            numeric_columns = []
            text_columns = []
            
            for col in columns:
                if all(isinstance(row[col], (int, float)) for row in results if row[col] is not None):
                    numeric_columns.append(col)
                else:
                    text_columns.append(col)
            
            # 차트 타입 결정
            if len(numeric_columns) >= 2:
                chart_type = "line"  # scatter 대신 line 사용
                x_col = numeric_columns[0]
                y_col = numeric_columns[1]
            elif len(numeric_columns) == 1 and len(text_columns) >= 1:
                chart_type = "bar"
                x_col = text_columns[0]
                y_col = numeric_columns[0]
            elif len(numeric_columns) == 1:
                # 숫자형 컬럼이 하나만 있는 경우 (년도별 데이터)
                chart_type = "line"
                x_col = columns[0]  # 첫 번째 컬럼을 x축으로
                y_col = numeric_columns[0]
            else:
                return None
            
            # 차트 데이터 생성 (올바른 구조)
            chart_data = {
                "type": chart_type,
                "data": results[:50],  # 최대 50개
                "config": {
                    "x_axis": x_col,
                    "y_axis": y_col,
                    "title": f"분석 결과: {question[:50]}...",
                    "description": f"총 {len(results)}개 데이터 포인트"
                }
            }
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Visualization generation failed: {e}")
            return None'''

new_method = '''    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:
        """결과를 시각화합니다 - 실제 챗봇처럼 작동"""
        if not results or len(results) < 2:
            return None
        
        try:
            # 데이터 분석
            columns = list(results[0].keys())
            numeric_columns = []
            text_columns = []
            
            for col in columns:
                if all(isinstance(row[col], (int, float)) for row in results if row[col] is not None):
                    numeric_columns.append(col)
                else:
                    text_columns.append(col)
            
            # 질문 키워드 분석으로 차트 타입 결정
            question_lower = question.lower()
            
            # 시계열 데이터 (년도, 월, 일 포함)
            if any(keyword in question_lower for keyword in ['년', '월', '일', 'year', 'month', 'day', '시간', '기간', '추이', '변화']):
                chart_type = "line"
                x_col = columns[0]  # 첫 번째 컬럼 (보통 시간)
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 비교 데이터 (카테고리별)
            elif any(keyword in question_lower for keyword in ['비교', '순위', '상위', '하위', '구분', '분류']):
                chart_type = "bar"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 비율 데이터
            elif any(keyword in question_lower for keyword in ['비율', '구성', '분포', '퍼센트', '%']):
                chart_type = "pie"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 기본값: 데이터 특성에 따라
            elif len(numeric_columns) >= 2:
                chart_type = "line"
                x_col = numeric_columns[0]
                y_col = numeric_columns[1]
            elif len(numeric_columns) == 1 and len(text_columns) >= 1:
                chart_type = "bar"
                x_col = text_columns[0]
                y_col = numeric_columns[0]
            else:
                chart_type = "line"
                x_col = columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            
            # Chart.js 형식으로 데이터 변환
            if chart_type in ["line", "bar"]:
                labels = [str(row[x_col]) for row in results[:50]]
                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:50]]
                
                chart_data = {
                    "type": chart_type,
                    "data": {
                        "labels": labels,
                        "datasets": [{
                            "label": y_col,
                            "data": data_values,
                            "backgroundColor": "rgba(59, 130, 246, 0.5)",
                            "borderColor": "rgba(59, 130, 246, 1)",
                            "borderWidth": 2,
                            "fill": chart_type == "line"
                        }]
                    },
                    "config": {
                        "x_axis": x_col,
                        "y_axis": y_col,
                        "title": f"{question[:30]}...",
                        "description": f"총 {len(results)}개 데이터"
                    }
                }
            elif chart_type == "pie":
                labels = [str(row[x_col]) for row in results[:10]]  # 파이차트는 최대 10개
                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:10]]
                
                chart_data = {
                    "type": chart_type,
                    "data": {
                        "labels": labels,
                        "datasets": [{
                            "label": y_col,
                            "data": data_values,
                            "backgroundColor": [
                                "rgba(59, 130, 246, 0.8)",
                                "rgba(16, 185, 129, 0.8)",
                                "rgba(245, 158, 11, 0.8)",
                                "rgba(239, 68, 68, 0.8)",
                                "rgba(139, 92, 246, 0.8)",
                                "rgba(236, 72, 153, 0.8)",
                                "rgba(6, 182, 212, 0.8)",
                                "rgba(34, 197, 94, 0.8)",
                                "rgba(251, 146, 60, 0.8)",
                                "rgba(220, 38, 127, 0.8)"
                            ]
                        }]
                    },
                    "config": {
                        "x_axis": x_col,
                        "y_axis": y_col,
                        "title": f"{question[:30]}...",
                        "description": f"총 {len(results)}개 데이터"
                    }
                }
            else:
                return None
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Visualization generation failed: {e}")
            return None'''

# 교체 실행
new_content = content.replace(old_method, new_method)

# 파일 쓰기
with open('backend/services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("실제 챗봇 시각화 시스템 구현 완료!")
