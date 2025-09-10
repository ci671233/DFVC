from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON, ForeignKey, Enum, Float, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

# Phase 3: Vector search moved to Qdrant

Base = declarative_base()

class DBType(str, enum.Enum):
    DB2 = "db2"
    POSTGRES = "postgres"

class FeatureType(str, enum.Enum):
    LOOKUP = "lookup"
    VISUALIZE = "visualize" 
    FORECAST = "forecast"

class ColumnRole(str, enum.Enum):
    TIME = "time"
    METRIC = "metric"
    DIMENSION = "dimension"
    ID = "id"

class DBConnection(Base):
    __tablename__ = "db_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(String, nullable=False, index=True)
    type = Column(Enum(DBType), nullable=False)
    host = Column(String, nullable=False)
    port = Column(Integer, nullable=False, default=5432)
    database = Column(String, nullable=False)
    ro_user = Column(String, nullable=False)
    ro_password = Column(String, nullable=False)  # encrypted
    created_at = Column(DateTime, default=datetime.utcnow)
    meta = Column(JSON, default=dict)
    
    # Relationships
    catalog_versions = relationship("CatalogVersion", back_populates="db_connection")
    bots = relationship("Bot", back_populates="db_connection")

class CatalogVersion(Base):
    __tablename__ = "catalog_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    db_conn_id = Column(Integer, ForeignKey("db_connections.id"), nullable=False)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=True)  # 봇별 독립적 카탈로그
    version = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    db_connection = relationship("DBConnection", back_populates="catalog_versions")
    bot = relationship("Bot", back_populates="catalog_version")
    tables = relationship("CatalogTable", back_populates="version")
    columns = relationship("CatalogColumn", back_populates="version")
    joins = relationship("CatalogJoin", back_populates="version")

class CatalogTable(Base):
    __tablename__ = "catalog_tables"
    
    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("catalog_versions.id"), nullable=False)
    schema = Column(String, nullable=False)
    table = Column(String, nullable=False)
    comment = Column(Text)
    tags = Column(JSON, default=dict)
    user_modified = Column(Boolean, default=False)
    ai_suggested = Column(Boolean, default=False)
    selected = Column(Boolean, default=False)  # 사용자가 선택한 테이블인지
    
    # Relationships
    version = relationship("CatalogVersion", back_populates="tables")

class CatalogColumn(Base):
    __tablename__ = "catalog_columns"
    
    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("catalog_versions.id"), nullable=False)
    schema = Column(String, nullable=False)
    table = Column(String, nullable=False)
    column = Column(String, nullable=False)
    dtype = Column(String, nullable=False)
    comment = Column(Text)
    role = Column(Enum(ColumnRole), nullable=True)
    synonyms = Column(JSON, default=list)
    user_modified = Column(Boolean, default=False)
    ai_suggested = Column(Boolean, default=False)
    selected = Column(Boolean, default=False)  # 사용자가 선택한 컬럼인지
    
    # Relationships
    version = relationship("CatalogVersion", back_populates="columns")

class JoinType(str, enum.Enum):
    INNER = "INNER"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    FULL_OUTER = "FULL OUTER"
    CROSS = "CROSS"

class CatalogJoin(Base):
    __tablename__ = "catalog_joins"
    
    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("catalog_versions.id"), nullable=False)
    from_schema = Column(String, nullable=False)
    from_table = Column(String, nullable=False)
    from_col = Column(String, nullable=False)
    to_schema = Column(String, nullable=False)
    to_table = Column(String, nullable=False)
    to_col = Column(String, nullable=False)
    join_type = Column(Enum(JoinType), default=JoinType.INNER)
    cardinality = Column(String)
    note = Column(Text)
    approved = Column(Boolean, default=True)
    
    # Relationships
    version = relationship("CatalogVersion", back_populates="joins")

class Bot(Base):
    __tablename__ = "bots"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(String, nullable=False, index=True)
    db_conn_id = Column(Integer, ForeignKey("db_connections.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    enabled_features = Column(JSON, default=list)  # ["lookup", "visualize", "forecast"]
    model_profile = Column(JSON, default=dict)
    guards = Column(JSON, default=dict)
    embed_mode = Column(String, default="public")  # public, protected
    embed_key = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    db_connection = relationship("DBConnection", back_populates="bots")
    catalog_version = relationship("CatalogVersion", back_populates="bot", uselist=False)
    queries = relationship("Query", back_populates="bot")

class Query(Base):
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True, index=True)
    bot_id = Column(Integer, ForeignKey("bots.id"), nullable=False)
    question = Column(Text, nullable=False)
    plan_json = Column(JSON)
    sql = Column(Text)
    latency_ms = Column(Integer)
    rows = Column(Integer)
    status = Column(String, nullable=False)  # success, error
    error_type = Column(String)  # retrieval, plan, validation, explain, exec, summary
    preview = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    bot = relationship("Bot", back_populates="queries")

class ModelCredential(Base):
    __tablename__ = "model_credentials"
    __table_args__ = (
        UniqueConstraint("owner_id", "provider", name="unique_owner_provider"),
        {"extend_existing": True}
    )
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(String, nullable=False, index=True)
    provider = Column(String, nullable=False)  # openai, anthropic, cohere, ollama
    key_ref = Column(String, nullable=False)  # encrypted API key
    scope = Column(String, default="user")  # org, project, user
    created_at = Column(DateTime, default=datetime.utcnow)

# Phase 3: BGE-M3 Embedding moved to Qdrant
# PostgreSQL only stores metadata, vectors are in Qdrant

class EmbeddingStatus(Base):
    __tablename__ = "embedding_status"
    
    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("catalog_versions.id"), nullable=False, unique=True)
    model_name = Column(String, nullable=False, default="BAAI/bge-m3")
    table_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    version = relationship("CatalogVersion")

class ModelCredential(Base):
    __tablename__ = "model_credentials"
    __table_args__ = (
        UniqueConstraint("owner_id", "provider", name="unique_owner_provider"),
        {"extend_existing": True}
    )
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(String, nullable=False)
    provider = Column(String, nullable=False)  # openai, anthropic, google, cohere
    api_key = Column(String, nullable=False)  # 암호화 저장 (실제로는 KMS 사용)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    

class UserApiKey(Base):
    __tablename__ = "user_api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    provider = Column(String, nullable=False)  # openai, anthropic, google, cohere
    api_key = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Unique constraint
    __table_args__ = (UniqueConstraint('user_id', 'provider', name='uq_user_provider'),)
