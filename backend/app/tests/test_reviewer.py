import pytest
import uuid
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from backend.app.models.request import ApprovalRequest
from backend.app.models.action import ReviewAction
from backend.app.models.user import User

pytestmark = pytest.mark.anyio

async def test_get_reviewer_pending_requests(
    client: httpx.AsyncClient, 
    reviewer_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that a reviewer can fetch requests assigned to them in the PENDING state.
    """
    request_obj = ApprovalRequest(
        title="Assigned to test reviewer",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    response = await client.get("/api/v1/reviewer/requests", headers=reviewer_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["title"] == "Assigned to test reviewer"

async def test_get_reviewer_requests_forbidden_for_requester(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str]
) -> None:
    """
    Tests that a requester is forbidden from loading reviewer pending list.
    """
    response = await client.get("/api/v1/reviewer/requests", headers=requester_headers)
    assert response.status_code == 403

async def test_approve_request_success(
    client: httpx.AsyncClient, 
    reviewer_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that a reviewer can approve a request, updating its state and logging a ReviewAction.
    """
    request_obj = ApprovalRequest(
        title="Approve Target",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {"comments": "Approved. Good to go!"}
    response = await client.post(
        f"/api/v1/reviewer/requests/{request_obj.id}/approve", 
        json=payload, 
        headers=reviewer_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "APPROVED"
    assert data["comments"] == payload["comments"]
    
    # Check DB state
    await db.refresh(request_obj)
    assert request_obj.status == "APPROVED"
    
    # Check ReviewAction creation
    result = await db.execute(select(ReviewAction).filter(ReviewAction.request_id == request_obj.id))
    action: ReviewAction | None = result.scalars().first()
    assert action is not None
    assert action.action == "APPROVED"
    assert action.comments == payload["comments"]

async def test_reject_request_success(
    client: httpx.AsyncClient, 
    reviewer_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that a reviewer can reject a request, updating its state and logging a ReviewAction.
    """
    request_obj = ApprovalRequest(
        title="Reject Target",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {"comments": "Rejected. Please refine description."}
    response = await client.post(
        f"/api/v1/reviewer/requests/{request_obj.id}/reject", 
        json=payload, 
        headers=reviewer_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "REJECTED"
    assert data["comments"] == payload["comments"]
    
    # Check DB state
    await db.refresh(request_obj)
    assert request_obj.status == "REJECTED"

async def test_action_by_requester_forbidden(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that a requester cannot approve or reject a request (403 Forbidden).
    """
    request_obj = ApprovalRequest(
        title="Untouchable Request",
        status="PENDING",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {"comments": "Illegal Approval"}
    response = await client.post(
        f"/api/v1/reviewer/requests/{request_obj.id}/approve", 
        json=payload, 
        headers=requester_headers
    )
    assert response.status_code == 403

async def test_action_non_pending_request_fails(
    client: httpx.AsyncClient, 
    reviewer_headers: dict[str, str], 
    test_requester: User, 
    test_reviewer: User, 
    db: AsyncSession
) -> None:
    """
    Tests that processing an action on a request that is not PENDING fails (400 Bad Request).
    """
    request_obj = ApprovalRequest(
        title="Already Processed",
        status="APPROVED",
        created_by=test_requester.id,
        reviewer_id=test_reviewer.id
    )
    db.add(request_obj)
    await db.commit()

    payload = {"comments": "Attempting action again"}
    response = await client.post(
        f"/api/v1/reviewer/requests/{request_obj.id}/approve", 
        json=payload, 
        headers=reviewer_headers
    )
    assert response.status_code == 400
    assert "This request has already been processed" in response.json()["detail"]
