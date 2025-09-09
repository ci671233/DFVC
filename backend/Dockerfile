FROM python:3.11-slim

WORKDIR /app

# 시스템 의존성 설치 (IBM DB2 지원 포함)
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    unixodbc-dev \
    build-essential \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python 의존성 설치
COPY requirements.txt .

# pip 업그레이드 및 기본 패키지 설치
RUN pip install --no-cache-dir --upgrade pip

# IBM DB2 드라이버를 제외한 패키지들 먼저 설치
RUN grep -v "ibm-db" requirements.txt > requirements_temp.txt && \
    pip install --no-cache-dir -r requirements_temp.txt

# IBM DB2 드라이버 설치 (실패해도 계속 진행)
RUN pip install --no-cache-dir ibm-db-sa==0.4.0 || \
    echo "Warning: IBM DB2 driver installation failed. PostgreSQL-only mode."

# 애플리케이션 코드 복사
COPY . .

# 포트 노출
EXPOSE 8000

# 애플리케이션 실행
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"] 