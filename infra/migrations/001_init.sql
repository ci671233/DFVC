-- 초기 스키마 생성
-- SQLAlchemy가 자동으로 테이블을 생성하므로 기본 설정만 포함

-- pgvector 확장 활성화 (Phase 3에서 추가)
-- CREATE EXTENSION IF NOT EXISTS vector;

-- 샘플 데이터 (개발용) - 테이블이 생성된 후에 추가될 예정
-- 이 스크립트는 PostgreSQL 초기화 시에만 실행됨
-- 실제 테이블 생성은 SQLAlchemy가 담당

SELECT 'PostgreSQL initialized successfully' as status; 