import socketio
import logging

logger = logging.getLogger("sockets")

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False
)

sio_app = socketio.ASGIApp(sio, socketio_path="socket.io")

@sio.event
async def connect(sid, environ):
    logger.info(f"Socket connected: {sid}")

@sio.event
async def join_room(sid, data):
    # data: { userId, role }
    user_id = data.get("userId")
    role = data.get("role")
    if user_id:
        await sio.enter_room(sid, f"user_{user_id}")
        logger.info(f"SID {sid} joined room user_{user_id}")
    if role:
        await sio.enter_room(sid, f"role_{role}")
        logger.info(f"SID {sid} joined room role_{role}")

@sio.event
async def disconnect(sid):
    logger.info(f"Socket disconnected: {sid}")
