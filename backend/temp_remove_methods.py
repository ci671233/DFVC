import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# _is_statistical_query 메서드 제거
old_method1 = '''    def _is_statistical_query(self, sql: str) -> bool:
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

# _is_data_analysis_query 메서드 제거
old_method2 = '''    def _is_data_analysis_query(self, sql: str) -> bool:
        """데이터 분석 쿼리인지 확인합니다."""
        sql_lower = sql.lower()
        
        # ORDER BY로 정렬된 쿼리는 데이터 분석용으로 간주
        has_order_by = 'order by' in sql_lower
        has_where = 'where' in sql_lower
        
        # 숫자형 컬럼을 정렬하는 경우 (통계 분석)
        numeric_columns = [
            'stdnt', 'student', '학생', '학급', 'class',
            'avg', 'average', '평균', 'mean',
            'count', '카운트', 'cnt',
            'sum', '합계', 'total',
            'max', '최대', 'maximum',
            'min', '최소', 'minimum'
        ]
        
        has_numeric_column = any(col in sql_lower for col in numeric_columns)
        
        # ORDER BY + WHERE + 숫자형 컬럼이면 데이터 분석 쿼리
        return has_order_by and has_where and has_numeric_column'''

# 두 메서드 모두 제거
new_content = content.replace(old_method1, '')
new_content = new_content.replace(old_method2, '')

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("불필요한 메서드들 제거 완료!")
