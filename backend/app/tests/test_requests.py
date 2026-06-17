import pytest
import uuid
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.request import ApprovalRequest
from backend.app.models.user import User

pytestmark = pytest.mark.anyio

async def test_create_request_success(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_reviewer: User
) -> None:
    """
    Tests that a requester can successfully create a new pending approval request.
    """
    payload = {
        "title": "New Laptop Request",
        "description": "Need a MacBook Pro for development",
        "priority": "HIGH",
        "reviewer_id": str(test_reviewer.id)
    }
    response = await client.post("/api/v1/requests", json=payload, headers=requester_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == payload["title"]
    assert data["status"] == "PENDING"
    assert data["reviewer_id"] == str(test_reviewer.id)

async def test_create_request_reviewer_forbidden(
    client: httpx.AsyncClient, 
    reviewer_headers: dict[str, str], 
    test_reviewer: User
) -> None:
    """
    Tests that a reviewer is forbidden from creating a request (403 Forbidden).
    """
    payload = {
        "title": "Invalid Request",
        "description": "Reviewer trying to create request",
        "priority": "LOW",
        "reviewer_id": str(test_reviewer.id)
    }
    response = await client.post("/api/v1/requests", json=payload, headers=reviewer_headers)
    assert response.status_code == 403

async def test_get_my_requests(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests retrieving all requests created by the current requester.
    """
    request_obj = ApprovalRequest(
        title="Test request list",
        description="description",
        priority="MEDIUM",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    response = await client.get("/api/v1/requests", headers=requester_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["title"] == "Test request list"

async def test_update_request_success(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests updating a request while it is still in the PENDING state.
    """
    request_obj = ApprovalRequest(
        title="Initial Title",
        description="Initial Description",
        priority="LOW",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {
        "title": "Updated Title",
        "priority": "HIGH"
    }
    response = await client.put(f"/api/v1/requests/{request_obj.id}", json=payload, headers=requester_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["priority"] == "HIGH"

async def test_update_request_non_pending_fails(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that updating a request in a non-PENDING state (e.g., APPROVED) returns 400.
    """
    request_obj = ApprovalRequest(
        title="Completed Task",
        status="APPROVED",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {
        "title": "Hack Attempt"
    }
    response = await client.put(f"/api/v1/requests/{request_obj.id}", json=payload, headers=requester_headers)
    assert response.status_code == 400
    assert "Only pending requests can be modified" in response.json()["detail"]

async def test_delete_request_success(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests deleting a PENDING request.
    """
    request_obj = ApprovalRequest(
        title="To Be Deleted",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    response = await client.delete(f"/api/v1/requests/{request_obj.id}", headers=requester_headers)
    assert response.status_code == 204

async def test_delete_request_non_pending_fails(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that deleting a request in a non-PENDING state (e.g., REJECTED) returns 400.
    """
    request_obj = ApprovalRequest(
        title="Rejected request",
        status="REJECTED",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    response = await client.delete(f"/api/v1/requests/{request_obj.id}", headers=requester_headers)
    assert response.status_code == 400
    assert "Only pending requests can be deleted" in response.json()["detail"]
