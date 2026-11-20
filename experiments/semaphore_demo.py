
import asyncio
import time

semaphore = asyncio.Semaphore(2)


async def fake_llm_call(user_id):
    async with semaphore:
        print(f"User {user_id}: started")
        await asyncio.sleep(2)
        print(f"User {user_id}: finished")


async def main():
    start = time.perf_counter()

    await asyncio.gather(
        *(fake_llm_call(i) for i in range(1, 7))
    )

    print(
        f"Total time: {time.perf_counter() - start:.2f}s"
    )


asyncio.run(main())