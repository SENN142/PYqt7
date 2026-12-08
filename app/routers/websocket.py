import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.logger import logger
from app.storage import get_task

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/task/{task_id}")
async def websocket_task_status(websocket: WebSocket, task_id: str):
    await websocket.accept()
    logger.info(f"WebSocket client connected for task {task_id}")
    try:
        while True:
            task = await get_task(task_id)
            if not task:
                logger.warning(f"WebSocket requested non-existent task {task_id}")
                await websocket.send_json({"error": "Task not found"})
                break
            await websocket.send_json(task)
            if task["status"] in ("completed", "error"):
                logger.info(f"WebSocket finished streaming for task {task_id}")
                break
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected for task {task_id}")