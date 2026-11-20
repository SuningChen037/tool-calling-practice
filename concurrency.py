import asyncio

from starlette.concurrency import run_in_threadpool


class AgentBusyError(Exception):
    pass


class AgentConcurrencyLimiter:
    def __init__(
        self,
        max_concurrent: int = 3,
        acquire_timeout: float = 2.0
    ):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.acquire_timeout = acquire_timeout

    async def execute(self, chat_service, session_id, message):
        try:
            await asyncio.wait_for(
                self.semaphore.acquire(),
                timeout=self.acquire_timeout
            )
        except TimeoutError:
            raise AgentBusyError(
                "Agent capacity unavailable"
            )

        try:
            return await run_in_threadpool(
                chat_service,
                session_id,
                message
            )
        finally:
            self.semaphore.release()
