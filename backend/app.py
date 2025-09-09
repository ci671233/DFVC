from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import secrets
import logging

from config import settings
from core.database import get_db, engine
from models.database import Base, DBConnection, Bot
from schemas.catalog import DBConnectionCreate, DBConnectionResponse, CatalogScanResponse, CatalogUpdateRequest, CatalogSelectionUpdate, CatalogJoinResponse
from schemas.bot import BotCreate, BotResponse, BotSettingsUpdate, QueryRequest, QueryResponse
from services.catalog import CatalogService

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
    """데이터베이스를 스캔하여 카탈로그를 생성합니다."""
    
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
    """봇에게 질문을 합니다."""
    
    bot = db.query(Bot).filter(
        Bot.id == bot_id,
        Bot.owner_id == current_user
    ).first()
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # TODO: 실제 쿼리 처리 로직 구현
    # 현재는 더미 응답 반환
    
    return QueryResponse(
        id=1,
        question=query_request.question,
        answer="This is a placeholder response. Query processing not implemented yet.",
        evidence={
            "plan": {},
            "sql": "",
            "tables": [],
            "columns": [],
            "filters": [],
            "join_path": []
        },
        meta={
            "model": "placeholder",
            "tokens": 0,
            "cost": 0.0
        },
        status="success",
        latency_ms=100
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 