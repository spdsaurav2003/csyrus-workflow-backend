# Engineering Decisions

This document outlines the architectural choices, database design, authentication mechanisms, testing strategies, and engineering trade-offs adopted for the Workflow Approval Management System.

---

## 1. Architectural Patterns & Choices

### 1.1 Layered Architecture & Separation of Concerns
The backend codebase follows a strict separation of concerns divided into distinct layers:
*   **Routing Layer (`backend/app/api/`)**: Handlers define HTTP routes, request/response models (Pydantic validation schemas), and inject dependency endpoints. Routers delegate all core business validation and state modifications to the services.
*   **Service Layer (`backend/app/services/`)**: Housing the core business rules. Services manage user lookup/creation, database operations, state transitions, validation, and authorization check boundaries. They are database-session agnostic and accept the transaction session through dependency injection.
*   **Database Layer (`backend/app/database/` & `backend/app/models/`)**: Manages connections, base declarative models, and session generators.
*   **Abstraction Benefit**: This structure decouples HTTP request parameters (headers, query params, payloads) from the underlying domain logic, making components easily unit-testable and highly extensible.

### 1.2 Frontend Separation of Concerns
The frontend follows clean React paradigms:
*   **API Service Layer (`frontend/src/api/`)**: Segregates raw Axios calls into service modules (`requestsApi.js`, `reviewerApi.js`), abstracting server endpoints and data parsing.
*   **State Providers (`frontend/src/context/`)**: Controls session states globally via `AuthContext`, abstracting token validation and storage actions from individual screens.
*   **Routing Wrappers (`frontend/src/routes/`)**: Encapsulates access constraints (`ProtectedRoute` and `RoleRoute`) as layout wrappers, ensuring route definitions cleanly map to authorization layers.

---

## 2. Database Design & Concurrency

### 2.1 Async Drivers & High Concurrency (`asyncpg`)
*   **Decision**: Leveraged standard SQLAlchemy declarative ORM coupled with the `asyncpg` database driver.
*   **Rationale**: FastAPI runs on the asynchronous ASGI framework. Utilizing traditional synchronous blocking drivers (like `psycopg2`) blocks the event loop on database transactions, rendering async capabilities useless. `asyncpg` operates completely asynchronously, permitting database operations to scale natively and execute concurrently under high load.

### 2.2 UUID Primary Keys
*   **Decision**: Implemented UUID v4 primary keys for all entities (`User`, `ApprovalRequest`, `ReviewAction`).
*   **Rationale**:
    *   **Anti-Enumeration Security**: Prevents malicious actors from guessing sequential integer IDs (ID enumeration attacks) to view or modify unauthorized requests.
    *   **Distributed Uniqueness**: Allows clients or distributed database shards to generate identifiers independently without central database sequence locks.

---

## 3. Authentication Design

### 3.1 Strict Google OAuth 2.0 Flow
*   **Decision**: Adopted a secure, backend-mediated Google OAuth 2.0 redirection flow.
*   **Rationale**: Rather than parsing identities directly in the client, the backend constructs the redirect URL, exchanges authorization codes directly with Google’s token endpoint using async `httpx` calls, queries Google UserInfo, provisions new users, and returns an encrypted JWT. This limits access key exposure.

### 3.2 Transparent JWT Interception (Frontend Client)
*   **Decision**: Configured request and response interceptors on the Axios client ([client.js](file:///c:/Users/DELL/OneDrive/Desktop/Csyrus_Assessment/frontend/src/api/client.js)).
*   **Transparent Decision-Making**:
    *   **Request Interceptor**: Dynamically injects `Authorization: Bearer <JWT>` header on all outgoing API calls.
    *   **Response Interceptor**: Transparently intercepts any `401 Unauthorized` responses globally. Rather than letting individual components crash or fail silently when a session expires or is revoked, the interceptor immediately clears `localStorage` token data and executes a full window redirect to `/login?expired=true`.

---

## 4. Testing Strategy

### 4.1 Isolated Async Database Testing (`aiosqlite`)
*   **Decision**: Used in-memory SQLite (`sqlite+aiosqlite:///:memory:`) combined with transaction rollbacks per test.
*   **Rationale**: Running backend tests against local databases pollutes local environments and requires extensive cleanup logic. By using `aiosqlite` with a shared `StaticPool`, each test runs asynchronously against an isolated database segment. Wrapping each execution block in an ORM transaction rollback keeps test suites extremely fast and self-cleaning.

### 4.2 Mocked Frontend API Layer
*   **Decision**: Utilized Vitest's `vi.mock()` to isolate React component tests.
*   **Rationale**: Mocking the services (`requestsApi` and `reviewerApi`) ensures tests focus purely on rendering parameters, state transitions, validation, and dashboard callbacks without executing network requests or requiring live backend instances.

---

## 5. Architectural Trade-offs & Prioritization

*   **Trade-off (Clean UI vs. Design Styling)**: Given the 24-hour time constraint, visual efforts were directed toward clean, minimal, responsive, and functional layout structures (colored priority badges, legible tabular summaries, clean overlay dialog boxes) rather than complex custom CSS (glassmorphism details, high-end animation libraries).
*   **Rationale**: Prioritized core backend concurrency safety, strict role segregation dependencies, and robust unit-testing coverage. This ensures that the deliverable represents a production-grade codebase with high architectural integrity, keeping style sheets clear and functional.
