import re

# 파일 읽기
with open('services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 더 간단하고 확실한 방법으로 수정
old_limit_logic = '''            # LIMIT 추가 (통계 쿼리는 제외)
            if "limit" not in sql_lower and not self._is_statistical_query(sql):
                sql += f" LIMIT {max_rows}"'''

new_limit_logic = '''            # LIMIT 추가 (통계 쿼리와 데이터 분석 쿼리는 제외)
            if "limit" not in sql_lower and not self._is_statistical_query(sql) and not self._is_data_analysis_query(sql):
                sql += f" LIMIT {max_rows}"'''

# 교체 실행
new_content = content.replace(old_limit_logic, new_limit_logic)

# _is_data_analysis_query 메서드 추가
method_to_add = '''
    def _is_data_analysis_query(self, sql: str) -> bool:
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
        return has_order_by and has_where and has_numeric_column
'''

# _execute_sql 메서드 다음에 추가
insert_point = '    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:'
new_content = new_content.replace(insert_point, method_to_add + '\n' + insert_point)

# 파일 쓰기
with open('services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("데이터 분석 쿼리 감지 로직 추가 완료!")
