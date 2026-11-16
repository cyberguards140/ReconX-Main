import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from reconx.core.jobs.queue import job_queue

logger = logging.getLogger("reconx.api.websocket")

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Manages active WebSocket connections and multiplexes scan and job events."""

    def __init__(self):
        self._general_connections: set[WebSocket] = set()
        self._scan_connections: dict[str, set[WebSocket]] = {}
        self._job_connections: dict[str, set[WebSocket]] = {}

        # Subscribe to job queue events
        job_queue.subscribe(self.handle_queue_event)

    async def connect_general(self, websocket: WebSocket):
        from starlette.websockets import WebSocketState

        if websocket.client_state == WebSocketState.CONNECTING:
            await websocket.accept()
        self._general_connections.add(websocket)
        logger.debug("General WebSocket client connected")

    def disconnect_general(self, websocket: WebSocket):
        self._general_connections.discard(websocket)
        logger.debug("General WebSocket client disconnected")

    async def connect_scan(self, scan_id: str, websocket: WebSocket):
        from starlette.websockets import WebSocketState

        if websocket.client_state == WebSocketState.CONNECTING:
            await websocket.accept()
        if scan_id not in self._scan_connections:
            self._scan_connections[scan_id] = set()
        self._scan_connections[scan_id].add(websocket)
        logger.debug(f"Client subscribed to scan {scan_id}")

    def disconnect_scan(self, scan_id: str, websocket: WebSocket):
        if scan_id in self._scan_connections:
            self._scan_connections[scan_id].discard(websocket)
            if not self._scan_connections[scan_id]:
                del self._scan_connections[scan_id]

    async def connect_job(self, job_id: str, websocket: WebSocket):
        from starlette.websockets import WebSocketState

        if websocket.client_state == WebSocketState.CONNECTING:
            await websocket.accept()
        if job_id not in self._job_connections:
            self._job_connections[job_id] = set()
        self._job_connections[job_id].add(websocket)
        logger.debug(f"Client subscribed to job {job_id}")

    def disconnect_job(self, job_id: str, websocket: WebSocket):
        if job_id in self._job_connections:
            self._job_connections[job_id].discard(websocket)
            if not self._job_connections[job_id]:
                del self._job_connections[job_id]

    async def broadcast_to_tenant(self, tenant_id: str, message: str):
        """Compatibility helper for SaaS logger."""
        await self.broadcast(
            {"event": "tenant.message", "data": {"tenant": tenant_id, "message": message}}
        )

    async def broadcast(self, payload: dict):
        """Broadcast event to all general connections."""
        msg = json.dumps(payload)
        dead = []
        for ws in list(self._general_connections):
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_general(ws)

    async def broadcast_scan(self, scan_id: str, payload: dict):
        """Send message to clients watching a specific scan."""
        msg = json.dumps(payload)
        with_lock_clients = set(self._scan_connections.get(scan_id, set()))
        dead = []
        for ws in with_lock_clients:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_scan(scan_id, ws)

    async def broadcast_job(self, job_id: str, payload: dict):
        """Send message to clients watching a specific job."""
        msg = json.dumps(payload)
        with_lock_clients = set(self._job_connections.get(job_id, set()))
        dead = []
        for ws in with_lock_clients:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_job(job_id, ws)

    async def handle_queue_event(self, event_type: str, data: dict):
        """Route internal queue/worker events to WebSocket connections."""
        payload = {"event": event_type, "data": data}
        # Always broadcast to general channel
        await self.broadcast(payload)

        # Route by scan_id if present
        scan_id = data.get("scan_id")
        if scan_id:
            await self.broadcast_scan(scan_id, payload)

        # Route by job_id if present
        job_id = data.get("job_id")
        if job_id:
            await self.broadcast_job(job_id, payload)


# Global connection manager & streamer instance
streamer = ConnectionManager()
ws_manager = streamer


async def authenticate_and_authorize_ws(
    websocket: WebSocket,
    scan_id: str | None = None,
    job_id: str | None = None,
) -> dict | None:
    """Authenticate and authorize WebSocket connections, closing with WS_1008_POLICY_VIOLATION on failure."""
    from sqlalchemy import select
    from starlette import status

    from reconx.core.auth.jwt_manager import verify_token
    from reconx.core.database.models import Job, Project, Scan
    from reconx.core.database.session import async_session_factory

    # Accept connection first to cleanly send 1008 close frame if authorization fails
    await websocket.accept()

    token = websocket.query_params.get("token")
    if not token:
        auth_header = websocket.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()

    # Support in-band first-frame WebSocket authentication to avoid URL query string leakage
    if not token:
        try:
            import asyncio
            raw_msg = await asyncio.wait_for(websocket.receive_text(), timeout=3.0)
            data = json.loads(raw_msg)
            if isinstance(data, dict) and (data.get("type") in ("auth", "authenticate") or data.get("action") == "auth"):
                token = data.get("token")
        except Exception:
            token = None

    if not token:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token"
        )
        return None

    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
    except Exception:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION, reason="Invalid or expired token"
        )
        return None

    if not user_id:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION, reason="Missing user identifier in token"
        )
        return None

    from reconx.core.database.models import User

    async with async_session_factory() as session:
        user = await session.scalar(select(User).where(User.id == user_id))
        if not user or not user.is_active:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="User not found or account inactive"
            )
            return None
        role = user.role.value if hasattr(user.role, "value") else str(user.role)

        # Admin role has full cross-tenant read capability
        if role == "admin":
            return payload

        # Enforce scan ownership
        if scan_id:
            scan = await session.scalar(select(Scan).where(Scan.id == scan_id))
            if not scan:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="Scan not found or access denied"
                )
                return None
            project = await session.scalar(select(Project).where(Project.id == scan.project_id))
            if not project or project.owner_id != user_id:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="Access denied to scan stream"
                )
                return None

        # Enforce job ownership
        if job_id:
            job = await session.scalar(select(Job).where(Job.id == job_id))
            if not job:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="Job not found or access denied"
                )
                return None
            scan = await session.scalar(select(Scan).where(Scan.id == job.scan_id))
            if not scan:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="Scan not found or access denied"
                )
                return None
            project = await session.scalar(select(Project).where(Project.id == scan.project_id))
            if not project or project.owner_id != user_id:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="Access denied to job stream"
                )
                return None

    return payload


@router.websocket("/ws")
@router.websocket("/ws/events")
@router.websocket("/ws/live")
@router.websocket("/api/v1/ws/live")
@router.websocket("/api/v1/ws/events")
@router.websocket("/api/ws/live")
@router.websocket("/api/ws/events")
async def websocket_general_endpoint(websocket: WebSocket):
    auth_data = await authenticate_and_authorize_ws(websocket)
    if not auth_data:
        return
    await ws_manager.connect_general(websocket)
    try:
        while True:
            # Keepalive listener
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_general(websocket)


@router.websocket("/ws/scans/{scan_id}")
@router.websocket("/api/v1/ws/scans/{scan_id}")
async def websocket_scan_endpoint(websocket: WebSocket, scan_id: str):
    auth_data = await authenticate_and_authorize_ws(websocket, scan_id=scan_id)
    if not auth_data:
        return
    await ws_manager.connect_scan(scan_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_scan(scan_id, websocket)


@router.websocket("/ws/jobs/{job_id}")
@router.websocket("/api/v1/ws/jobs/{job_id}")
async def websocket_job_endpoint(websocket: WebSocket, job_id: str):
    auth_data = await authenticate_and_authorize_ws(websocket, job_id=job_id)
    if not auth_data:
        return
    await ws_manager.connect_job(job_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_job(job_id, websocket)
