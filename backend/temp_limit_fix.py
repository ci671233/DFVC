import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 기존 LIMIT 로직을 찾아서 교체
old_limit_logic = '''            # LIMIT 추가
            if "limit" not in sql_lower:
                sql += f" LIMIT {max_rows}"'''

new_limit_logic = '''            # LIMIT 추가 (통계 쿼리는 제외)
            if "limit" not in sql_lower and not self._is_statistical_query(sql):
                sql += f" LIMIT {max_rows}"'''

# 교체 실행
new_content = content.replace(old_limit_logic, new_limit_logic)

# _is_statistical_query 메서드 추가
method_to_add = '''
    def _is_statistical_query(self, sql: str) -> bool:
        """통계 쿼리인지 확인합니다."""
        sql_lower = sql.lower()
        statistical_keywords = [
            'avg(', 'average(', 'mean(',
            'sum(', 'count(', 'max(', 'min(',
            'group by', 'having',
            'stddev', 'variance', 'median'
        ]
        return any(keyword in sql_lower for keyword in statistical_keywords)
'''

# _execute_sql 메서드 다음에 추가
insert_point = '    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:'
new_content = new_content.replace(insert_point, method_to_add + '\n' + insert_point)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("LIMIT 로직 수정 완료!")
