# Workflow Approval Management System (Backend)

An asynchronous, secure backend API for managing engineering workflow approval requests, built with **Python 3**, **FastAPI**, **SQLAlchemy ORM (2.0)**, and **PostgreSQL**.

---

## 1. Project Features
*   **Asynchronous Processing**: Non-blocking database transactions using `asyncpg`.
*   **OAuth 2.0 Integration**: Strict login and user auto-provisioning via Google accounts.
*   **Access Guards**: Clean role segregation (`Requester` vs `Reviewer`) at routing layers.
*   **Security**: Encrypted JWT session tokens and UUID v4 primary keys to prevent enumeration attacks.
*   **Comprehensive Testing**: Async SQLite test suite with 100% mocked Google APIs.

---

## 2. Directory Layout
```
backend/
├── app/
│   ├── api/          # Route handlers & deps
│   ├── core/         # Config & JWT security
│   ├── database/     # Async engines & session getters
│   ├── models/       # SQLAlchemy Declarative models
│   ├── schemas/      # Pydantic input/output validations
│   ├── services/     # Business logic layers
│   ├── tests/        # Pytest async test suite
│   └── main.py       # FastAPI application configuration
```

---

## 3. Environment Configurations

Create a `.env` file in the `backend/` directory (or workspace root if running from the root). Below are the required configurations:

```env
# Core settings
SECRET_KEY=your_jwt_signature_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Database Connection (Async PG)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/workflow_db

# Google OAuth 2.0 Credentials
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback
```

---

## 4. Local Setup & Execution

### Prerequisites
*   Python 3.11+
*   PostgreSQL running locally (or configured connection string)

### 4.1 Install Dependencies
Run from the root or backend directory:
```bash
# Verify Python launcher works
py -m venv venv
venv\Scripts\activate

# Install requirements
pip install fastapi uvicorn sqlalchemy asyncpg aiosqlite python-jose[cryptography] pydantic-settings httpx email-validator pytest pytest-asyncio
```

### 4.2 Start Backend Server
```bash
# Start FastAPI dev server (auto-creates tables on start)
uvicorn backend.app.main:app --reload --port 8000
```
The server will start at `http://localhost:8000`. The interactive Swagger documentation will be available at `http://localhost:8000/docs`.

### 4.3 Running the Tests
```bash
# Runs the full async test suite (17 tests)
py -m pytest -v
```

---

## 5. API Documentation Summary

### 5.1 Authentication Namespace (`/api/v1/auth`)
*   `GET /auth/google/login`: Redirects the client to Google's accounts consent page.
*   `GET /auth/google/callback`: Receives authentication code, exchanges it with Google, provisions user (default role: `Requester`), and redirects back to React frontend with JWT.
*   `GET /auth/me`: Retrieves details of the authenticated caller. Requires Bearer Token.

### 5.2 Requests Namespace (`/api/v1/requests`) (Requester Role Required)
*   `POST /requests`: Submits a new pending request.
*   `GET /requests`: Lists all requests created by the authenticated requester.
*   `GET /requests/{id}`: Retrieves details of a single request. (Creator or assigned reviewer only).
*   `PUT /requests/{id}`: Modifies title, description, priority, or reviewer of a request. (Creator-only, PENDING status only).
*   `DELETE /requests/{id}`: Deletes a request. (Creator-only, PENDING status only).

### 5.3 Reviewer Namespace (`/api/v1/reviewer`) (Reviewer Role Required)
*   `GET /reviewer/requests`: Lists all PENDING requests assigned specifically to this reviewer.
*   `POST /reviewer/requests/{id}/approve`: Approves the request. Registers a `ReviewAction` and sets status to `APPROVED`.
*   `POST /reviewer/requests/{id}/reject`: Rejects the request. Registers a `ReviewAction` and sets status to `REJECTED`.

### Final Assessment Status
- [x] Google OAuth authentication flow verified and secured.
