# Engineering Decisions

This document outlines the key architectural decisions, design patterns, and trade-offs made during the development of the Workflow Approval Management System.

## 1. Backend Architecture

### 1.1 Asynchronous Database Engine (SQLAlchemy + asyncpg)
* **Decision**: Configured SQLAlchemy with `asyncpg` to utilize async/await database operations.
* **Rationale**: FastAPI is built on ASGI and executes operations concurrently. Using a blocking database driver (`psycopg2`) would serialize database requests under high load, negating FastAPI's performance benefits. Async operations prevent thread-pool saturation and maximize throughput.

### 1.2 UUID Primary Keys
* **Decision**: Used UUIDs (v4) instead of auto-incrementing sequential integers for all entity IDs (`User`, `ApprovalRequest`, `ReviewAction`).
* **Rationale**:
  - Prevents **ID Enumeration Attacks** (users guessing sequential URLs to access unauthorized requests).
  - Guarantees uniqueness across distributed databases without relying on centralized auto-increment locks.
  - Aligns with modern security practices for APIs.

### 1.3 Automatic Schema Creation
* **Decision**: Implemented an asynchronous database creation helper within FastAPI's `lifespan` context manager.
* **Rationale**: Avoids the operational overhead of running external migration scripts (like Alembic) for initial setup in a clean deployment. When the app starts up, database tables are automatically provisioned.

---

## 2. Frontend Architecture & State

### 2.1 Axios Interceptors for Session Management
* **Decision**: Designed an Axios instance with request and response interceptors ([client.js](file:///c:/Users/DELL/OneDrive/Desktop/Csyrus_Assessment/frontend/src/api/client.js)).
* **Transparent Decision-Making (Edge-Case Handling)**:
  - **Request Interceptor**: Automatically pulls the current JWT token from `localStorage` and injects the `Authorization: Bearer <token>` header dynamically into every outgoing call. This abstracts session maintenance from visual components.
  - **Response Interceptor**: Intercepts any `401 Unauthorized` responses globally. Rather than letting individual components crash or fail silently when a session expires or is revoked, the interceptor immediately clears `localStorage` token data and executes a full window redirect to `/login?expired=true`.

### 2.2 AuthContext & Session Auto-Recovery
* **Decision**: Implemented React Context (`AuthContext`) and custom hook (`useAuth`) to keep authentication state globally accessible.
* **Rationale**: On initial mount, if a token exists in `localStorage`, the context calls the `/auth/me` endpoint to retrieve user credentials. If the call succeeds, the session is restored seamlessly; if it fails (e.g. invalid or expired token), the interceptor or service handles token cleanup.

### 2.3 Component Guarding (ProtectedRoute & RoleRoute)
* **Decision**: Used layout-nested router wrappers (`ProtectedRoute` and `RoleRoute`).
* **Rationale**:
  - `ProtectedRoute` ensures that unauthenticated clients cannot access dashboard routes.
  - `RoleRoute` enforces strict role boundaries (preventing a `Requester` from loading `Reviewer` dashboards, and vice versa) at the client-side router level, matching the endpoint constraints.

---

## 3. Testing Strategy

### 3.1 AnyIO for Async Test Suite
* **Decision**: Configured the test suite to use `anyio` backend over standard `pytest-asyncio` loop overrides.
* **Rationale**: `pytest-asyncio` loop scopes frequently conflict with FastAPI's native async lifespan management, leading to `AssertionError` during setup. `anyio` manages clean thread loops per test, offering superior isolation and reliability.

### 3.3 Precise HTTP Intercept Mocking
* **Decision**: Implemented side-effect mocking on `httpx.AsyncClient` methods.
* **Rationale**: When using `httpx` to simulate API calls to the local FastAPI client in tests, patching `httpx.AsyncClient` globally mocks the local test client itself. By implementing url-aware filters (`googleapis.com` checks), we target and mock only the external Google OAuth requests, while letting local routing pass through natively.
