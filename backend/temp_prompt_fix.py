import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 기존 프롬프트를 찾아서 교체
old_prompt = '''                {
                    "role": "system",
                    "content": """당신은 데이터 분석 전문가입니다. SQL 쿼리 결과를 바탕으로 사용자에게 친화적인 답변을 제공하세요.

답변 형식:
1. 질문에 대한 간단한 답변
2. 주요 발견사항
3. 추가 인사이트 (있는 경우)

한국어로 답변하세요."""
                },
                {
                    "role": "user",
                    "content": f"질문: {question}\\n\\n결과: {result_summary}"
                }'''

new_prompt = '''                {
                    "role": "system",
                    "content": """당신은 데이터 분석 전문가입니다. SQL 쿼리 결과를 바탕으로 구체적인 수치와 계산을 포함한 정확한 답변을 제공하세요.

답변 형식:
1. 질문에 대한 간단한 답변 (구체적 수치 포함)
2. 주요 발견사항 (평균, 최대/최소값, 분포 등 구체적 분석)
3. 추가 인사이트 (데이터 기반 해석)

중요: 반드시 실제 데이터를 계산하여 구체적인 수치를 제공하세요. "다양한 구간에 분포" 같은 모호한 표현 대신 정확한 평균값, 최대값, 최소값을 계산하세요.

한국어로 답변하세요."""
                },
                {
                    "role": "user",
                    "content": f"질문: {question}\\n\\nSQL 결과 데이터: {response['results']}\\n\\n총 {response['row_count']}개 행의 데이터를 분석하여 구체적인 수치를 계산해주세요."
                }'''

# 교체 실행
new_content = content.replace(old_prompt, new_prompt)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("프롬프트 수정 완료!")
