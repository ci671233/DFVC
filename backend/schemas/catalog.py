from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from models.database import DBType, ColumnRole

class DBConnectionCreate(BaseModel):
    type: DBType
    host: str
    port: int = 5432
    database: str
    ro_user: str
    ro_password: str
    meta: Optional[Dict[str, Any]] = {}

class DBConnectionResponse(BaseModel):
    id: int
    owner_id: str
    type: DBType
    host: str
    port: int
    database: str
    ro_user: str
    created_at: datetime
    meta: Dict[str, Any]
    
    class Config:
        from_attributes = True

class CatalogTableResponse(BaseModel):
    schema: str
    table: str
    comment: Optional[str]
    tags: Dict[str, Any]
    user_modified: bool
    ai_suggested: bool
    selected: bool
    
    class Config:
        from_attributes = True

class CatalogColumnResponse(BaseModel):
    schema: str
    table: str
    column: str
    dtype: str
    comment: Optional[str]
    role: Optional[ColumnRole]
    synonyms: List[str]
    user_modified: bool
    ai_suggested: bool
    selected: bool
    
    class Config:
        from_attributes = True

class CatalogJoinResponse(BaseModel):
    id: Optional[int] = None
    from_schema: str
    from_table: str
    from_col: str
    to_schema: str
    to_table: str
    to_col: str
    join_type: str = "INNER"
    cardinality: Optional[str] = None
    note: Optional[str] = None
    approved: bool = True
    
    class Config:
        from_attributes = True

class CatalogSelectionUpdate(BaseModel):
    """카탈로그 아이템들의 선택 상태를 업데이트하기 위한 스키마"""
    tables: Optional[List[Dict[str, Any]]] = []  # [{"schema": "public", "table": "users", "selected": true}]
    columns: Optional[List[Dict[str, Any]]] = []  # [{"schema": "public", "table": "users", "column": "id", "selected": true}]

class CatalogScanResponse(BaseModel):
    version: int
    version_id: int  # Phase 3: 임베딩 생성 시 필요
    tables: List[CatalogTableResponse]
    columns: List[CatalogColumnResponse]
    joins: List[CatalogJoinResponse]

class CatalogUpdateRequest(BaseModel):
    tables: Optional[List[Dict[str, Any]]] = None
    columns: Optional[List[Dict[str, Any]]] = None
    joins: Optional[List[Dict[str, Any]]] = None 