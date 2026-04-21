"""WebSocket endpoints for real-time streaming."""
import asyncio
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.streaming import stream_manager
from app.core.security import verify_token
from app.db.session import get_db
from app.db.redis import get_redis
from redis.asyncio import Redis

router = APIRouter()


async def get_user_from_token(token: str, db: AsyncSession) -> Optional[dict]:
    """
    Verify JWT token and get user info.
    
    Args:
        token: JWT token
        db: Database session
        
    Returns:
        User info dict or None
    """
    payload = verify_token(token)
    if not payload:
        return None
    
    user_id = payload.get("sub")
    if not user_id:
        return None
    
    from sqlalchemy import select
    from app.models.db.user import User
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        return None
    
    return {
        "id": str(user.id),
        "workspace_id": str(user.workspace_id)
    }


@router.websocket("/ws/runs/{run_id}")
async def websocket_run_stream(
    websocket: WebSocket,
    run_id: UUID,
    token: str = Query(..., description="JWT token for authentication")
):
    """
    WebSocket endpoint for streaming run events.
    
    Args:
        websocket: WebSocket connection
        run_id: Run identifier
        token: JWT authentication token
    """
    from app.db.session import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        user_info = await get_user_from_token(token, db)
        
        if not user_info:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        
        from sqlalchemy import select
        from app.models.db.agent_run import AgentRun
        
        result = await db.execute(
            select(AgentRun).where(
                AgentRun.id == run_id,
                AgentRun.workspace_id == user_info["workspace_id"]
            )
        )
        run = result.scalar_one_or_none()
        
        if not run:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    
    await stream_manager.connect(str(run_id), websocket)
    
    try:
        await websocket.send_json({
            "type": "connected",
            "run_id": str(run_id),
            "message": "Connected to run stream"
        })
        
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
            
    except WebSocketDisconnect:
        await stream_manager.disconnect(str(run_id), websocket)
    except Exception as e:
        print(f"[WebSocket] Error: {e}")
        await stream_manager.disconnect(str(run_id), websocket)


@router.websocket("/ws/approvals/{workspace_id}")
async def websocket_approval_stream(
    websocket: WebSocket,
    workspace_id: UUID,
    token: str = Query(..., description="JWT token for authentication")
):
    """
    WebSocket endpoint for approval notifications.
    
    Args:
        websocket: WebSocket connection
        workspace_id: Workspace identifier
        token: JWT authentication token
    """
    from app.db.session import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        user_info = await get_user_from_token(token, db)
        
        if not user_info:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        
        if user_info["workspace_id"] != str(workspace_id):
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    
    approval_channel = f"approvals:{workspace_id}"
    await stream_manager.connect(approval_channel, websocket)
    
    try:
        await websocket.send_json({
            "type": "connected",
            "workspace_id": str(workspace_id),
            "message": "Connected to approval stream"
        })
        
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                
                if data.get("type") == "approval_response":
                    print(f"[WebSocket] Approval response: {data}")
                    
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
            
    except WebSocketDisconnect:
        await stream_manager.disconnect(approval_channel, websocket)
    except Exception as e:
        print(f"[WebSocket] Error: {e}")
        await stream_manager.disconnect(approval_channel, websocket)
