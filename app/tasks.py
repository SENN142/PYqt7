import asyncio
import time
import httpx
from app.logger import logger
from app.storage import update_task

task_queue: asyncio.Queue = asyncio.Queue()


async def send_callback(callback_url: str, payload: dict, retries: int = 3, delay: float = 2.0):
    async with httpx.AsyncClient(timeout=5.0) as client:
        for attempt in range(1, retries + 1):
            try:
                response = await client.post(callback_url, json=payload)
                response.raise_for_status()
                logger.info(f"Callback sent to {callback_url} (attempt {attempt}/{retries})")
                return
            except Exception as e:
                logger.warning(f"Callback attempt {attempt}/{retries} failed for {callback_url}: {e}")
                if attempt < retries:
                    await asyncio.sleep(delay)
        logger.error(f"All {retries} callback attempts failed for {callback_url}")


async def long_running_task(task_id: str, input_data: dict, callback_url: str | None = None):
    logger.info(f"Starting long_running_task for {task_id} with data={input_data}")
    try:
        total_steps = 10
        for step in range(1, total_steps + 1):
            await asyncio.sleep(1)
            await update_task(task_id, "running", {"progress": step, "total": total_steps})

        result = {"output": f"Processed {input_data.get('name', 'unknown')}"}
        await update_task(task_id, "completed", result)
        logger.info(f"Task {task_id} completed successfully")

        if callback_url:
            await send_callback(callback_url, {"task_id": task_id, "status": "completed", "result": result})
    except Exception as e:
        error_data = {"error": str(e)}
        await update_task(task_id, "error", error_data)
        logger.error(f"Task {task_id} failed: {e}", exc_info=True)
        if callback_url:
            await send_callback(callback_url, {"task_id": task_id, "status": "error", "result": error_data})


async def task_worker():
    logger.info("Background task worker started")
    while True:
        task_id, input_data, callback_url = await task_queue.get()
        try:
            await long_running_task(task_id, input_data, callback_url)
        finally:
            task_queue.task_done()


def sync_cpu_bound(data: dict) -> dict:
    logger.info(f"Running sync_cpu_bound with data={data}")
    time.sleep(3)
    return {"computed": data.get("value", 0) * 2}