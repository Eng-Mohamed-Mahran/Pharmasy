"""FastAPI application entrypoint.

    uvicorn app.main:app --reload --port 8000
"""
import asyncio

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import core, routers, security, services

app = FastAPI(title="منظومة ربط الصيدليات ومخازن الأدوية", version="2.0.0",
              description="Pharmacy network API — FastAPI + PostgreSQL/PostGIS + JWT + WebSockets")

app.add_middleware(
    CORSMiddleware,
    allow_origins=core.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routers.api)


@app.get("/")
def root():
    return {"service": "pharmacy-network-api", "docs": "/docs", "health": "/api/health"}


@app.websocket("/ws/prescriptions/{code}")
async def prescription_socket(websocket: WebSocket, code: str, token: str = Query(default="")):
    """Live prescription status. The browser opens one socket per prescription page;
    every dispense broadcasts the new quantities to all connected pharmacists."""
    db = core.SessionLocal()
    try:
        user = security.user_from_ws_token(token, db)
        if not user:
            await websocket.close(code=4401)
            return
        presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
        if not presc:
            await websocket.close(code=4404)
            return
        await websocket.accept()
        await services.hub.join(code, websocket)
        await websocket.send_json({"type": "hello", **services.prescription_status_payload(presc)})
        while True:
            # keep-alive: the client may send pings; we also push a heartbeat every 25s
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=25)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    finally:
        services.hub.leave(code, websocket)
        db.close()
