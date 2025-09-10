import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _is_statistical_query 메서드를 더 정확하게 수정
old_method = '''    def _is_statistical_query(self, sql: str) -> bool:
        """통계 쿼리인지 확인합니다."""
        sql_lower = sql.lower()
        statistical_keywords = [
            'avg(', 'average(', 'mean(',
            'sum(', 'count(', 'max(', 'min(',
            'group by', 'having',
            'stddev', 'variance', 'median'
        ]
        return any(keyword in sql_lower for keyword in statistical_keywords)'''

new_method = '''    def _is_statistical_query(self, sql: str) -> bool:
        """통계 쿼리인지 확인합니다."""
        sql_lower = sql.lower()
        
        # 통계 함수가 있는지 확인
        statistical_functions = [
            'avg(', 'average(', 'mean(',
            'sum(', 'count(', 'max(', 'min(',
            'stddev', 'variance', 'median',
            'percentile', 'quantile'
        ]
        
        # GROUP BY, HAVING 절이 있는지 확인
        has_group_by = 'group by' in sql_lower
        has_having = 'having' in sql_lower
        
        # ORDER BY만 있고 통계 함수가 없는 경우도 통계 쿼리로 간주
        # (데이터 분포를 보기 위한 정렬)
        has_order_by = 'order by' in sql_lower
        has_where = 'where' in sql_lower
        
        # 통계 함수가 있거나, ORDER BY로 정렬된 데이터 분석 쿼리인 경우
        return (any(func in sql_lower for func in statistical_functions) or
                has_group_by or has_having or
                (has_order_by and has_where))'''

# 교체 실행
new_content = content.replace(old_method, new_method)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("통계 쿼리 감지 로직 개선 완료!")
