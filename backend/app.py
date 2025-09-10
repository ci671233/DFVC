from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import secrets
import logging

from config import settings
from core.database import get_db, engine
from models.database import Base, DBConnection, Bot, EmbeddingStatus, CatalogTable, CatalogColumn
from schemas.catalog import DBConnectionCreate, DBConnectionResponse, CatalogScanResponse, CatalogUpdateRequest, CatalogSelectionUpdate, CatalogJoinResponse
from schemas.bot import BotCreate, BotResponse, BotSettingsUpdate, QueryRequest, QueryResponse
from services.catalog import CatalogService
from services.embedding import EmbeddingService

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 데이터베이스 테이블 생성
Base.metadata.create_all(bind=engine)

# FastAPI 앱 생성
app = FastAPI(
    title=settings.app_name,
    description="DB-based Chatbot Platform",
    version="1.0.0",
    debug=settings.debug
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발 환경에서는 모든 origin 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 임시 사용자 ID (실제로는 JWT 토큰에서 추출)
def get_current_user_id():
    return "user_123"

@app.get("/")
async def root():
    return {"message": "DFVC Platform API", "version": "1.0.0"}

# ==================== 카탈로그 API ====================

@app.post("/db-connections", response_model=DBConnectionResponse)
async def create_db_connection(
    connection: DBConnectionCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """데이터베이스 연결을 생성합니다."""
    
    db_conn = DBConnection(
        owner_id=current_user,
        type=connection.type,
        host=connection.host,
        port=connection.port,
        database=connection.database,
        ro_user=connection.ro_user,
        ro_password=connection.ro_password,  # TODO: 암호화 필요
        meta=connection.meta
    )
    
    db.add(db_conn)
    db.commit()
    db.refresh(db_conn)
    
    return db_conn

@app.post("/db-connections/test-schemas")
async def test_connection_and_get_schemas(
    connection: DBConnectionCreate,
    current_user: str = Depends(get_current_user_id)
):
    """데이터베이스 연결을 테스트하고 사용 가능한 스키마 목록을 반환합니다."""
    
    try:
        catalog_service = CatalogService(None)  # DB 세션 없이 테스트
        schemas = catalog_service.get_available_schemas(connection)
        return {
            "status": "success",
            "schemas": schemas,
            "message": f"Found {len(schemas)} schemas"
        }
    except Exception as e:
        logger.error(f"Schema test failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Connection test failed: {str(e)}"
        )

@app.get("/db-connections", response_model=List[DBConnectionResponse])
async def list_db_connections(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """사용자의 데이터베이스 연결 목록을 조회합니다."""
    
    connections = db.query(DBConnection).filter(
        DBConnection.owner_id == current_user
    ).all()
    
    return connections

@app.post("/catalog/scan", response_model=CatalogScanResponse)
async def scan_catalog(
    db_conn_id: int,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """데이터베이스를 스캔하여 카탈로그를 생성합니다. (임베딩은 별도 생성)"""
    
    try:
        catalog_service = CatalogService(db)
        result = catalog_service.scan_database(db_conn_id, current_user, bot_id)
        return result
    except Exception as e:
        logger.error(f"Catalog scan failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Catalog scan failed: {str(e)}"
        )

@app.get("/catalog/{db_conn_id}", response_model=CatalogScanResponse)
async def get_catalog(
    db_conn_id: int,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """최신 카탈로그 정보를 조회합니다."""
    
    try:
        catalog_service = CatalogService(db)
        result = catalog_service.get_latest_catalog(db_conn_id, current_user, bot_id)
        return result
    except Exception as e:
        logger.error(f"Get catalog failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Catalog not found: {str(e)}"
        )

@app.patch("/catalog/{db_conn_id}/selection")
async def update_catalog_selection(
    db_conn_id: int,
    selection_update: CatalogSelectionUpdate,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """카탈로그 아이템들의 선택 상태를 업데이트합니다."""
    
    try:
        catalog_service = CatalogService(db)
        # 최신 카탈로그 버전 찾기
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No catalog found for this database connection"
            )
        
        catalog_service.update_selection(latest_version.id, selection_update, current_user)
        return {"message": "Selection updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Selection update failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Selection update failed: {str(e)}"
        )

@app.patch("/catalog/{version_id}")
async def update_catalog(
    version_id: int,
    update_data: CatalogUpdateRequest,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """카탈로그 정보를 수정합니다 (설명/동의어/조인)."""
    
    # TODO: 카탈로그 업데이트 로직 구현
    logger.info(f"Catalog update for version {version_id}: {update_data}")
    return {"message": "Catalog update not implemented yet", "version": version_id}

# ==================== 봇 API ====================

@app.post("/bots", response_model=BotResponse)
async def create_bot(
    bot_data: BotCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """새 봇을 생성합니다."""
    
    # Embed Key 생성
    embed_key = secrets.token_urlsafe(32)
    
    bot = Bot(
        owner_id=current_user,
        name=bot_data.name,
        description=bot_data.description,
        db_conn_id=bot_data.db_conn_id,
        enabled_features=bot_data.enabled_features,
        model_profile=bot_data.model_profile,
        guards=bot_data.guards,
        embed_mode=bot_data.embed_mode,
        embed_key=embed_key
    )
    
    db.add(bot)
    db.commit()
    db.refresh(bot)
    
    # Embed URL 생성
    embed_url = f"/bots/{bot.id}/embed"
    if embed_key:
        embed_url += f"?key={embed_key}"
    
    # Pydantic v2 방식으로 수정
    response = BotResponse.model_validate(bot)
    response.embed_url = embed_url
    
    return response

@app.get("/bots", response_model=List[BotResponse])
async def list_bots(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """사용자의 봇 목록을 조회합니다."""
    
    bots = db.query(Bot).filter(Bot.owner_id == current_user).all()
    
    result = []
    for bot in bots:
        bot_response = BotResponse.model_validate(bot)
        embed_url = f"/bots/{bot.id}/embed"
        if bot.embed_key:
            embed_url += f"?key={bot.embed_key}"
        bot_response.embed_url = embed_url
        result.append(bot_response)
    
    return result

@app.get("/bots/{bot_id}", response_model=BotResponse)
async def get_bot(
    bot_id: int,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """특정 봇 정보를 조회합니다."""
    
    bot = db.query(Bot).filter(
        Bot.id == bot_id,
        Bot.owner_id == current_user
    ).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    response = BotResponse.model_validate(bot)
    embed_url = f"/bots/{bot.id}/embed"
    if bot.embed_key:
        embed_url += f"?key={bot.embed_key}"
    response.embed_url = embed_url
    
    return response

@app.delete("/bots/{bot_id}")
async def delete_bot(
    bot_id: int,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """봇을 삭제합니다."""
    
    bot = db.query(Bot).filter(
        Bot.id == bot_id,
        Bot.owner_id == current_user
    ).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    db.delete(bot)
    db.commit()
    
    return {"message": "Bot deleted successfully"}

@app.patch("/bots/{bot_id}/settings")
async def update_bot_settings(
    bot_id: int,
    settings_update: BotSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """봇 설정을 업데이트합니다."""
    
    bot = db.query(Bot).filter(
        Bot.id == bot_id,
        Bot.owner_id == current_user
    ).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # 설정 업데이트
    if settings_update.enabled_features is not None:
        bot.enabled_features = settings_update.enabled_features
    if settings_update.model_profile is not None:
        bot.model_profile = settings_update.model_profile
    if settings_update.guards is not None:
        bot.guards = settings_update.guards
    if settings_update.embed_mode is not None:
        bot.embed_mode = settings_update.embed_mode
    
    db.commit()
    
    return {"message": "Bot settings updated successfully"}

@app.post("/bots/{bot_id}/query", response_model=QueryResponse)
async def query_bot(
    bot_id: int,
    query_request: QueryRequest,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """봇에게 자연어 질문을 하고 SQL 분석 결과를 받습니다."""
    from services.chatbot import ChatbotService
    
    # 봇 존재 확인
    bot = db.query(Bot).filter(
        Bot.id == bot_id,
        Bot.owner_id == current_user
    ).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    try:
        # 챗봇 서비스 초기화
        chatbot = ChatbotService(db, bot_id)
        
        # 자연어 질문을 SQL로 변환하고 실행
        result = await chatbot.process_query(
            
            question=query_request.question,
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Query processing failed: {str(e)}")
        
        # 오류 응답 생성
        return QueryResponse(
            id=0,
            question=query_request.question,
            answer=f"죄송합니다. 질문 처리 중 오류가 발생했습니다: {str(e)}",
            table=None,
            chart=None,
            forecast=None,
            evidence={"error": str(e)},
            meta={"status": "error", "bot_id": bot_id},
            status="error",
            latency_ms=0
        )

# ==================== 임베드 API ====================

@app.get("/bots/{bot_id}/embed")
async def get_embed_page(
    bot_id: int,
    key: str = None,
    theme: str = "auto",
    db: Session = Depends(get_db)
):
    """임베드 페이지를 반환합니다."""
    
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # 보호된 모드에서는 키 검증
    if bot.embed_mode == "protected" and key != bot.embed_key:
        raise HTTPException(status_code=403, detail="Invalid embed key")
    
    # TODO: 실제 임베드 HTML 페이지 반환
    return {
        "message": f"Embed page for bot {bot_id}",
        "theme": theme,
        "bot_name": bot.name
    }

# 조인 관리 API
@app.post("/catalog/{db_conn_id}/joins")
async def add_catalog_join(
    db_conn_id: int,
    join_data: CatalogJoinResponse,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """카탈로그에 조인 관계를 추가합니다."""
    
    try:
        catalog_service = CatalogService(db)
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        result = catalog_service.add_join(latest_version.id, join_data, current_user)
        return {"message": "Join added successfully", "join_id": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Add join failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Add join failed: {str(e)}"
        )

@app.put("/catalog/{db_conn_id}/joins/{join_id}")
async def update_catalog_join(
    db_conn_id: int,
    join_id: int,
    join_data: CatalogJoinResponse,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """조인 관계를 수정합니다."""
    
    try:
        catalog_service = CatalogService(db)
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        catalog_service.update_join(latest_version.id, join_id, join_data, current_user)
        return {"message": "Join updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update join failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Update join failed: {str(e)}"
        )

@app.delete("/catalog/{db_conn_id}/joins/{join_id}")
async def delete_catalog_join(
    db_conn_id: int,
    join_id: int,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """조인 관계를 삭제합니다."""
    
    try:
        catalog_service = CatalogService(db)
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        catalog_service.delete_join(latest_version.id, join_id, current_user)
        return {"message": "Join deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete join failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Delete join failed: {str(e)}"
        )

# Phase 4: Model Hub APIs

@app.get("/models/roles/{role}")
async def get_models_by_role(
    role: str,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """역할별 사용 가능한 모델 목록을 반환합니다."""
    from services.model_hub import ModelHub, ModelRole
    
    try:
        # 역할 검증
        try:
            model_role = ModelRole(role)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid role: {role}")
        
        model_hub = ModelHub(db, current_user)
        models = model_hub.get_available_models_by_role(model_role)
        role_desc = model_hub.get_role_description(model_role)
        
        return {
            "role": role,
            "description": role_desc,
            "models": models
        }
    except Exception as e:
        logger.error(f"Get models by role failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Get models by role failed: {str(e)}")

@app.get("/models/profile/default")
async def get_default_model_profile(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """기본 모델 프로필을 반환합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db, current_user)
        profile = model_hub.get_default_profile()
        provider_status = model_hub.get_provider_status()
        return {
            "profile": profile,
            "providers": provider_status
        }
    except Exception as e:
        logger.error(f"Get default profile failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Get default profile failed: {str(e)}")

@app.post("/models/profile/validate")
async def validate_model_profile(
    profile: Dict[str, str],
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """모델 프로필을 검증합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db)
        result = model_hub.validate_model_profile(profile)
        return result
    except Exception as e:
        logger.error(f"Validate profile failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Validate profile failed: {str(e)}")

@app.post("/models/test/{model_id}")
async def test_model(
    model_id: str,
    request: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """모델을 테스트합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db)
        messages = request.get("messages", [{"role": "user", "content": "Hello, how are you?"}])
        
        result = await model_hub.call_model(model_id, messages)
        return {
            "model_id": model_id,
            "response": result["content"],
            "usage": result.get("usage", {}),
            "success": True
        }
    except Exception as e:
        logger.error(f"Model test failed: {str(e)}")
        return {
            "model_id": model_id,
            "error": str(e),
            "success": False
        }

@app.post("/models/credentials/{provider}")
async def save_api_key(
    provider: str,
    request: Dict[str, str],
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """API 키를 저장합니다."""
    from services.model_hub import ModelHub
    
    try:
        api_key = request.get("api_key", "").strip()
        if not api_key:
            raise HTTPException(status_code=400, detail="API key is required")
        
        model_hub = ModelHub(db, current_user)
        success = model_hub.save_api_key(provider, api_key)
        
        if success:
            return {"success": True, "message": f"{provider.title()} API key saved successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to save API key")
            
    except Exception as e:
        logger.error(f"Save API key failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/models/providers/status")
async def get_providers_status(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """제공자별 상태를 조회합니다."""
    try:
        model_hub = ModelHub(db, current_user)
        status = model_hub.get_provider_status()
        return {"providers": status}
    except Exception as e:
        logger.error(f"Get providers status failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Phase 3: BGE-M3 Embedding APIs

@app.post("/catalog/{db_conn_id}/embeddings/generate")
async def generate_catalog_embeddings(
    db_conn_id: int,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """카탈로그의 모든 테이블/컬럼에 대한 BGE-M3 임베딩을 생성합니다."""
    
    try:
        catalog_service = CatalogService(db)
        embedding_service = EmbeddingService(db)
        
        # 최신 카탈로그 버전 가져오기
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        
        # 임베딩 생성
        result = embedding_service.generate_catalog_embeddings(latest_version.id)
        
        return {
            "message": "Embeddings generated successfully",
            "version_id": latest_version.id,
            "db_conn_id": db_conn_id,
            "bot_id": bot_id,
            "generated": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Generate embeddings failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Generate embeddings failed: {str(e)}"
        )

@app.get("/catalog/{db_conn_id}/search")
async def search_catalog(
    db_conn_id: int,
    query: str,
    bot_id: int = None,
    table_limit: int = 5,
    column_limit: int = 15,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """BGE-M3 임베딩을 사용하여 카탈로그에서 관련 테이블/컬럼을 검색합니다."""
    
    try:
        catalog_service = CatalogService(db)
        embedding_service = EmbeddingService(db)
        
        # 최신 카탈로그 버전 가져오기
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        
        # 임베딩 검색
        result = embedding_service.search_catalog(
            query=query,
            version_id=latest_version.id,
            table_limit=table_limit,
            column_limit=column_limit
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Catalog search failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Catalog search failed: {str(e)}"
        )

@app.get("/catalog/{db_conn_id}/embeddings/status")
async def get_embedding_status(
    db_conn_id: int,
    bot_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """카탈로그 임베딩 생성 상태를 확인합니다."""
    
    try:
        catalog_service = CatalogService(db)
        embedding_service = EmbeddingService(db)
        
        # 최신 카탈로그 버전 가져오기
        latest_version = catalog_service.get_latest_version_record(db_conn_id, current_user, bot_id)
        if not latest_version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No catalog found for this database connection")
        
        # 임베딩 상태 조회
        embedding_status = embedding_service.get_embedding_status(latest_version.id)
        
        if not embedding_status:
            # 선택된 테이블/컬럼 개수 확인 (워크플로우: 선택된 것들만 임베딩)
            selected_tables = db.query(CatalogTable).filter(
                CatalogTable.version_id == latest_version.id,
                CatalogTable.selected == True
            ).all()
            selected_columns = db.query(CatalogColumn).filter(
                CatalogColumn.version_id == latest_version.id,
                CatalogColumn.selected == True
            ).all()
            
            return {
                "version_id": latest_version.id,
                "db_conn_id": db_conn_id,
                "bot_id": bot_id,
                "embedding_model": "BAAI/bge-m3",
                "embeddings": {
                    "tables": {
                        "generated": 0,
                        "total": len(selected_tables)
                    },
                    "columns": {
                        "generated": 0,
                        "total": len(selected_columns)
                    }
                },
                "ready": False
            }
        
        # 선택된 개수와 함께 반환 (워크플로우: 선택된 것들만 임베딩)
        selected_tables = db.query(CatalogTable).filter(
            CatalogTable.version_id == latest_version.id,
            CatalogTable.selected == True
        ).all()
        selected_columns = db.query(CatalogColumn).filter(
            CatalogColumn.version_id == latest_version.id,
            CatalogColumn.selected == True
        ).all()
        
        return {
            "version_id": embedding_status["version_id"],
            "db_conn_id": db_conn_id,
            "bot_id": bot_id,
            "embedding_model": embedding_status["model_name"],
            "embeddings": {
                "tables": {
                    "generated": embedding_status["table_count"],
                    "total": len(selected_tables)
                },
                "columns": {
                    "generated": embedding_status["column_count"],
                    "total": len(selected_columns)
                }
            },
            "ready": embedding_status["ready"],
            "created_at": embedding_status["created_at"],
            "updated_at": embedding_status["updated_at"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get embedding status failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Get embedding status failed: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 
# ==================== API 키 관리 ====================

@app.post("/models/credentials/{provider}")
async def save_api_key(
    provider: str,
    request: Dict[str, str],
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """API 키를 저장합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db, current_user)
        success = model_hub.save_api_key(provider, request.get("api_key", ""))
        
        if success:
            return {"message": f"{provider} API 키가 저장되었습니다."}
        else:
            raise HTTPException(status_code=400, detail="API 키 저장에 실패했습니다.")
            
    except Exception as e:
        logger.error(f"Save API key failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"API 키 저장 중 오류가 발생했습니다: {str(e)}")

@app.get("/models/credentials/{provider}")
async def get_api_key(
    provider: str,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """API 키를 조회합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db, current_user)
        api_key = model_hub.get_api_key(provider)
        
        return {
            "provider": provider,
            "has_api_key": bool(api_key),
            "masked_key": f"{api_key[:8]}..." if api_key else None
        }
        
    except Exception as e:
        logger.error(f"Get API key failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"API 키 조회 중 오류가 발생했습니다: {str(e)}")

@app.delete("/models/credentials/{provider}")
async def delete_api_key(
    provider: str,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """API 키를 삭제합니다."""
    from services.model_hub import ModelHub
    
    try:
        model_hub = ModelHub(db, current_user)
        success = model_hub.delete_api_key(provider)
        
        if success:
            return {"message": f"{provider} API 키가 삭제되었습니다."}
        else:
            raise HTTPException(status_code=400, detail="API 키 삭제에 실패했습니다.")
            
    except Exception as e:
        logger.error(f"Delete API key failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"API 키 삭제 중 오류가 발생했습니다: {str(e)}")
