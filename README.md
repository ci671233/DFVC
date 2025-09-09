# DFVC Platform - DB 기반 챗봇 생성 플랫폼

DB2/PostgreSQL 데이터베이스에 특화된 챗봇 생성 및 배포 플랫폼입니다.

## 🎯 핵심 기능

- **DB 연결**: DB2, PostgreSQL 자동 스캔
- **조회**: 자연어로 데이터 질의
- **시각화**: 표, 차트, 비교 분석
- **예측**: 시계열 예측 (ETS/SARIMA/Prophet)
- **배포**: iframe 임베드 방식
- **Model Hub**: 다양한 LLM 제공자 지원

## 🛠 기술 스택

### Backend
- **FastAPI** + Python 3.11
- **SQLAlchemy** (DB2: ibm_db_sa, PG: psycopg)
- **SQLGlot** (SQL 정규화/검증)
- **BGE-M3** + pgvector (임베딩)
- **Redis** (캐시)

### Frontend
- **Next.js 14** + TypeScript
- **Tailwind CSS** + shadcn/ui
- **Cytoscape** (조인 그래프)
- **Recharts** (시각화)

### Infrastructure
- **PostgreSQL** (메타데이터)
- **Redis** (캐시)
- **Docker Compose** (개발 환경)

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 프로젝트 클론
git clone <repository-url>
cd DFVC

# 환경 변수 설정
cp infra/.env.example .env
# .env 파일을 편집하여 API 키 등 설정
```

### 2. Docker로 실행

```bash
# 전체 스택 실행
cd infra
docker-compose up -d

# 로그 확인
docker-compose logs -f
```

### 3. 개발 모드 실행

```bash
# 백엔드 (터미널 1)
cd backend
pip install -r requirements.txt
uvicorn app:app --reload

# 프론트엔드 (터미널 2) 
cd frontend
npm install
npm run dev
```

## 📋 개발 단계

### ✅ Phase 1: 기본 스캐폴드 (완료)
- [x] 프로젝트 구조 설정
- [x] 데이터베이스 모델 정의
- [x] 기본 API 엔드포인트
  - `/db-connections` - DB 연결 관리
  - `/catalog/scan` - 스키마 스캔
  - `/bots` - 봇 생성/관리
  - `/bots/{id}/query` - 질의 처리 (placeholder)
  - `/bots/{id}/embed` - 임베드 페이지
- [x] Docker 컨테이너 설정
- [x] 기본 프론트엔드 구조

### 🔄 Phase 2: 카탈로그 편집 + 조인 그래프
- [ ] 카탈로그 편집 UI (인라인 편집, CSV 업/다운로드)
- [ ] AI 제안 시스템 (설명/동의어 자동 생성)
- [ ] Cytoscape 조인 그래프 에디터
- [ ] 버전 관리 및 Undo 기능

### 🔄 Phase 3: BGE-M3 임베딩/검색
- [ ] BGE-M3 모델 통합
- [ ] pgvector 임베딩 저장
- [ ] Top-k 검색 API
- [ ] 스키마/컬럼 임베딩 인덱싱

### 🔄 Phase 4: Model Hub + SQL 생성
- [ ] Model Hub 구현 (OpenAI, Anthropic, Cohere, Ollama)
- [ ] Planner/Refiner LLM 통합
- [ ] SQLAlchemy Core SQL 생성
- [ ] SQLGlot 정규화/검증

### 🔄 Phase 5: EXPLAIN + Evidence + 시각화
- [ ] EXPLAIN 분석 및 가드
- [ ] Adaptive Preview→Full 모드
- [ ] Evidence 탭 (Plan/SQL/테이블/컬럼/조인 경로)
- [ ] Recharts 시각화 컴포넌트

### 🔄 Phase 6: 예측 + 벤치마크
- [ ] ETS/SARIMA 예측 엔진
- [ ] Prophet 플러그인
- [ ] 벤치마크 및 스코어카드
- [ ] 운영 대시보드

## 🔧 API 문서

### 카탈로그 API
- `POST /db-connections` - DB 연결 생성
- `GET /db-connections` - DB 연결 목록
- `POST /catalog/scan?db_conn_id={id}` - 스키마 스캔
- `GET /catalog/{db_conn_id}` - 카탈로그 조회
- `PATCH /catalog/{version_id}` - 카탈로그 수정

### 봇 API
- `POST /bots` - 봇 생성
- `GET /bots` - 봇 목록
- `GET /bots/{id}` - 봇 상세
- `PATCH /bots/{id}/settings` - 봇 설정 수정
- `POST /bots/{id}/query` - 질의 처리
- `GET /bots/{id}/embed` - 임베드 페이지

## 📊 데이터 모델

```
db_connections -> catalog_versions -> {catalog_tables, catalog_columns, catalog_joins}
db_connections -> bots -> queries
model_credentials (API 키 관리)
```

## 🔒 보안

- **읽기 전용 DB 접근**
- **파라미터 바인딩**
- **Embed Key 인증**
- **도메인 allowlist**
- **레이트 리밋**

## 📈 최적화

- **Redis 캐시** (Plan/SQL/결과)
- **사전 통계 캐시**
- **동적 Top-k 조절**
- **조인 경로 프리컴퓨트**
- **EXPLAIN 결과 캐시**

## 🤝 기여

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 라이선스

MIT License 