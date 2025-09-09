# DB 기반 챗봇 생성 플랫폼 — 최종 사양서 (Final, for Cursor)

> **핵심 요약**
> - **배포**: `iframe` **한 가지 방식**  
> - **데이터 소스**: **DB2**, **Postgres**   
> - **기능**: **조회**, **시각화(표/차트/비교)**, **예측**  
> - **모델**: **Model Hub**(다수 제공자/로컬 모델 자유 조합)  
> - **조인**: **기본 허용 홉 4**(경고만, 차단 없음)  
> - **원칙**: 자동화는 제안일 뿐. **모든 설정은 웹에서 수정/되돌리기 가능**.  
> - **SQL 생성**: *Plan JSON → SQLAlchemy Core(생성) → SQLGlot(정규화/검사) → EXPLAIN 가드 → 실행*

---

## 1. 제품 콘셉트

- **DB 중심** 플랫폼: 문서 RAG 없이 **운영 DB**만으로 동작  
- **Dify 느낌의 Model Hub + MindsDB 느낌의 기능(시각화/예측) 결합**  
- 사용자(기관/부처)별로 **하나의 DB에 특화된 챗봇을 여러 개** 생성·운영

---

## 2. 사용자 여정(모든 설정은 웹에서)

1) **챗봇 만들기**: 이름/설명/아이콘  
2) **DB 연결**: DB2/PG 계정 → **스캔**(테이블/컬럼/PK/FK/COMMENT) → 카탈로그 vN  
3) **설정**  
   - 스키마 설명/동의어: 인라인 편집·CSV 업/다운·**AI 제안(체크 적용/Undo)**  
   - **조인 그래프**(Cytoscape): 자유 편집, **기본 4홉 경고**(차단 없음), 버전/Undo  
   - **기능 토글**: 조회/시각화/예측  
   - **Model Hub**: 역할별 모델 선택(Planner/Refiner/Summarizer/Embedding/Reranker)  
   - **가드**: Adaptive Preview→Full, TIMEOUT/LIMIT, EXPLAIN 임계, 그레인 자동조절, PII 마스킹  
4) **테스트**: 결과(표/차트/예측) + **Evidence 탭**(Plan/SQL/테이블/컬럼/필터/조인 경로) **항상 ON**  
5) **배포**: `iframe` URL 발급(Embed Key + **도메인 allowlist** + `postMessage` 이벤트)

---

## 3. 기능 정의

### 3.1 조회
- 자유로운 다중 조인(그래프 기준, **기본 4홉** 경고)  
- 패턴: `SELECT cols FROM tables JOIN... WHERE filters ORDER BY time|id DESC LIMIT n`  
- Evidence: SQL, 사용 테이블/컬럼, 필터, 조인 경로

### 3.2 시각화(표/차트/비교)
- **표**: 집계 테이블(그룹 ≤2, 정렬/Top-N)  
- **차트**: 라인(시계열), 바(범주), 파이(구성), 히트맵(2차원)  
- **비교**: 기간(전월/전년/반기/연도) 또는 그룹(지역/성별 등)  
- 내부 프리셋(옵션): 집계/랭킹/비교 스위치 제공

### 3.3 예측(시계열 Forecast)
- 입력: `metric`, `time_col`, `grain`, 예측창 `h`  
- 알고리즘: **ETS/SARIMA**(statsmodels), (플러그인) **Prophet**  
- 사전 진단: 길이/결측/계절성 → 불충분 시 경고 및 추세선 대체  
- Evidence: 훈련 윈도우, MAE/MAPE, 신뢰구간, 알고리즘/파라미터

---

## 4. Model Hub

### 4.1 역할(Role)
`planner`(Plan JSON) / `refiner`(형식 교정) / `summarizer`(설명) / `embedding`(BGE-M3 기본) / `reranker`(선택)

### 4.2 제공자/모델(예)
- **OpenAI**: `gpt-4o`, `gpt-4o-mini`  
- **Anthropic**: `claude-3.5-sonnet/haiku`  
- **Google**: `gemini-1.5`  
- **Cohere**: `command`, `rerank-v3`  
- **Local**: **Ollama/vLLM** — `SQLCoder-7B/15B`, `Llama-3 8B/70B`, `Qwen2`  
- **Embedding**: **BGE-M3**(pgvector), 대체 가능(e5-large, text-embedding-3-small 등)

