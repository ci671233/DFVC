from sqlalchemy.orm import Session
from sqlalchemy import create_engine, inspect, text
from typing import List, Dict, Any, Tuple
import logging

from models.database import DBConnection, CatalogVersion, CatalogTable, CatalogColumn, CatalogJoin, DBType, JoinType
from schemas.catalog import CatalogScanResponse, CatalogTableResponse, CatalogColumnResponse, CatalogJoinResponse, DBConnectionCreate, CatalogSelectionUpdate

logger = logging.getLogger(__name__)

class CatalogService:
    
    def __init__(self, db: Session):
        self.db = db
    
    def scan_database(self, db_conn_id: int, owner_id: str, bot_id: int = None) -> CatalogScanResponse:
        """데이터베이스를 스캔하여 카탈로그 정보를 수집합니다."""
        
        # DB 연결 정보 가져오기
        db_conn = self.db.query(DBConnection).filter(
            DBConnection.id == db_conn_id,
            DBConnection.owner_id == owner_id
        ).first()
        
        if not db_conn:
            raise ValueError("Database connection not found")
        
        # 봇별 기존 데이터 정리 (재스캔 시 초기화)
        if bot_id:
            # 봇별 카탈로그 버전 조회
            latest_version = self.db.query(CatalogVersion).filter(
                CatalogVersion.bot_id == bot_id
            ).order_by(CatalogVersion.version.desc()).first()
        else:
            # 기존 방식 (DB 연결별) - 하위 호환성
            latest_version = self.db.query(CatalogVersion).filter(
                CatalogVersion.db_conn_id == db_conn_id,
                CatalogVersion.bot_id.is_(None)
            ).order_by(CatalogVersion.version.desc()).first()
        
        # 기존 데이터 삭제 (해당 봇 범위만)
        version_query = self.db.query(CatalogVersion).filter(
            CatalogVersion.db_conn_id == db_conn_id
        )
        if bot_id:
            version_query = version_query.filter(CatalogVersion.bot_id == bot_id)
        else:
            version_query = version_query.filter(CatalogVersion.bot_id.is_(None))
        all_versions = version_query.all()
        
        total_deleted_joins = 0
        total_deleted_tables = 0
        total_deleted_columns = 0
        
        for version in all_versions:
            # 각 버전의 데이터 삭제
            deleted_joins = self.db.query(CatalogJoin).filter(
                CatalogJoin.version_id == version.id
            ).delete()
            deleted_tables = self.db.query(CatalogTable).filter(
                CatalogTable.version_id == version.id
            ).delete()
            deleted_columns = self.db.query(CatalogColumn).filter(
                CatalogColumn.version_id == version.id
            ).delete()
            
            total_deleted_joins += deleted_joins
            total_deleted_tables += deleted_tables
            total_deleted_columns += deleted_columns
            
            # 버전도 삭제
            self.db.delete(version)
        
        if total_deleted_joins > 0 or total_deleted_tables > 0 or total_deleted_columns > 0:
            logger.info(f"Deleted ALL existing data for DB connection {db_conn_id}: {total_deleted_joins} joins, {total_deleted_tables} tables, {total_deleted_columns} columns")
        
        # 커밋하여 삭제 완료
        self.db.commit()
        
        # 새 버전 생성 (항상 1부터 시작)
        new_version = 1
        
        catalog_version = CatalogVersion(
            db_conn_id=db_conn_id,
            bot_id=bot_id,
            version=new_version
        )
        self.db.add(catalog_version)
        self.db.commit()
        self.db.refresh(catalog_version)
        
        # 데이터베이스 스캔 실행 (조인은 완전히 제외)
        tables, columns = self._scan_db_schema(db_conn)
        joins = []  # 조인 관계는 수동 설정만 허용
        
        # 카탈로그 정보 저장
        self._save_catalog_data(catalog_version.id, tables, columns, joins)
        
        return CatalogScanResponse(
            version=new_version,
            version_id=catalog_version.id,
            tables=[CatalogTableResponse(**t) for t in tables],
            columns=[CatalogColumnResponse(**c) for c in columns],
            joins=[CatalogJoinResponse(**j) for j in joins]
        )
    
    def _scan_db_schema(self, db_conn: DBConnection) -> Tuple[List[Dict], List[Dict]]:
        """실제 데이터베이스 스키마를 스캔합니다."""
        
        # DB2의 경우 직접 fallback 사용 (SQLAlchemy inspector 문제 회피)
        if db_conn.type == DBType.DB2:
            logger.info("Using DB2 fallback connection (avoiding SQLAlchemy inspector issues)")
            return self._scan_db2_fallback(db_conn)
        
        # PostgreSQL 등 다른 DB는 SQLAlchemy 사용
        conn_str = f"postgresql://{db_conn.ro_user}:{db_conn.ro_password}@{db_conn.host}:{db_conn.port}/{db_conn.database}"
        
        logger.info(f"Attempting to connect to {db_conn.type} database: {db_conn.host}:{db_conn.port}/{db_conn.database}")
        
        try:
            engine = create_engine(conn_str, echo=True)  # 디버깅을 위해 echo 활성화
            inspector = inspect(engine)
        except Exception as e:
            logger.error(f"Failed to create engine or inspector: {e}")
            raise
        
        tables = []
        columns = []
        
        # 스키마별 테이블 스캔
        for schema_name in inspector.get_schema_names():
            if schema_name in ['information_schema', 'pg_catalog', 'sys']:
                continue
                
            for table_name in inspector.get_table_names(schema=schema_name):
                try:
                    # 테이블 정보
                    try:
                        table_comment = inspector.get_table_comment(table_name, schema=schema_name).get('text', '')
                        # 튜플이나 기타 타입을 문자열로 변환
                        if isinstance(table_comment, (tuple, list)):
                            table_comment = str(table_comment[0]) if table_comment else ''
                        elif table_comment is None:
                            table_comment = ''
                        else:
                            table_comment = str(table_comment)
                    except:
                        table_comment = ''
                    
                    tables.append({
                        'schema': schema_name,
                        'table': table_name,
                        'comment': table_comment,
                        'tags': {},
                        'user_modified': False,
                        'ai_suggested': False,
                        'selected': False
                    })
                    
                    # 컬럼 정보
                    try:
                        for col in inspector.get_columns(table_name, schema=schema_name):
                            col_comment = col.get('comment', '')
                            # 튜플이나 기타 타입을 문자열로 변환
                            if isinstance(col_comment, (tuple, list)):
                                col_comment = str(col_comment[0]) if col_comment else ''
                            elif col_comment is None:
                                col_comment = ''
                            else:
                                col_comment = str(col_comment)
                                
                            columns.append({
                                'schema': schema_name,
                                'table': table_name,
                                'column': col['name'],
                                'dtype': str(col['type']),
                                'comment': col_comment,
                                'role': None,
                                'synonyms': [],
                                'user_modified': False,
                                'ai_suggested': False,
                                'selected': False
                            })
                    except Exception as e:
                        logger.warning(f"Failed to get columns for {schema_name}.{table_name}: {e}")
                    
                    # FK 관계 자동 스캔 제거 - 수동 설정만 허용
                    # 조인 관계는 조인 그래프에서 수동으로 설정
                        
                except Exception as e:
                    logger.error(f"Failed to process table {schema_name}.{table_name}: {e}")
                    continue
        
        engine.dispose()
        return tables, columns
    
    def get_available_schemas(self, connection: DBConnectionCreate) -> List[str]:
        """데이터베이스 연결을 테스트하고 사용 가능한 스키마 목록을 반환합니다."""
        
        if connection.type == DBType.POSTGRES:
            return self._get_postgres_schemas(connection)
        elif connection.type == DBType.DB2:
            return self._get_db2_schemas(connection)
        else:
            raise ValueError(f"Unsupported database type: {connection.type}")
    
    def _get_postgres_schemas(self, connection: DBConnectionCreate) -> List[str]:
        """PostgreSQL 스키마 목록을 조회합니다."""
        
        conn_str = f"postgresql://{connection.ro_user}:{connection.ro_password}@{connection.host}:{connection.port}/{connection.database}"
        
        try:
            engine = create_engine(conn_str)
            inspector = inspect(engine)
            schemas = inspector.get_schema_names()
            engine.dispose()
            
            # 시스템 스키마 제외
            filtered_schemas = [s for s in schemas if s not in ['information_schema', 'pg_catalog', 'pg_toast']]
            return sorted(filtered_schemas)
            
        except Exception as e:
            logger.error(f"Failed to get PostgreSQL schemas: {e}")
            raise ValueError(f"PostgreSQL connection failed: {str(e)}")
    
    def _get_db2_schemas(self, connection: DBConnectionCreate) -> List[str]:
        """DB2 스키마 목록을 조회합니다."""
        
        try:
            import ibm_db
            import ibm_db_dbi
        except ImportError:
            raise ValueError("IBM DB2 drivers not installed")
        
        conn_str = f"DATABASE={connection.database};HOSTNAME={connection.host};PORT={connection.port};PROTOCOL=TCPIP;UID={connection.ro_user};PWD={connection.ro_password};"
        
        try:
            conn = ibm_db.connect(conn_str, "", "")
            if not conn:
                raise ValueError("Failed to connect to DB2 database")
            
            pconn = ibm_db_dbi.Connection(conn)
            cursor = pconn.cursor()
            
            # DB2 스키마 조회
            schema_query = """
                SELECT DISTINCT SCHEMANAME 
                FROM SYSCAT.SCHEMATA 
                WHERE SCHEMANAME NOT IN ('SYSIBM', 'SYSCAT', 'SYSSTAT', 'SYSFUN', 'SYSPROC', 'SYSPUBLIC')
                ORDER BY SCHEMANAME
            """
            
            cursor.execute(schema_query)
            schema_rows = cursor.fetchall()
            
            schemas = [row[0].strip() for row in schema_rows]
            
            cursor.close()
            pconn.close()
            ibm_db.close(conn)
            
            return schemas
            
        except Exception as e:
            logger.error(f"Failed to get DB2 schemas: {e}")
            raise ValueError(f"DB2 connection failed: {str(e)}")
    
    def _scan_db2_fallback(self, db_conn: DBConnection) -> Tuple[List[Dict], List[Dict]]:
        """DB2 데이터베이스를 직접 SQL로 스캔합니다 (SQLAlchemy inspector 우회)."""
        
        logger.info(f"Using DB2 fallback method for {db_conn.host}:{db_conn.port}/{db_conn.database}")
        
        try:
            import ibm_db
            import ibm_db_dbi
        except ImportError as e:
            logger.error(f"IBM DB2 drivers not available: {e}")
            raise ValueError("IBM DB2 drivers not installed. Please install ibm-db package.")
        
        # DB2 직접 연결 문자열
        conn_str = f"DATABASE={db_conn.database};HOSTNAME={db_conn.host};PORT={db_conn.port};PROTOCOL=TCPIP;UID={db_conn.ro_user};PWD={db_conn.ro_password};"
        logger.info(f"DB2 connection string: DATABASE={db_conn.database};HOSTNAME={db_conn.host};PORT={db_conn.port};PROTOCOL=TCPIP;UID={db_conn.ro_user};PWD=***")
        
        conn = None
        try:
            # DB2 연결 시도
            conn = ibm_db.connect(conn_str, "", "")
            if not conn:
                error_msg = ibm_db.conn_errormsg()
                logger.error(f"DB2 connection failed: {error_msg}")
                raise ValueError(f"Failed to connect to DB2 database: {error_msg}")
            
            logger.info("DB2 connection successful")
            
            # DBI 연결 생성
            pconn = ibm_db_dbi.Connection(conn)
            cursor = pconn.cursor()
            
            tables = []
            columns = []
            
            # 테이블 스캔
            logger.info("Scanning DB2 tables...")
            table_query = """
                SELECT TABSCHEMA, TABNAME, COALESCE(REMARKS, '') as REMARKS 
                FROM SYSCAT.TABLES 
                WHERE TABSCHEMA NOT IN ('SYSIBM', 'SYSCAT', 'SYSSTAT', 'SYSFUN', 'SYSPROC', 'SYSPUBLIC', 'SYSTOOLS')
                AND TYPE = 'T'
                ORDER BY TABSCHEMA, TABNAME
                FETCH FIRST 100 ROWS ONLY
            """
            
            try:
                cursor.execute(table_query)
                table_rows = cursor.fetchall()
                logger.info(f"Found {len(table_rows)} tables")
                
                for row in table_rows:
                    schema, table_name, comment = row
                    schema = schema.strip() if schema else 'DEFAULT'
                    table_name = table_name.strip() if table_name else ''
                    
                    # comment 안전 처리 (튜플/리스트 방지)
                    if isinstance(comment, (tuple, list)):
                        comment = str(comment[0]) if comment else ''
                    elif comment is None:
                        comment = ''
                    else:
                        comment = str(comment).strip()
                    
                    tables.append({
                        'schema': schema,
                        'table': table_name,
                        'comment': comment,
                        'tags': {},
                        'user_modified': False,
                        'ai_suggested': False,
                        'selected': False
                    })
                    
                    # 컬럼 스캔 (각 테이블당)
                    try:
                        column_query = """
                            SELECT COLNAME, TYPENAME, COALESCE(REMARKS, '') as REMARKS
                            FROM SYSCAT.COLUMNS 
                            WHERE TABSCHEMA = ? AND TABNAME = ?
                            ORDER BY COLNO
                            FETCH FIRST 50 ROWS ONLY
                        """
                        
                        cursor.execute(column_query, (schema, table_name))
                        column_rows = cursor.fetchall()
                        
                        for col_row in column_rows:
                            col_name, col_type, col_comment = col_row
                            col_name = col_name.strip() if col_name else ''
                            col_type = col_type.strip() if col_type else 'VARCHAR'
                            
                            # col_comment 안전 처리 (튜플/리스트 방지)
                            if isinstance(col_comment, (tuple, list)):
                                col_comment = str(col_comment[0]) if col_comment else ''
                            elif col_comment is None:
                                col_comment = ''
                            else:
                                col_comment = str(col_comment).strip()
                            
                            columns.append({
                                'schema': schema,
                                'table': table_name,
                                'column': col_name,
                                'dtype': col_type,
                                'comment': col_comment,
                                'role': None,
                                'synonyms': [],
                                'user_modified': False,
                                'ai_suggested': False,
                                'selected': False
                            })
                    except Exception as col_e:
                        logger.warning(f"Failed to scan columns for {schema}.{table_name}: {col_e}")
                        continue
                        
            except Exception as table_e:
                logger.error(f"Failed to scan tables: {table_e}")
                raise ValueError(f"Table scan failed: {str(table_e)}")
            
            # FK 관계 자동 스캔 제거 - 수동 설정만 허용
            # 조인 관계는 조인 그래프에서 수동으로 설정
            logger.info("Skipping automatic FK scan - joins will be configured manually")
            
            cursor.close()
            pconn.close()
            
            logger.info(f"DB2 scan completed successfully: {len(tables)} tables, {len(columns)} columns")
            return tables, columns
            
        except Exception as e:
            logger.error(f"DB2 fallback scan failed: {str(e)}")
            raise ValueError(f"DB2 database scan failed: {str(e)}")
        finally:
            if conn:
                try:
                    ibm_db.close(conn)
                except:
                    pass
    
    def _save_catalog_data(self, version_id: int, tables: List[Dict], columns: List[Dict], joins: List[Dict]):
        """카탈로그 데이터를 데이터베이스에 저장합니다."""
        
        # 테이블 저장 (comment 필드 안전 처리)
        for table_data in tables:
            # comment 필드 안전 처리
            if 'comment' in table_data:
                comment = table_data['comment']
                if isinstance(comment, (tuple, list)):
                    table_data['comment'] = str(comment[0]) if comment else ''
                elif comment is None:
                    table_data['comment'] = ''
                else:
                    table_data['comment'] = str(comment)
            
            catalog_table = CatalogTable(
                version_id=version_id,
                **table_data
            )
            self.db.add(catalog_table)
        
        # 컬럼 저장 (comment 필드 안전 처리)
        for column_data in columns:
            # comment 필드 안전 처리
            if 'comment' in column_data:
                comment = column_data['comment']
                if isinstance(comment, (tuple, list)):
                    column_data['comment'] = str(comment[0]) if comment else ''
                elif comment is None:
                    column_data['comment'] = ''
                else:
                    column_data['comment'] = str(comment)
            
            catalog_column = CatalogColumn(
                version_id=version_id,
                **column_data
            )
            self.db.add(catalog_column)
        
        # 조인 저장
        for join_data in joins:
            catalog_join = CatalogJoin(
                version_id=version_id,
                **join_data
            )
            self.db.add(catalog_join)
        
        self.db.commit()
    
    def get_latest_catalog(self, db_conn_id: int, owner_id: str, bot_id: int = None) -> CatalogScanResponse:
        """최신 카탈로그 정보를 반환합니다."""
        
        # 최신 버전 조회 (봇별 또는 DB 연결별)
        if bot_id:
            # 봇별 카탈로그 조회
            latest_version = self.db.query(CatalogVersion).join(DBConnection).filter(
                CatalogVersion.bot_id == bot_id,
                DBConnection.owner_id == owner_id
            ).order_by(CatalogVersion.version.desc()).first()
        else:
            # 기존 방식 (DB 연결별)
            latest_version = self.db.query(CatalogVersion).join(DBConnection).filter(
                CatalogVersion.db_conn_id == db_conn_id,
                CatalogVersion.bot_id.is_(None),
                DBConnection.owner_id == owner_id
            ).order_by(CatalogVersion.version.desc()).first()
        
        if not latest_version:
            raise ValueError("No catalog found")
        
        # 카탈로그 데이터 조회
        tables = self.db.query(CatalogTable).filter(
            CatalogTable.version_id == latest_version.id
        ).all()
        
        columns = self.db.query(CatalogColumn).filter(
            CatalogColumn.version_id == latest_version.id
        ).all()
        
        joins = self.db.query(CatalogJoin).filter(
            CatalogJoin.version_id == latest_version.id
        ).all()
        
        return CatalogScanResponse(
            version=latest_version.version,
            version_id=latest_version.id,
            tables=[CatalogTableResponse.model_validate(t) for t in tables],
            columns=[CatalogColumnResponse.model_validate(c) for c in columns],
            joins=[CatalogJoinResponse.model_validate(j) for j in joins]
        )
    
    def get_latest_version_record(self, db_conn_id: int, owner_id: str, bot_id: int = None) -> CatalogVersion | None:
        """최신 CatalogVersion 레코드를 반환합니다 (id 접근용)."""
        if bot_id:
            latest_version = self.db.query(CatalogVersion).join(DBConnection).filter(
                CatalogVersion.bot_id == bot_id,
                DBConnection.owner_id == owner_id
            ).order_by(CatalogVersion.version.desc()).first()
        else:
            latest_version = self.db.query(CatalogVersion).join(DBConnection).filter(
                CatalogVersion.db_conn_id == db_conn_id,
                CatalogVersion.bot_id.is_(None),
                DBConnection.owner_id == owner_id
            ).order_by(CatalogVersion.version.desc()).first()
        return latest_version
    
    def update_selection(self, version_id: int, selection_update: CatalogSelectionUpdate, owner_id: str):
        """카탈로그 아이템들의 선택 상태를 업데이트합니다."""
        
        # 버전 권한 확인 (CatalogVersion -> DBConnection -> owner_id 경로로)
        version = self.db.query(CatalogVersion).join(DBConnection).filter(
            CatalogVersion.id == version_id,
            DBConnection.owner_id == owner_id
        ).first()
        
        if not version:
            raise ValueError("Catalog version not found or access denied")
        
        # 테이블 선택 상태 및 메타데이터 업데이트
        if selection_update.tables:
            for table_update in selection_update.tables:
                schema = table_update.get('schema')
                table = table_update.get('table')
                
                if schema and table:
                    # 업데이트할 필드들 준비
                    update_fields = {}
                    
                    # 선택 상태
                    if 'selected' in table_update:
                        update_fields['selected'] = table_update['selected']
                    
                    # 메타데이터 필드들
                    if 'comment' in table_update:
                        update_fields['comment'] = table_update['comment']
                    if 'tags' in table_update:
                        update_fields['tags'] = table_update['tags']
                    if 'user_modified' in table_update:
                        update_fields['user_modified'] = table_update['user_modified']
                    if 'ai_suggested' in table_update:
                        update_fields['ai_suggested'] = table_update['ai_suggested']
                    
                    if update_fields:
                        self.db.query(CatalogTable).filter(
                            CatalogTable.version_id == version_id,
                            CatalogTable.schema == schema,
                            CatalogTable.table == table
                        ).update(update_fields)
        
        # 컬럼 선택 상태 및 메타데이터 업데이트
        if selection_update.columns:
            for column_update in selection_update.columns:
                schema = column_update.get('schema')
                table = column_update.get('table')
                column = column_update.get('column')
                
                if schema and table and column:
                    # 업데이트할 필드들 준비
                    update_fields = {}
                    
                    # 선택 상태
                    if 'selected' in column_update:
                        update_fields['selected'] = column_update['selected']
                    
                    # 메타데이터 필드들
                    if 'comment' in column_update:
                        update_fields['comment'] = column_update['comment']
                    if 'role' in column_update:
                        update_fields['role'] = column_update['role']
                    if 'synonyms' in column_update:
                        update_fields['synonyms'] = column_update['synonyms']
                    if 'user_modified' in column_update:
                        update_fields['user_modified'] = column_update['user_modified']
                    if 'ai_suggested' in column_update:
                        update_fields['ai_suggested'] = column_update['ai_suggested']
                    
                    if update_fields:
                        self.db.query(CatalogColumn).filter(
                            CatalogColumn.version_id == version_id,
                            CatalogColumn.schema == schema,
                            CatalogColumn.table == table,
                            CatalogColumn.column == column
                        ).update(update_fields)
        
        self.db.commit()
        logger.info(f"Selection updated for catalog version {version_id}")
    
    def add_join(self, version_id: int, join_data: CatalogJoinResponse, owner_id: str) -> int:
        """조인 관계를 추가합니다."""
        
        # 버전 권한 확인
        version = self.db.query(CatalogVersion).join(DBConnection).filter(
            CatalogVersion.id == version_id,
            DBConnection.owner_id == owner_id
        ).first()
        
        if not version:
            raise ValueError("Catalog version not found or access denied")
        
        # 새 조인 생성
        new_join = CatalogJoin(
            version_id=version_id,
            from_schema=join_data.from_schema,
            from_table=join_data.from_table,
            from_col=join_data.from_col,
            to_schema=join_data.to_schema,
            to_table=join_data.to_table,
            to_col=join_data.to_col,
            join_type=JoinType(join_data.join_type),
            cardinality=join_data.cardinality,
            note=join_data.note,
            approved=join_data.approved
        )
        
        self.db.add(new_join)
        self.db.commit()
        self.db.refresh(new_join)
        
        logger.info(f"Added join {new_join.id} for version {version_id}")
        return new_join.id
    
    def update_join(self, version_id: int, join_id: int, join_data: CatalogJoinResponse, owner_id: str):
        """조인 관계를 수정합니다."""
        
        # 조인과 버전 권한 확인
        join = self.db.query(CatalogJoin).join(CatalogVersion).join(DBConnection).filter(
            CatalogJoin.id == join_id,
            CatalogVersion.id == version_id,
            DBConnection.owner_id == owner_id
        ).first()
        
        if not join:
            raise ValueError("Join not found or access denied")
        
        # 조인 정보 업데이트
        join.from_schema = join_data.from_schema
        join.from_table = join_data.from_table
        join.from_col = join_data.from_col
        join.to_schema = join_data.to_schema
        join.to_table = join_data.to_table
        join.to_col = join_data.to_col
        join.join_type = JoinType(join_data.join_type)
        join.cardinality = join_data.cardinality
        join.note = join_data.note
        join.approved = join_data.approved
        
        self.db.commit()
        logger.info(f"Updated join {join_id} for version {version_id}")
    
    def delete_join(self, version_id: int, join_id: int, owner_id: str):
        """조인 관계를 삭제합니다."""
        
        # 조인과 버전 권한 확인
        join = self.db.query(CatalogJoin).join(CatalogVersion).join(DBConnection).filter(
            CatalogJoin.id == join_id,
            CatalogVersion.id == version_id,
            DBConnection.owner_id == owner_id
        ).first()
        
        if not join:
            raise ValueError("Join not found or access denied")
        
        self.db.delete(join)
        self.db.commit()
        logger.info(f"Deleted join {join_id} for version {version_id}") 