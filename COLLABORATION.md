# Collaboration & Production Roadmap

This document outlines the project assumptions, constraints, known architectural limitations, proposed production-level modifications, and scalability considerations.

---

## 1. System Assumptions & Core Boundaries

### 1.1 Secure Environment Variables
*   **Assumption**: The deployment target environment supports standardized, secure injecting of environment variables (e.g., container settings, Kubernetes Secrets, AWS Parameter Store) to prevent hardcoded secrets in the repository.

### 1.2 Strict Role Enforcements
*   **Assumption**: The organizational workflow mandates a clear separation of capabilities:
    *   **Requesters** can submit, edit, or delete requests but cannot approve or reject them.
    *   **Reviewers** can view assigned requests, write review summaries, and execute state changes, but cannot write requests.
    *   This boundary is strictly enforced both at the client-side router level (`RoleRoute`) and the API route handler dependencies (`get_current_requester`, `get_current_reviewer`).

---

## 2. Known Limitations (Assessment vs. Production)

### 2.1 Testing Database Differences (SQLite vs. Postgres)
*   **Constraint**: The automated backend tests run against an in-memory SQLite database via `aiosqlite`.
*   **Limitation**: SQLite operates slightly differently than PostgreSQL regarding foreign key delete cascading constraints, complex index operations, and locking locks. While fully isolated for fast test suites, staging environments must run on PostgreSQL to mirror production behaviors.

### 2.2 Table Provisioning vs. Migration Engines
*   **Constraint**: Table creation is executed dynamically on startup via SQLAlchemy metadata hooks.
*   **Limitation**: This approach is only viable for early stage prototyping or greenfield deployments. It lacks the version tracking and rollbacks needed when modifying table structures in running production systems without causing data loss.

---

## 3. Production Readiness Roadmap

To transition this application to a production-grade system, the following implementations are required:

### 3.1 Migration Tracking (Alembic)
*   Integrate **Alembic** to manage database schema updates.
*   Disable automatic metadata creation in the application startup hooks and execute `alembic upgrade head` inside container initialization scripts.

### 3.2 Key-Value Cache and Rate-Limiting (Redis)
*   Deploy **Redis** cache clusters to store session caches and fetch profile records, reducing read load on PostgreSQL.
*   Implement API rate-limiting middleware (e.g., using `slowapi`) to block brute-force resource requests.

### 3.3 CI/CD & Automated Delivery Pipelines
*   Establish automated workflows (e.g., GitHub Actions) to:
    *   Run linting/compilation checks (`flake8`, `black`, `ESLint`).
    *   Execute backend test suites (`pytest`) and frontend test runs (`npm run test`).
    *   Build Docker containers and push to container registries.

### 3.4 Strict Google OAuth Callback Safeguards
*   Configure Google Consent Screen parameters to strictly restrict scopes.
*   Setup CORS origins, redirect URI whitelist patterns, and secure cookie storage patterns if passing tokens via HttpOnly cookies instead of query parameters.

---

## 4. Scalability Strategy

### 4.1 Vertical Scalability (FastAPI Concurrency)
*   By utilizing async/await operations natively from API routes down to the PostgreSQL database, the app stays lightweight. A single container can handle thousands of concurrent transactions without saturating OS thread pools.

### 4.2 Horizontal Scalability (Stateless JWT Sessions)
*   The authentication system is completely **stateless**. Since sessions are validated via signature verification of standard JWT tokens rather than stateful backend session tables, the application can be scaled horizontally.
*   Multiple backend service containers can be placed behind a load balancer (e.g., Nginx, AWS ALB) without requiring sticky sessions or centralized cache synchronizations for basic page loads.
