"""
Phase 4: Chatbot Service - 자연어 질문을 SQL로 변환하고 실행
"""

import logging
import json
import re
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
import numpy as np
from decimal import Decimal

from models.database import Bot, DBConnection, CatalogVersion, CatalogTable, CatalogColumn, CatalogJoin
from services.model_hub import ModelHub, ModelRole
from services.embedding import EmbeddingService

logger = logging.getLogger(__name__)

class ChatbotService:
    """챗봇 서비스 - 자연어 질문을 SQL로 변환하고 실행"""
    
    def __init__(self, db: Session, bot_id: int):
        self.db = db
        self.bot_id = bot_id
        self.bot = None
        self.db_conn = None
        self.catalog = None
        self.model_hub = None
        self.embedding_service = None
        
        # 봇 정보 로드
        self._load_bot()
        
        # DB 연결 정보 로드
        self._load_db_connection()
        
        # 카탈로그 로드
        self._load_catalog()
        
        # 모델 허브 초기화
        self.model_hub = ModelHub(db, user_id="user_123")
        
        # 임베딩 서비스 초기화
        self.embedding_service = EmbeddingService(db)
    
    def _load_bot(self):
        """봇 정보를 로드합니다."""
        self.bot = self.db.query(Bot).filter(Bot.id == self.bot_id).first()
        if not self.bot:
            raise ValueError(f"Bot not found: {self.bot_id}")
    
    def _load_db_connection(self):
        """DB 연결 정보를 로드합니다."""
        self.db_conn = self.db.query(DBConnection).filter(DBConnection.id == self.bot.db_conn_id).first()
        if not self.db_conn:
            raise ValueError(f"DB connection not found: {self.bot.db_conn_id}")
    
    def _load_catalog(self):
        """카탈로그 정보를 로드합니다."""
        # 최신 카탈로그 버전 조회
        catalog_version = self.db.query(CatalogVersion).filter(
            CatalogVersion.db_conn_id == self.bot.db_conn_id,
            CatalogVersion.bot_id == self.bot_id
        ).order_by(CatalogVersion.created_at.desc()).first()
        
        if not catalog_version:
            raise ValueError("No catalog found for this bot")
        
        # 테이블 정보 로드
        tables = self.db.query(CatalogTable).filter(
            CatalogTable.version_id == catalog_version.id,
            CatalogTable.selected == True
        ).all()
        
        # 컬럼 정보 로드
        columns = self.db.query(CatalogColumn).filter(
            CatalogColumn.version_id == catalog_version.id,
            CatalogColumn.selected == True
        ).all()
        
        # 조인 관계 로드
        joins = self.db.query(CatalogJoin).filter(
            CatalogJoin.version_id == catalog_version.id
        ).all()
        
        # 딕셔너리로 변환
        self.catalog = {
            "tables": [
                {
                    "schema": table.schema,
                    "table": table.table,
                    "comment": table.comment,
                    "tags": table.tags,
                    "selected": table.selected
                }
                for table in tables
            ],
            "columns": [
                {
                    "schema": col.schema,
                    "table": col.table,
                    "column": col.column,
                    "dtype": col.dtype,
                    "comment": col.comment,
                    "role": col.role,
                    "synonyms": col.synonyms,
                    "selected": col.selected
                }
                for col in columns
            ],
            "joins": [
                {
                    "from_schema": join.from_schema,
                    "from_table": join.from_table,
                    "from_col": join.from_col,
                    "to_schema": join.to_schema,
                    "to_table": join.to_table,
                    "to_col": join.to_col,
                    "join_type": join.join_type
                }
                for join in joins
            ]
        }
    
    async def process_query(self, question: str) -> Dict[str, Any]:
        """자연어 질문을 처리하여 SQL을 생성하고 실행합니다."""
        try:
            logger.info(f"Processing query: {question}")
            
            # 1. SQL 계획 생성 (Planner)
            sql_plan = await self._generate_sql_plan(question)
            logger.info(f"Generated SQL plan: {sql_plan}")
            
            # 2. SQL 검증 및 교정 (Refiner)
            refined_sql = await self._refine_sql(sql_plan, question)
            logger.info(f"Refined SQL: {refined_sql}")
            
            # 3. SQL 실행
            results = await self._execute_sql(refined_sql)
            logger.info(f"SQL executed successfully, {len(results)} rows returned")
            
            # 4. 결과 분석 및 응답 생성
            response = {
                "sql": refined_sql,
                "results": results,
                "row_count": len(results)
            }
            
            # 5. 시각화 생성 (활성화된 경우)
            if "visualization" in self.bot.enabled_features:
                chart_data = self._generate_visualization(results, question)
                if chart_data:
                    response["chart"] = chart_data
            
            # 6. 예측 분석 (활성화된 경우)
            if "forecast" in self.bot.enabled_features:
                forecast_data = self._generate_forecast(results, question)
                if forecast_data:
                    response["forecast"] = forecast_data
            
            # 7. 최종 답변 생성 (Summarizer)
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
            }
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            raise
    
    async def _generate_sql_plan(self, question: str) -> str:
        """자연어 질문을 SQL 계획으로 변환합니다."""
        try:
            # 카탈로그 정보를 컨텍스트로 사용
            catalog_context = self._get_catalog_context()
            
            # Planner 모델 호출
            model_profile = self.bot.model_profile or {}
            planner_model = model_profile.get("planner", "llama3.2:3b")
            
            # 예측 질문 감지 - 더 포괄적인 키워드 추가
            is_forecast_question = any(keyword in question.lower() for keyword in [
                '예측', '예상', '전망', 'forecast', 'predict', '예상치', '향후', '미래',
                '부터', '까지', '기간', '년도', '년간', '년부터', '년까지'
            ])
            
            # 연도 범위가 포함된 질문도 예측으로 간주
            if not is_forecast_question:
                year_range_pattern = r'\d{4}년.*\d{4}년'
                if re.search(year_range_pattern, question):
                    is_forecast_question = True
            
            # 예측을 위한 과거 데이터 조회 로직
            if is_forecast_question:
                # 현재 연도 추출 (예: "2024년 예측" → 2024)
                current_year = 2024  # 기본값
                year_match = re.search(r'(\d{4})년', question)
                if year_match:
                    current_year = int(year_match.group(1))
                
                # 과거 데이터 조회 조건 추가
                forecast_context = f"""
예측 질문 감지: {question}

중요한 예측 규칙:
1. 예측을 위해서는 과거 데이터가 필요합니다
2. 현재 연도({current_year})보다 이전의 데이터만 조회하세요
3. 시간 순서대로 정렬하여 트렌드를 파악할 수 있도록 하세요
4. 최소 3년 이상의 과거 데이터를 조회하세요
5. 연도별, 월별, 분기별 등 시간 단위로 그룹화하세요
6. 미래 연도는 조회하지 마세요 (예: 2024년 이후 데이터)

예시:
- "2024년부터 2026년까지 예측" → WHERE year < 2024
- "2024년 예측" → WHERE year < 2024
- "내년 예상" → WHERE year < 최댓값
- "향후 3년 전망" → WHERE year < 최댓값
"""
            else:
                forecast_context = ""

            messages = [
                {
                    "role": "system",
                    "content": f"""당신은 SQL 생성 전문가입니다. 사용자의 자연어 질문을 분석하여 정확한 SQL을 생성하세요.

사용 가능한 테이블과 컬럼:
{catalog_context}

중요한 규칙:
1. 정확한 테이블명과 컬럼명을 사용하세요
2. 적절한 JOIN을 사용하세요
3. WHERE 절을 사용하여 필터링하세요
4. ORDER BY를 사용하여 정렬하세요
5. 통계 분석을 위해 전체 데이터를 조회하세요
6. 시간 관련 컬럼이 있다면 ORDER BY로 시간순 정렬하세요

{forecast_context}

응답 형식:
```sql
SELECT ... FROM ... WHERE ... ORDER BY ...;
```"""
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
            
            result = await self.model_hub.call_model(planner_model, messages)
            sql_plan = result["content"].strip()
            
            # SQL 블록에서 추출
            if "```sql" in sql_plan:
                sql_plan = sql_plan.split("```sql")[1].split("```")[0].strip()
            elif "```" in sql_plan:
                sql_plan = sql_plan.split("```")[1].split("```")[0].strip()
            
            return sql_plan
            
        except Exception as e:
            logger.error(f"SQL plan generation failed: {e}")
            raise
    
    async def _refine_sql(self, sql_plan: str, question: str) -> str:
        """SQL을 검증하고 교정합니다."""
        try:
            model_profile = self.bot.model_profile or {}
            refiner_model = model_profile.get("refiner", "llama3.2:3b")
            
            # 예측 질문 감지
            is_forecast_question = any(keyword in question.lower() for keyword in [
                '예측', '예상', '전망', 'forecast', 'predict', '예상치', '향후', '미래',
                '부터', '까지', '기간', '년도', '년간', '년부터', '년까지'
            ])
            
            # 연도 범위가 포함된 질문도 예측으로 간주
            if not is_forecast_question:
                year_range_pattern = r'\d{4}년.*\d{4}년'
                if re.search(year_range_pattern, question):
                    is_forecast_question = True
            
            # 예측 질문인 경우 특별한 지침 제공
            if is_forecast_question:
                system_content = """당신은 SQL 검증 전문가입니다. 주어진 SQL을 검토하고 오류를 수정하세요.

중요한 예측 질문 규칙:
1. 예측을 위해서는 과거 데이터만 조회해야 합니다
2. 현재 연도보다 이전의 데이터만 사용하세요
3. 시간 조건을 변경하지 마세요 (예: < 연도, <= 연도-1 등)
4. 문법 오류만 수정하고 데이터 범위는 유지하세요
5. 미래 연도는 절대 조회하지 마세요

검토 사항:
1. 문법 오류 확인
2. 테이블명/컬럼명 정확성 확인
3. JOIN 조건 확인
4. WHERE 절 최적화 (단, 시간 조건은 유지)
5. 성능 개선

수정된 SQL만 반환하세요."""
            else:
                system_content = """당신은 SQL 검증 전문가입니다. 주어진 SQL을 검토하고 오류를 수정하세요.

검토 사항:
1. 문법 오류 확인
2. 테이블명/컬럼명 정확성 확인
3. JOIN 조건 확인
4. WHERE 절 최적화
5. 성능 개선

수정된 SQL만 반환하세요."""
            
            messages = [
                {
                    "role": "system",
                    "content": system_content
                },
                {
                    "role": "user",
                    "content": f"질문: {question}\n\nSQL: {sql_plan}"
                }
            ]
            
            result = await self.model_hub.call_model(refiner_model, messages)
            refined_sql = result["content"].strip()
            
            # SQL 블록에서 추출
            if "```sql" in refined_sql:
                refined_sql = refined_sql.split("```sql")[1].split("```")[0].strip()
            elif "```" in refined_sql:
                refined_sql = refined_sql.split("```")[1].split("```")[0].strip()
            
            return refined_sql
            
        except Exception as e:
            logger.error(f"SQL refinement failed: {e}")
            # 검증 실패 시 원본 SQL 반환
            return sql_plan
    
    async def _execute_sql(self, sql: str) -> List[Dict[str, Any]]:
        """SQL을 실행하고 결과를 반환합니다."""
        try:
            # 가드 설정 적용
            guards = self.bot.guards or {}
            max_rows = guards.get("max_rows", 1000)
            timeout_seconds = guards.get("timeout_seconds", 30)
            blocked_keywords = guards.get("blocked_keywords", [])
            
            # 차단된 키워드 확인
            sql_lower = sql.lower()
            for keyword in blocked_keywords:
                if keyword.lower() in sql_lower:
                    raise ValueError(f"Blocked keyword detected: {keyword}")
            
            # LIMIT 제거 - 모든 쿼리에서 LIMIT을 사용하지 않음
            # 통계 및 데이터 분석을 위해 전체 데이터를 조회
            
            # DB 연결 문자열 생성
            if self.db_conn.type == "postgres":
                from sqlalchemy import create_engine
                engine = create_engine(
                    f"postgresql://{self.db_conn.ro_user}:{self.db_conn.ro_password}@{self.db_conn.host}:{self.db_conn.port}/{self.db_conn.database}",
                    connect_args={}
                )
            elif self.db_conn.type == "db2":
                from sqlalchemy import create_engine
                engine = create_engine(
                    f"db2+ibm_db://{self.db_conn.ro_user}:{self.db_conn.ro_password}@{self.db_conn.host}:{self.db_conn.port}/{self.db_conn.database}",
                    connect_args={}
                )
            else:
                raise ValueError(f"Unsupported database type: {self.db_conn.type}")
            
            # SQL 실행
            with engine.connect() as conn:
                result = conn.execute(text(sql))
                rows = result.fetchall()
                columns = result.keys()
                
                # 결과를 딕셔너리 리스트로 변환
                return [
                    {str(col): value for col, value in zip(columns, row)}
                    for row in rows
                ]
                
        except Exception as e:
            logger.error(f"SQL execution failed: {e}")
            raise
    






    def _generate_visualization(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:
        """결과를 시각화합니다 - 실제 챗봇처럼 작동"""
        if not results or len(results) < 2:
            return None
        
        try:
            # 데이터 분석
            columns = list(results[0].keys())
            numeric_columns = []
            text_columns = []
            
            for col in columns:
                if all(isinstance(row[col], (int, float)) for row in results if row[col] is not None):
                    numeric_columns.append(col)
                else:
                    text_columns.append(col)
            
            # 질문 키워드 분석으로 차트 타입 결정
            question_lower = question.lower()
            
            # 1. 명시적인 차트 타입 요청을 가장 우선순위로 확인
            if any(keyword in question_lower for keyword in ['선그래프', '선 그래프', 'line chart', 'line graph', 'line']):
                chart_type = "line"
                x_col = columns[0]  # 첫 번째 컬럼 (보통 시간)
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            elif any(keyword in question_lower for keyword in ['막대그래프', '막대 그래프', 'bar chart', 'bar graph', 'bar']):
                chart_type = "bar"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            elif any(keyword in question_lower for keyword in ['파이차트', '파이 차트', 'pie chart', 'pie graph', 'pie']):
                chart_type = "pie"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            elif any(keyword in question_lower for keyword in ['도넛차트', '도넛 차트', 'doughnut chart', 'doughnut graph', 'doughnut']):
                chart_type = "doughnut"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            elif any(keyword in question_lower for keyword in ['산점도', '산점 그래프', 'scatter chart', 'scatter graph', 'scatter']):
                chart_type = "scatter"
                x_col = numeric_columns[0] if len(numeric_columns) >= 2 else columns[0]
                y_col = numeric_columns[1] if len(numeric_columns) >= 2 else columns[1]
            # 2. 범용 시각화 키워드 분석
            elif any(keyword in question_lower for keyword in ['대시보드', '종합', '전체', '모든', 'dashboard']):
                chart_type = "dashboard"
                x_col = columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 3. 시계열 데이터 (시간 관련) - 명시적 요청이 없을 때만
            elif any(keyword in question_lower for keyword in ['년', '월', '일', '시간', '기간', '추이', '변화', '트렌드', 'year', 'month', 'day', 'time', 'trend', 'change']):
                chart_type = "line"
                x_col = columns[0]  # 첫 번째 컬럼 (보통 시간)
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 4. 비교 데이터 (카테고리별) - 명시적 요청이 없을 때만
            elif any(keyword in question_lower for keyword in ['비교', '순위', '상위', '하위', '구분', '분류', '대비', 'compare', 'ranking', 'top', 'bottom']):
                chart_type = "bar"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 5. 비율 데이터 - 명시적 요청이 없을 때만
            elif any(keyword in question_lower for keyword in ['비율', '구성', '분포', '퍼센트', '%', '점유율', 'ratio', 'percentage', 'distribution', 'share']):
                chart_type = "pie"
                x_col = text_columns[0] if text_columns else columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            # 6. 상관관계 데이터 - 명시적 요청이 없을 때만
            elif any(keyword in question_lower for keyword in ['상관관계', '관계', '연관', '상관', 'correlation', 'relationship', 'association']):
                chart_type = "scatter"
                x_col = numeric_columns[0] if len(numeric_columns) >= 2 else columns[0]
                y_col = numeric_columns[1] if len(numeric_columns) >= 2 else columns[1]
            # 7. 기본값: 데이터 특성에 따라
            elif len(numeric_columns) >= 2:
                chart_type = "line"
                x_col = numeric_columns[0]
                y_col = numeric_columns[1]
            elif len(numeric_columns) == 1 and len(text_columns) >= 1:
                chart_type = "bar"
                x_col = text_columns[0]
                y_col = numeric_columns[0]
            else:
                chart_type = "line"
                x_col = columns[0]
                y_col = numeric_columns[0] if numeric_columns else columns[1]
            
            # Chart.js 형식으로 데이터 변환
            logger.info(f"Chart type: {chart_type}, x_col: {x_col}, y_col: {y_col}")
            logger.info(f"Sample data: {results[:3]}")
            
            if chart_type in ["line", "bar"]:
                labels = [str(row[x_col]) for row in results[:50]]
                data_values = []
                for row in results[:50]:
                    value = row[y_col]
                    if isinstance(value, (int, float)):
                        data_values.append(float(value))
                    elif isinstance(value, Decimal):
                        data_values.append(float(value))
                    else:
                        data_values.append(0)
                logger.info(f"Labels: {labels[:5]}")
                logger.info(f"Data values: {data_values[:5]}")
                
                chart_data = {
                    "type": chart_type,
                    "data": {
                        "labels": labels,
                        "datasets": [{
                            "label": y_col,
                            "data": data_values,
                            "backgroundColor": "rgba(59, 130, 246, 0.5)",
                            "borderColor": "rgba(59, 130, 246, 1)",
                            "borderWidth": 2,
                            "fill": chart_type == "line"
                        }]
                    },
                    "config": {
                        "x_axis": x_col,
                        "y_axis": y_col,
                        "title": f"{question[:30]}...",
                        "description": f"총 {len(results)}개 데이터"
                    }
                }
            elif chart_type == "pie":
                labels = [str(row[x_col]) for row in results[:10]]  # 파이차트는 최대 10개
                data_values = []
                for row in results[:10]:
                    value = row[y_col]
                    if isinstance(value, (int, float)):
                        data_values.append(float(value))
                    elif isinstance(value, Decimal):
                        data_values.append(float(value))
                    else:
                        data_values.append(0)
                
                chart_data = {
                    "type": chart_type,
                    "data": {
                        "labels": labels,
                        "datasets": [{
                            "label": y_col,
                            "data": data_values,
                            "backgroundColor": [
                                "rgba(59, 130, 246, 0.8)",
                                "rgba(16, 185, 129, 0.8)",
                                "rgba(245, 158, 11, 0.8)",
                                "rgba(239, 68, 68, 0.8)",
                                "rgba(139, 92, 246, 0.8)",
                                "rgba(236, 72, 153, 0.8)",
                                "rgba(6, 182, 212, 0.8)",
                                "rgba(34, 197, 94, 0.8)",
                                "rgba(251, 146, 60, 0.8)",
                                "rgba(220, 38, 127, 0.8)"
                            ]
                        }]
                    },
                    "config": {
                        "x_axis": x_col,
                        "y_axis": y_col,
                        "title": f"{question[:30]}...",
                        "description": f"총 {len(results)}개 데이터"
                    }
                }
            else:
                return None
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Visualization generation failed: {e}")
            return None
    
    def _generate_forecast(self, results: List[Dict[str, Any]], question: str) -> Optional[Dict[str, Any]]:
        """결과를 기반으로 예측 분석을 수행합니다."""
        if not results or len(results) < 3:
            return None
        
        try:
            # 숫자 컬럼 찾기
            numeric_columns = []
            for col in results[0].keys():
                if all(isinstance(row[col], (int, float)) for row in results if row[col] is not None):
                    numeric_columns.append(col)
            
            if not numeric_columns:
                return None
            
            # 첫 번째 숫자 컬럼 사용
            target_col = numeric_columns[0]
            values = [row[target_col] for row in results if row[target_col] is not None]
            
            if len(values) < 3:
                return None
            
            # 간단한 선형 예측
            x = np.arange(len(values))
            y = np.array(values)
            
            # 선형 회귀
            coeffs = np.polyfit(x, y, 1)
            trend_line = np.polyval(coeffs, x)
            
            # 미래 3개 포인트 예측
            future_x = np.arange(len(values), len(values) + 3)
            future_y = np.polyval(coeffs, future_x)
            
            # 트렌드 방향 결정
            slope = coeffs[0]
            if slope > 0.1:
                trend_direction = "증가"
            elif slope < -0.1:
                trend_direction = "감소"
            else:
                trend_direction = "안정"
            
            # 예측 데이터 생성
            forecast_data = {
                "description": f"{target_col}의 향후 3개 기간 예측 결과",
                "current_value": values[-1],
                "trend_direction": trend_direction,
                "forecast_values": future_y.tolist(),
                "confidence": "보통" if abs(slope) < 1 else "높음"
            }
            
            return forecast_data
            
        except Exception as e:
            logger.error(f"Forecast generation failed: {e}")
            return None
    
    async def _generate_answer(self, question: str, response: Dict[str, Any]) -> str:
        """최종 답변을 생성합니다."""
        try:
            model_profile = self.bot.model_profile or {}
            summarizer_model = model_profile.get("summarizer", "llama3.2:3b")
            
            # 결과 요약
            result_summary = f"총 {response['row_count']}개의 결과를 찾았습니다."
            
            # 시각화 정보 추가
            if response.get("chart"):
                result_summary += " 차트로 시각화했습니다."
            
            # 예측 정보 추가
            if response.get("forecast"):
                forecast = response["forecast"]
                result_summary += f" 예측 분석 결과: {forecast['trend_direction']} 추세를 보입니다."
            
            messages = [
                {
                    "role": "system",
                    "content": """당신은 데이터 분석 전문가입니다. SQL 쿼리 결과를 바탕으로 구체적이고 유용한 분석을 제공하세요.

답변 형식:
1. **핵심 답변** (구체적 수치와 함께)
2. **주요 발견사항** (평균, 최대/최소값, 트렌드, 변화율 등)
3. **인사이트** (데이터 기반 해석과 비즈니스 시사점)

분석 요구사항:
- **반드시 실제 데이터를 계산**하여 구체적인 수치 제공
- **평균, 최대, 최소값** 계산
- **변화율이나 증감률** 계산 (가능한 경우)
- **트렌드 분석** (상승/하락/안정)
- **비교 분석** (전기 대비, 카테고리별 비교 등)
- **비즈니스 관점**에서의 해석과 시사점
- **데이터 품질** 고려 (누락값, 이상값 등)

한국어로 답변하세요."""
                },
                {
                    "role": "user",
                    "content": f"질문: {question}\n\nSQL 결과 데이터: {response['results']}\n\n총 {response['row_count']}개 행의 데이터를 분석하여 구체적인 수치와 인사이트를 제공해주세요."
                }
            ]
            
            result = await self.model_hub.call_model(summarizer_model, messages)
            return result["content"].strip()
            
        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            return f"데이터를 성공적으로 조회했습니다. {response['row_count']}개의 결과를 찾았습니다."
    
    def _get_catalog_context(self) -> str:
        """카탈로그 정보를 컨텍스트로 변환합니다."""
        context_parts = []
        
        # 선택된 테이블 정보
        selected_tables = [t for t in self.catalog["tables"] if t.get("selected", False)]
        if selected_tables:
            context_parts.append("사용 가능한 테이블:")
            for table in selected_tables:
                context_parts.append(f"- {table['schema']}.{table['table']} ({table.get('comment', '')})")
        
        # 선택된 컬럼 정보
        selected_columns = [c for c in self.catalog["columns"] if c.get("selected", False)]
        if selected_columns:
            context_parts.append("\n사용 가능한 컬럼:")
            for col in selected_columns:
                context_parts.append(f"- {col['schema']}.{col['table']}.{col['column']} ({col['dtype']}) - {col.get('comment', '')}")
        
        # 조인 관계 정보
        if self.catalog["joins"]:
            context_parts.append("\n테이블 조인 관계:")
            for join in self.catalog["joins"]:
                context_parts.append(f"- {join['from_schema']}.{join['from_table']}.{join['from_col']} -> {join['to_schema']}.{join['to_table']}.{join['to_col']} ({join['join_type']})")
        
        return "\n".join(context_parts)
