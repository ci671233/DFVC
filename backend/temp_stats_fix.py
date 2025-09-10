import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _is_statistical_query 메서드를 더 포괄적으로 수정
old_method = '''    def _is_statistical_query(self, sql: str) -> bool:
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
        
        # ORDER BY로 정렬된 데이터 분석 쿼리 (통계 분석용)
        has_order_by = 'order by' in sql_lower
        has_where = 'where' in sql_lower
        
        # 숫자형 컬럼을 ORDER BY하는 경우 (통계 분석)
        numeric_order_patterns = [
            r'order by.*\d+',  # 숫자로 끝나는 컬럼
            r'order by.*avg',  # 평균 관련
            r'order by.*count',  # 카운트 관련
            r'order by.*sum',   # 합계 관련
            r'order by.*max',   # 최대값 관련
            r'order by.*min',   # 최소값 관련
        ]
        
        has_numeric_order = any(re.search(pattern, sql_lower) for pattern in numeric_order_patterns)
        
        # 통계 함수가 있거나, GROUP BY/HAVING이 있거나, 
        # ORDER BY로 정렬된 데이터 분석 쿼리인 경우
        return (any(func in sql_lower for func in statistical_functions) or
                has_group_by or has_having or
                (has_order_by and has_where) or
                has_numeric_order)'''

# 교체 실행
new_content = content.replace(old_method, new_method)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("통계 쿼리 감지 로직 개선 완료!")
