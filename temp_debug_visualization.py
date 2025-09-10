import re

# 파일 읽기
with open('backend/services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _generate_visualization 메서드에 디버깅 로그 추가
old_debug = '''            # Chart.js 형식으로 데이터 변환
            if chart_type in ["line", "bar"]:
                labels = [str(row[x_col]) for row in results[:50]]
                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:50]]'''

new_debug = '''            # Chart.js 형식으로 데이터 변환
            logger.info(f"Chart type: {chart_type}, x_col: {x_col}, y_col: {y_col}")
            logger.info(f"Sample data: {results[:3]}")
            
            if chart_type in ["line", "bar"]:
                labels = [str(row[x_col]) for row in results[:50]]
                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:50]]
                logger.info(f"Labels: {labels[:5]}")
                logger.info(f"Data values: {data_values[:5]}")'''

# 교체 실행
new_content = content.replace(old_debug, new_debug)

# 파일 쓰기
with open('backend/services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("디버깅 로그 추가 완료!")
