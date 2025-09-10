"""
Phase 3: BGE-M3 + Qdrant Embedding Service
BGE-M3로 임베딩을 생성하고 Qdrant에서 벡터 검색을 수행합니다.
"""

import logging
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from qdrant_client.http import models

from models.database import (
    EmbeddingStatus, CatalogVersion, CatalogTable, CatalogColumn
)

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self, db: Session, qdrant_host: str = "localhost", qdrant_port: int = 6333):
        self.db = db
        self.model = None
        self.model_name = "BAAI/bge-m3"
        self.dimension = 1024
        
        # Qdrant 클라이언트 초기화
        try:
            self.qdrant = QdrantClient(host=qdrant_host, port=qdrant_port)
            logger.info(f"Connected to Qdrant at {qdrant_host}:{qdrant_port}")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise
        
        # 컬렉션 초기화
        self._ensure_collections()
        
    def _load_model(self):
        """BGE-M3 모델을 로드합니다."""
        if self.model is None:
            try:
                logger.info(f"Loading BGE-M3 model: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
                logger.info("BGE-M3 model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load BGE-M3 model: {e}")
                raise
        return self.model
    
    def _ensure_collections(self):
        """Qdrant 컬렉션을 초기화합니다."""
        collections = ["tables", "columns"]
        
        for collection_name in collections:
            try:
                # 컬렉션 존재 확인 (간단한 방법 사용)
                existing_collections = self.qdrant.get_collections()
                collection_exists = any(col.name == collection_name for col in existing_collections.collections)
                
                if collection_exists:
                    logger.info(f"Collection '{collection_name}' already exists")
                else:
                    # 컬렉션 생성
                    self.qdrant.create_collection(
                        collection_name=collection_name,
                        vectors_config=VectorParams(
                            size=self.dimension,
                            distance=Distance.COSINE
                        )
                    )
                    logger.info(f"Created collection '{collection_name}'")
            except Exception as e:
                logger.error(f"Failed to handle collection '{collection_name}': {e}")
                # 컬렉션이 이미 존재하는 경우 무시
                if "already exists" not in str(e):
                    raise
    
    def encode_text(self, text: str) -> List[float]:
        """텍스트를 BGE-M3 임베딩으로 변환합니다."""
        model = self._load_model()
        
        # BGE-M3는 최대 8192 토큰까지 지원
        if len(text) > 8000:  # 안전 마진
            text = text[:8000]
        
        try:
            embedding = model.encode(text, normalize_embeddings=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to encode text: {e}")
            raise
    
    def build_table_content(self, table: CatalogTable, columns: List[CatalogColumn]) -> str:
        """테이블 임베딩을 위한 텍스트 콘텐츠를 생성합니다."""
        content_parts = []
        
        # 테이블 이름
        content_parts.append(f"Table: {table.schema}.{table.table}")
        
        # 테이블 설명
        if table.comment:
            content_parts.append(f"Description: {table.comment}")
        
        # 주요 컬럼들 (최대 10개)
        key_columns = []
        for col in columns[:10]:  # 너무 길어지지 않도록 제한
            col_desc = f"{col.column} ({col.dtype})"
            if col.comment:
                col_desc += f": {col.comment}"
            if col.role:
                col_desc += f" [{col.role}]"
            key_columns.append(col_desc)
        
        if key_columns:
            content_parts.append(f"Key columns: {', '.join(key_columns)}")
        
        # 태그들
        if table.tags:
            content_parts.append(f"Tags: {', '.join(table.tags)}")
        
        return " | ".join(content_parts)
    
    def build_column_content(self, column: CatalogColumn, table_name: str) -> str:
        """컬럼 임베딩을 위한 텍스트 콘텐츠를 생성합니다."""
        content_parts = []
        
        # 컬럼 전체 이름
        content_parts.append(f"Column: {column.schema}.{table_name}.{column.column}")
        
        # 데이터 타입
        content_parts.append(f"Type: {column.dtype}")
        
        # 컬럼 설명
        if column.comment:
            content_parts.append(f"Description: {column.comment}")
        
        # 역할
        if column.role:
            content_parts.append(f"Role: {column.role}")
        
        # 동의어들
        if column.synonyms:
            content_parts.append(f"Synonyms: {', '.join(column.synonyms)}")
        
        return " | ".join(content_parts)
    
    def generate_catalog_embeddings(self, version_id: int) -> Dict[str, int]:
        """카탈로그 버전의 모든 테이블/컬럼에 대한 임베딩을 생성하고 Qdrant에 저장합니다."""
        logger.info(f"Generating embeddings for catalog version {version_id}")
        
        # 기존 임베딩 삭제 (Qdrant에서)
        self._delete_version_embeddings(version_id)
        
        # 선택된 테이블들만 가져오기
        tables = self.db.query(CatalogTable).filter(
            CatalogTable.version_id == version_id,
            CatalogTable.selected == True
        ).all()
        
        table_points = []
        column_points = []
        
        for table in tables:
            # 테이블의 선택된 컬럼들만 가져오기
            columns = self.db.query(CatalogColumn).filter(
                CatalogColumn.version_id == version_id,
                CatalogColumn.schema == table.schema,
                CatalogColumn.table == table.table,
                CatalogColumn.selected == True
            ).all()
            
            # 테이블 임베딩 생성
            table_content = self.build_table_content(table, columns)
            table_embedding = self.encode_text(table_content)
            
            table_point = PointStruct(
                id=str(uuid.uuid4()),  # UUID 사용으로 안전한 ID 생성
                vector=table_embedding,
                payload={
                    "version_id": version_id,
                    "schema": table.schema,
                    "table": table.table,
                    "content": table_content,
                    "column_count": len(columns),
                    "has_primary_key": False,  # TODO: Primary key 정보는 별도 스캔 필요
                    "selected": table.selected,
                    "tags": table.tags or []
                }
            )
            table_points.append(table_point)
            
            # 컬럼 임베딩 생성
            for column in columns:
                column_content = self.build_column_content(column, table.table)
                column_embedding = self.encode_text(column_content)
                
                column_point = PointStruct(
                    id=str(uuid.uuid4()),  # UUID 사용으로 안전한 ID 생성
                    vector=column_embedding,
                    payload={
                        "version_id": version_id,
                        "schema": column.schema,
                        "table": column.table,
                        "column": column.column,
                        "content": column_content,
                        "role": column.role,
                        "data_type": column.dtype,
                        "synonyms": column.synonyms or [],
                        "synonyms_count": len(column.synonyms) if column.synonyms else 0,
                        "selected": column.selected
                    }
                )
                column_points.append(column_point)
        
        # Qdrant에 배치 업로드
        if table_points:
            self.qdrant.upsert(
                collection_name="tables",
                points=table_points
            )
        
        if column_points:
            self.qdrant.upsert(
                collection_name="columns", 
                points=column_points
            )
        
        # 상태 업데이트
        self._update_embedding_status(version_id, len(table_points), len(column_points))
        
        logger.info(f"Generated embeddings: {len(table_points)} tables, {len(column_points)} columns")
        return {
            "tables": len(table_points),
            "columns": len(column_points)
        }
    
    def _delete_version_embeddings(self, version_id: int):
        """특정 버전의 모든 임베딩을 Qdrant에서 삭제합니다."""
        version_filter = Filter(
            must=[
                FieldCondition(
                    key="version_id",
                    match=MatchValue(value=version_id)
                )
            ]
        )
        
        # 테이블과 컬럼 임베딩 모두 삭제
        for collection_name in ["tables", "columns"]:
            try:
                self.qdrant.delete(
                    collection_name=collection_name,
                    points_selector=models.FilterSelector(filter=version_filter)
                )
            except Exception as e:
                logger.warning(f"Failed to delete embeddings from {collection_name}: {e}")
    
    def _update_embedding_status(self, version_id: int, table_count: int, column_count: int):
        """PostgreSQL에 임베딩 상태를 업데이트합니다."""
        status = self.db.query(EmbeddingStatus).filter(
            EmbeddingStatus.version_id == version_id
        ).first()
        
        if status:
            status.table_count = table_count
            status.column_count = column_count
            status.updated_at = datetime.utcnow()
        else:
            status = EmbeddingStatus(
                version_id=version_id,
                model_name=self.model_name,
                table_count=table_count,
                column_count=column_count
            )
            self.db.add(status)
        
        self.db.commit()
    
    def search_similar_tables(self, query: str, version_id: int, top_k: int = 10) -> List[Dict[str, Any]]:
        """질의와 유사한 테이블들을 Qdrant에서 검색합니다."""
        query_embedding = self.encode_text(query)
        
        # 버전 필터
        version_filter = Filter(
            must=[
                FieldCondition(
                    key="version_id",
                    match=MatchValue(value=version_id)
                )
            ]
        )
        
        search_result = self.qdrant.search(
            collection_name="tables",
            query_vector=query_embedding,
            query_filter=version_filter,
            limit=top_k,
            with_payload=True
        )
        
        results = []
        for hit in search_result:
            payload = hit.payload
            
            # 태그 기반 가중치 적용
            tag_weight = 1.0
            tags = payload.get("tags", [])
            if isinstance(tags, list):
                # 지역 관련 태그가 있으면 가중치 증가
                if any("지역" in str(tag) or "매핑" in str(tag) or "코드" in str(tag) for tag in tags):
                    tag_weight = 1.3
                # 핵심 테이블이면 가중치 증가
                if any("핵심" in str(tag) for tag in tags):
                    tag_weight = 1.2
            
            weighted_score = float(hit.score) * tag_weight
            
            results.append({
                "schema": payload["schema"],
                "table": payload["table"],
                "content": payload["content"],
                "column_count": payload["column_count"],
                "has_primary_key": payload["has_primary_key"],
                "selected": payload["selected"],
                "tags": payload["tags"],
                "similarity": float(hit.score),
                "tag_weight": tag_weight,
                "weighted_score": weighted_score
            })
        
        # 가중치 적용된 점수로 재정렬
        results.sort(key=lambda x: x["weighted_score"], reverse=True)
        return results
    
    def search_similar_columns(self, query: str, version_id: int, top_k: int = 20) -> List[Dict[str, Any]]:
        """질의와 유사한 컬럼들을 Qdrant에서 검색합니다."""
        query_embedding = self.encode_text(query)
        
        # 버전 필터
        version_filter = Filter(
            must=[
                FieldCondition(
                    key="version_id",
                    match=MatchValue(value=version_id)
                )
            ]
        )
        
        search_result = self.qdrant.search(
            collection_name="columns",
            query_vector=query_embedding,
            query_filter=version_filter,
            limit=top_k,
            with_payload=True
        )
        
        results = []
        for hit in search_result:
            payload = hit.payload
            
            # 역할별 가중치 적용
            role_weight = {
                "metric": 1.2,
                "time": 1.1,
                "dimension": 1.0,
                "id": 0.9
            }.get(payload.get("role"), 1.0)
            
            weighted_score = float(hit.score) * role_weight
            
            results.append({
                "schema": payload["schema"],
                "table": payload["table"],
                "column": payload["column"],
                "content": payload["content"],
                "role": payload["role"],
                "data_type": payload["data_type"],
                "synonyms": payload["synonyms"],
                "synonyms_count": payload["synonyms_count"],
                "selected": payload["selected"],
                "similarity": float(hit.score),
                "role_weight": role_weight,
                "weighted_score": weighted_score
            })
        
        # 가중치 적용된 점수로 재정렬
        results.sort(key=lambda x: x["weighted_score"], reverse=True)
        return results
    
    def search_catalog(self, query: str, version_id: int, 
                      table_limit: int = 10, column_limit: int = 25) -> Dict[str, Any]:
        """통합 카탈로그 검색 (테이블 + 컬럼)"""
        tables = self.search_similar_tables(query, version_id, table_limit)
        columns = self.search_similar_columns(query, version_id, column_limit)
        
        return {
            "query": query,
            "version_id": version_id,
            "tables": tables,
            "columns": columns,
            "total_results": len(tables) + len(columns)
        }
    
    def get_embedding_status(self, version_id: int) -> Optional[Dict[str, Any]]:
        """임베딩 생성 상태를 조회합니다."""
        status = self.db.query(EmbeddingStatus).filter(
            EmbeddingStatus.version_id == version_id
        ).first()
        
        if not status:
            return None
        
        return {
            "version_id": status.version_id,
            "model_name": status.model_name,
            "table_count": status.table_count,
            "column_count": status.column_count,
            "created_at": status.created_at,
            "updated_at": status.updated_at,
            "ready": status.table_count > 0 and status.column_count > 0
        } 