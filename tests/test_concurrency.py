import asyncio
import time

import pytest

from concurrency import (
    AgentBusyError,
    AgentConcurrencyLimiter
)


@pytest.mark.asyncio
async def test_concurrency_limit():
    limiter = AgentConcurrencyLimiter(
        max_concurrent=2,
        acquire_timeout=1.0
    )

    def fake_chat(session_id, message):
        time.sleep(0.1)
        return {"status": "completed"}

    start = time.perf_counter()

    results = await asyncio.gather(
        *(
            limiter.execute(fake_chat, str(i), "hello")
            for i in range(4)
        )
    )

    elapsed = time.perf_counter() - start

    assert len(results) == 4
    assert elapsed >= 0.2

@pytest.mark.asyncio
async def test_acquire_timeout():
    limiter = AgentConcurrencyLimiter(
        max_concurrent=1,
        acquire_timeout=0.05
    )

    def slow_chat(session_id, message):
        time.sleep(0.2)
        return {"status": "completed"}

    first_task = asyncio.create_task(
        limiter.execute(slow_chat, "A", "hello")
    )

    await asyncio.sleep(0.02)

    with pytest.raises(AgentBusyError):
        await limiter.execute(
            slow_chat,
            "B",
            "hello"
        )

    await first_task