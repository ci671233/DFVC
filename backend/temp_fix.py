import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 기존 return response 부분을 찾아서 교체
old_pattern = r'            # 7\. 최종 답변 생성 \(Summarizer\)\n            answer = await self\._generate_answer\(question, response\)\n            response\["answer"\] = answer\n            \n            return response'

new_code = '''            # 7. 최종 답변 생성 (Summarizer)
            answer = await self._generate_answer(question, response)
            response["answer"] = answer
            
            # 8. API 스키마에 맞는 응답 형식으로 변환
            return {
                "id": self.bot_id,
                "question": question,
                "answer": answer,
                "table": results,
                "chart": response.get("chart"),
                "forecast": response.get("forecast"),
                "evidence": {
                    "sql": refined_sql,
                    "row_count": len(results)
                },
                "meta": {
                    "bot_id": self.bot_id,
                    "model_profile": self.bot.model_profile,
                    "enabled_features": self.bot.enabled_features
                },
                "status": "success",
                "latency_ms": 0  # TODO: 실제 지연시간 측정
            }'''

# 교체 실행
new_content = re.sub(old_pattern, new_code, content, flags=re.MULTILINE)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("수정 완료!")
