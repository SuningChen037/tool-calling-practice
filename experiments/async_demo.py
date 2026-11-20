import asyncio
import time


async def call_llm(user_id):
    print(f"User {user_id}: start")

    await asyncio.sleep(2)

    print(f"User {user_id}: done")
    return f"Response for user {user_id}"


async def main():
    start = time.perf_counter()

    results = await asyncio.gather(
        call_llm("A"),
        call_llm("B"),
        call_llm("C")
    )

    elapsed = time.perf_counter() - start

    print("Results:", results)
    print(f"Total time: {elapsed:.2f}s")


asyncio.run(main())
