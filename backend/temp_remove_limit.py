import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# LIMIT 추가 로직을 완전히 제거
old_limit_logic = '''            # LIMIT 추가 (통계 쿼리와 데이터 분석 쿼리는 제외)
            if "limit" not in sql_lower and not self._is_statistical_query(sql) and not self._is_data_analysis_query(sql):
                sql += f" LIMIT {max_rows}"'''

new_limit_logic = '''            # LIMIT 제거 - 모든 쿼리에서 LIMIT을 사용하지 않음
            # 통계 및 데이터 분석을 위해 전체 데이터를 조회'''

# 교체 실행
new_content = content.replace(old_limit_logic, new_limit_logic)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("LIMIT 로직 완전 제거 완료!")
