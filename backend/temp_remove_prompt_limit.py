import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 프롬프트에서 LIMIT 관련 내용 제거
old_prompt = '''5. LIMIT을 사용하여 결과 수를 제한하세요
6. ORDER BY를 사용하여 결과를 정렬하세요

예시:
SELECT ... FROM ... WHERE ... ORDER BY ... LIMIT 100;'''

new_prompt = '''5. ORDER BY를 사용하여 결과를 정렬하세요
6. 통계 분석을 위해 전체 데이터를 조회하세요

예시:
SELECT ... FROM ... WHERE ... ORDER BY ...;'''

# 교체 실행
new_content = content.replace(old_prompt, new_prompt)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("프롬프트에서 LIMIT 제거 완료!")