### 4.3 구성
- **모델 레지스트리** UI: 제공자 추가, API Key 저장(KMS), 모델→역할 매핑  
- **호환성 매트릭스**: JSON 준수율/지연/비용 통계(추천 배지)  
- **봇별 프로필**: 역할별 모델 지정(프리셋 없이 자유 조합)

`models.yaml` 예시
```yaml
providers:
  - id: openai
    type: openai
    models:
      - { id: gpt-4o, roles: [planner, summarizer], json_strict: true, ctx: 128k }
      - { id: gpt-4o-mini, roles: [refiner, summarizer], json_strict: true }
  - id: ollama
    type: ollama
    endpoint: http://localhost:11434
    models:
      - { id: sqlcoder-7b, roles: [planner], json_strict: true }
      - { id: llama3-8b, roles: [refiner, summarizer] }
embeddings:
  - { id: bge-m3, provider: local, dim: 1024 }
defaults: {}

## 5. 데이터 카탈로그 & 조인 그래프

자동 스캔: 테이블/컬럼/PK/FK/COMMENT

설명/동의어: 인라인 편집, CSV 업/다운, AI 제안(체크 적용/Undo)

역할 태그(선택): time | metric | dimension | id

조인 그래프(Cytoscape)

엣지 자유 편집(FK 자동 + 임의 추가), 카디널리티 메모, 버전/Undo

경고 배지: 사이클, 고카디널리티, 홉>4, 인덱스 없음(차단 없음)

경로 인스펙터: 최단/대안 경로 하이라이트

그래프 저장 포맷(예)
{
  "version": 3,
  "nodes": [{"id":"edu.students"}, {"id":"edu.enrollments"}, {"id":"edu.schools"}],
  "edges": [
    {"id":"e1","from":"edu.enrollments.student_id","to":"edu.students.id","cardinality":"N:1","approved":true},
    {"id":"e2","from":"edu.enrollments.school_id","to":"edu.schools.id","cardinality":"N:1","approved":true}
  ]
}


## 6. Plan JSON 스키마
{
  "feature": "lookup|visualize|forecast",
  "type": "table|chart|comparison",               // visualize일 때
  "select": ["..."], "from": ["..."],
  "joins": [{"from":"t.col","to":"u.col"}],
  "where": ["..."], "group_by": ["..."], "order_by": ["..."],
  "limit": 1000,

  "time_col": "schema.table.col",                 // visualize/forecast
  "grain": "day|month|year",                      // visualize(ts)/forecast
  "metric": "SUM(qty*price) AS sales",            // visualize/forecast
  "top_n": 10,                                    // visualize: ranking
  "compare": {"kind":"period|group","a":"2023","b":"2024"},  // visualize: comparison

  "forecast": { "h": 6, "algo": "auto|ets|sarima", "conf": 0.95 }  // 예측
}
Validator 규칙(요약)

필수: feature, select/from/where/limit / ts·forecast는 time_col(+grain) 필수

SELECT * 금지 / group_by 차원 ≤ 3 / 사이클 금지 / 홉>4 경고

기간 누락 시 기본 기간 주입 또는 EXPLAIN 결과에 따라 Preview 전환

Refiner 실패 시 원인 포함 에러


## 7. SQL 파이프라인
질문
 → (BGE-M3) 스키마/컬럼 Top-k
 → Planner(선택 모델) → Plan JSON
 → Validator(규칙 + Refiner LLM)
 → SQLAlchemy Core(생성; DB2: ibm_db_sa, PG: psycopg)
 → SQLGlot(파싱/정규화/정책 검사)
 → EXPLAIN(비용/rows/SeqScan/대형 HashJoin)
    ↳ 위험 시 Preview(기간축소/샘플링) 또는 grain 완화(day→month→year)
 → 실행(READ-ONLY, TIMEOUT, LIMIT)
 → Summarizer(설명/캡션) + Evidence(항상 ON)


## 8. 가드(Adaptive)

글로벌: READ-ONLY, TIMEOUT=8s, LIMIT=1000, SELECT * 금지, GROUP BY ≤3

EXPLAIN 임계: 예상 rows/전체비용/SeqScan/대형 HashJoin(웹에서 조정)

Preview→Full:

기본은 제한 없음

위험 탐지 시 Preview(최근 24M/샘플링) 제안 → 사용자가 Full 클릭 시 풀 히스토리

그레인 자동조절(day→month→year)로 대용량 시각화 안정화

PII 마스킹: 주민/전화/이메일 정규식 + 테이블/컬럼 룰

조인 경고: 기본 4홉 초과, 사이클, 고카디널리티 — 경고만 표기


guards.yaml 예시
timeout_ms: 8000
row_limit: 1000
explain_threshold:
  max_estimated_rows: 5000000
  ban_seq_scan_on: ["fact_enrollments"]
strategy:
  preview_months: 24
  grain_auto_relax: true
  allow_full_history_on_confirm: true
safety:
  max_groupby_dims: 3
  ban_select_star: true
join:
  default_hops: 4


## 9. 임베딩/검색

임베딩: BGE-M3 + pgvector

인덱싱 단위: 테이블 노드(name+설명+대표 컬럼), 컬럼 노드(table.col+설명+동의어+역할)

검색: 질문→BGE-M3 임베딩→Top-k(이름 일치/역할 가중)→Planner 컨텍스트로 주입


## 10. 예측 엔진

ETS/SARIMA 기본, Prophet 플러그인 옵션

Preview: 최근 24M 훈련, Full: 전체 윈도우

Evidence: 윈도우/알고리즘/파라미터/MAE/MAPE/CI


## 11. 임베드(배포)
### 11.1 보안 모델

Embed Key(장기·회전 가능) + 도메인 allowlist(Origin 검사)

두 가지 모드

Public: 키 없이, 허용 도메인에서만 로드

Protected: ?key=EMBED_KEY 쿼리로 전달(키 회전 가능, 레이트리밋/할당량)

선택: 서버-사이드 서명 헤더(HMAC)로 추가 검증 가능

### 11.2 코드 예시
<iframe
  src="https://app.host/bots/{botId}/embed?key=EMBED_KEY&theme=auto"
  style="width:100%;height:640px;border:0"
  allow="clipboard-read; clipboard-write">
</iframe>
<script>
  window.addEventListener('message', (e) => {
    // e.data.type: loaded | query:start | query:finish | error | open:evidence | export:csv
  });
</script>

환경 변수 예시
EMBED_KEY_ROTATION=enabled
ALLOWED_EMBED_ORIGINS=example.gov,*.agency.go.kr


## 12. 데이터 모델(요약)
db_connections(id, owner_id, type ENUM('db2','postgres'), host, db, ro_user, created_at, meta JSONB)
catalog_versions(id, db_conn_id, version INT, created_at)
catalog_tables(version_id, schema, table, comment, tags JSONB, user_modified BOOL, ai_suggested BOOL)
catalog_columns(version_id, schema, table, column, dtype, comment, role ENUM('time','metric','dimension','id'), synonyms TEXT[], user_modified BOOL, ai_suggested BOOL)
catalog_joins(version_id, from_table, from_col, to_table, to_col, cardinality TEXT, note TEXT, approved BOOL)

bots(id, owner_id, db_conn_id, name, enabled_features TEXT[], model_profile JSONB, guards JSONB, embed_mode TEXT, created_at)
queries(id, bot_id, question TEXT, plan_json JSONB, sql TEXT, latency_ms INT, rows INT, status TEXT, error_type TEXT, preview BOOL, created_at)

model_credentials(owner_id, provider, key_ref, scope ENUM('org','project','user'))


## 13. API

POST /catalog/scan → { version, tables, columns, joins }

PATCH /catalog/:version → 설명/동의어/조인 수정(버전/Undo)

POST /bots → { id, embed_url }

PATCH /bots/:id/settings → 기능/모델/가드/그래프 저장

POST /bots/:id/query → { answer, table?, chart?, forecast?, evidence, meta }

POST /bots/:id/bench/run → { scorecard }

GET /bots/:id/embed → iframe URL(Embed Key/테마/허용 도메인 검증)


## 14. 프런트/백엔드 스캐폴드
backend/ (FastAPI, Python 3.11)
  app.py (routes: catalog, bots, query, bench, embed)
  services/
    planner.py        # Model Hub 라우팅
    refiner.py
    summarizer.py
    embedding.py      # BGE-M3 + pgvector
    sql_builder.py    # SQLAlchemy Core (DB2: ibm_db_sa, PG: psycopg)
    sql_check.py      # SQLGlot parse/normalize/policy
    explain.py        # PG/DB2 EXPLAIN parser
    execute.py        # read-only, timeout, limit
    forecast.py       # ETS/SARIMA(+Prophet)
    catalog.py        # scan/edit/version/diff
  repo/ (pg, redis)
  config.py

frontend/ (Next.js + TS + Tailwind + shadcn/ui + Cytoscape + Recharts)
  app/bots/new/page.tsx
  app/bots/[id]/settings/page.tsx    # Model Hub, 가드, 조인 그래프, 스키마 편집
  app/bots/[id]/chat/page.tsx        # 질의/표/차트/예측 + Evidence
  app/bots/[id]/bench/page.tsx
  app/bots/[id]/logs/page.tsx
  components/JoinGraph.tsx, EvidenceTabs.tsx, ModelSelector.tsx ...

infra/
  docker-compose.yml
  migrations/
  .env.example


## 15. SLO & 스코어카드

정확도(조회/시각화) ≥ 85%, 수치 오차 ≤ 1%

예측: MAE/MAPE 기준선 달성(데이터셋별 목표 설정)

지연 p50 ≤ 2s, p95 ≤ 6s(Preview 포함), 타임아웃 < 2%

실패 라벨: retrieval | plan | validation | explain | exec | summary


## 16. 비효율 개선(최적화 권고안) — 반드시 반영

플랜/SQL/결과 캐시: (질문+스키마 버전+모델) 해시 키로 Redis 캐시(TTL 분리: plan>sql>result)

사전 통계 캐시: 테이블별 row_count, time_col min/max, 상위 카테고리 Top-N. EXPLAIN 호출을 30~50% 절감

동적 Top-k: 임베딩 검색 k를 20→(질문 길이/유사도)에 따라 8~20로 자동 조절

조인 경로 프리컴퓨트: 1~4홉 최단 경로를 전처리해 Planner 힌트로 제공

Plan JSON 필드 최소화: feature별 필수만 요구(lookup: select/from/where/limit, visualize: +time_col/grain, forecast: +metric/h)

단일 LLM 어댑터: 모든 제공자를 통합 인터페이스로 래핑(타임아웃/재시도/서킷브레이커 공통)

EXPLAIN 결과 캐시: 동일 SQL(normalized) 재사용 시 EXPLAIN 생략

연산 축소 규칙: GROUP BY 3차원 초과 시 자동 경고·차원 축소 제안

연속 쿼리 배치(벤치/대량 테스트): 커넥션 풀·트랜잭션 재사용

오류 라우팅: 실패 원인별(회수/플랜/검증/EXPLAIN/실행/요약) 재시도 정책 분리

## 17. 보안/컴플라이언스

DB 접근: 읽기 전용, DDL/DML 금지, 파라미터 바인딩, statement_timeout

임베드: Embed Key 회전 + 도메인 allowlist + 레이트리밋

감사: 카탈로그/조인/설정 변경 버전 이력, 모든 질의 Evidence 영구 보관(정책에 따름)

온프렘/폐쇄망: 로컬 LLM(Ollama/vLLM) 및 내부 프록시 지원

## 18. 단계별 진행(개발 플랜)

Phase 1: 스캐폴드/기본 API(/catalog/scan, /bots, /query) + /bots/new//chat

Phase 2: 카탈로그 편집 + 조인 그래프(Cytoscape) + 버전/Undo

Phase 3: BGE-M3 임베딩/검색 + Top-k API

Phase 4: Model Hub + Planner/Refiner + SQLAlchemy/SQLGlot

Phase 5: EXPLAIN/Adaptive Preview→Full + Evidence + 시각화

Phase 6: 예측 엔진 + 벤치/스코어카드 + 운영 대시보드

