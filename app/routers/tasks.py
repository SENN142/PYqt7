import asyncio
import time
from typing import Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.logger import logger
from app.storage import create_task, get_task
from app.tasks import sync_cpu_bound, task_queue

router = APIRouter()

notify_router = APIRouter(prefix="/notify", tags=["notifications"])
tasks_router = APIRouter(prefix="/tasks", tags=["long tasks"])


class ProcessRequest(BaseModel):
    name: str = "unknown"
    callback_url: Optional[str] = None


def send_email(email: str, message: str):
    time.sleep(2)
    logger.info(f"Email sent to {email}: {message}")


@notify_router.post("/email")
async def notify_email(email: str, message: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_email, email, message)
    return {"status": "email will be sent in background"}


@tasks_router.post("/process")
async def start_processing(request: ProcessRequest):
    task_id = await create_task()
    await task_queue.put((task_id, {"name": request.name}, request.callback_url))
    logger.info(f"Task {task_id} enqueued (queue_size={task_queue.qsize()})")
    return {"task_id": task_id, "queue_size": task_queue.qsize()}


@tasks_router.post("/webhook-test")
async def webhook_receiver(payload: dict):
    logger.info(f"Webhook received: {payload}")
    return {"received": True}


@tasks_router.get("/{task_id}")
async def get_task_status(task_id: str):
    task = await get_task(task_id)
    if not task:
        logger.warning(f"Task {task_id} not found")
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@tasks_router.post("/compute")
async def compute_sync(data: dict):
    result = await asyncio.to_thread(sync_cpu_bound, data)
    return result


router.include_router(notify_router)
router.include_router(tasks_router)