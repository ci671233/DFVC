import re

# 파일 읽기
with open('backend/services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _generate_visualization 메서드를 올바른 구조로 수정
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
                chart_type = "scatter"
                x_col = numeric_columns[0]
                y_col = numeric_columns[1]
            elif len(numeric_columns) == 1 and len(text_columns) >= 1:
                chart_type = "bar"
                x_col = text_columns[0]
                y_col = numeric_columns[0]
            elif len(text_columns) >= 2:
                chart_type = "pie"
                x_col = text_columns[0]
                y_col = text_columns[1] if len(text_columns) > 1 else None
            else:
                return None
            
            # 차트 데이터 생성
            chart_data = {
                "type": chart_type,
                "data": {
                    "labels": [str(row[x_col]) for row in results[:20]],  # 최대 20개
                    "datasets": [{
                        "label": y_col if y_col else "Count",
                        "data": [row[y_col] if y_col else 1 for row in results[:20]],
                        "backgroundColor": "rgba(59, 130, 246, 0.5)",
                        "borderColor": "rgba(59, 130, 246, 1)",
                        "borderWidth": 1
                    }]
                },
                "options": {
                    "responsive": True,
                    "plugins": {
                        "title": {
                            "display": True,
                            "text": f"분석 결과: {question[:50]}..."
                        }
                    }
                }
            }
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Visualization generation failed: {e}")
            return None'''

new_method = '''    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:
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

# 교체 실행
new_content = content.replace(old_method, new_method)

# 파일 쓰기
with open('backend/services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("시각화 메서드 수정 완료!")
