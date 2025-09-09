from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class BotCreate(BaseModel):
    name: str
    description: Optional[str] = None
    db_conn_id: int
    enabled_features: List[str] = ["lookup"]
    model_profile: Dict[str, Any] = {}
    guards: Dict[str, Any] = {}
    embed_mode: str = "public"

class BotResponse(BaseModel):
    id: int
    owner_id: str
    name: str
    description: Optional[str]
    db_conn_id: int
    enabled_features: List[str]
    model_profile: Dict[str, Any]
    guards: Dict[str, Any]
    embed_mode: str
    embed_key: Optional[str]
    embed_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class BotSettingsUpdate(BaseModel):
    enabled_features: Optional[List[str]] = None
    model_profile: Optional[Dict[str, Any]] = None
    guards: Optional[Dict[str, Any]] = None
    embed_mode: Optional[str] = None

class QueryRequest(BaseModel):
    question: str
    preview: bool = False

class QueryResponse(BaseModel):
    id: int
    question: str
    answer: Optional[str] = None
    table: Optional[List[Dict[str, Any]]] = None
    chart: Optional[Dict[str, Any]] = None
    forecast: Optional[Dict[str, Any]] = None
    evidence: Dict[str, Any]
    meta: Dict[str, Any]
    status: str
    latency_ms: int
    
    class Config:
        from_attributes = True 