# Stock Agent Lab

국내·미국 주식 데이터를 수집·분석하고 전략 연구, 백테스트, 규칙 기반 예측, 모의매매와 위험관리를 수행하는 완전 독립형 로컬 프로그램입니다. 외부 기기, 모바일 앱, 클라우드와 연결하지 않으며 API와 웹 화면은 `127.0.0.1`에만 바인딩됩니다.

## 빠른 시작

요구 도구: Git, Python 3.11 이상(권장 3.12), Node.js 20 이상, npm. PowerShell에서 실행합니다.

```powershell
# Run from the repository root
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

PostgreSQL이 아직 없으면 먼저 기능 검증용 SQLite로 실행할 수 있습니다. 루트 `.env`에서 다음 한 줄만 임시로 바꿉니다.

```env
DATABASE_URL=sqlite:///./data/stock_agent.db
```

그 다음:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-all.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\seed-data.ps1
```

웹: http://127.0.0.1:5173  
API 문서: http://127.0.0.1:8100/docs

개별 실행은 `run-backend.ps1`, `run-frontend.ps1`을 각각 사용합니다.

## PostgreSQL 준비

Docker Desktop이 있다면:

```powershell
docker compose up -d postgres
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

네이티브 PostgreSQL을 사용한다면 관리자 `psql`에서:

```sql
CREATE USER stock_agent WITH PASSWORD 'stock_agent';
CREATE DATABASE stock_agent OWNER stock_agent;
```

그 후 `.env.example`의 PostgreSQL `DATABASE_URL`을 `.env`에 유지하고 Alembic을 실행합니다. 운영용 비밀번호는 반드시 변경하십시오.

## 테스트

```powershell
.\scripts\test-backend.ps1
.\scripts\test-frontend.ps1
```

## 데이터 원칙

- PostgreSQL: 종목, 전략, 신호, 예측, 백테스트, 모델, 모의주문, 포지션, 위험한도, 작업, 감사 이벤트.
- Parquet: 원본/분봉/지표/피처/학습/백테스트 대용량 시계열.
- 원본은 `data/raw`에서 수정하지 않고 계산 결과는 `data/processed`, `data/features`에 저장합니다.
- Mock provider는 고정 시드로 KR 30 + US 30종목, 각각 520거래일을 생성합니다.

## 보안 및 실거래 차단

`.env`와 데이터 파일은 Git에서 제외됩니다. API 키는 백엔드 환경변수로만 전달되며 프론트엔드에는 노출되지 않습니다. 토큰 저장소는 구현하지 않았습니다. `DisabledLiveBroker`는 모든 호출을 `LIVE_TRADING_DISABLED`로 거부하며 실제 주문 구현이나 호출 경로가 없습니다.

토스 연결 전 확인 항목은 [docs/toss-api-todo.md](docs/toss-api-todo.md), 설계는 [docs/architecture.md](docs/architecture.md)를 참고하십시오.

