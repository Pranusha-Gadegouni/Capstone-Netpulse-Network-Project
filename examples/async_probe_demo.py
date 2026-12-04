import asyncio
import time

from app.services.probe import simulate_device_probe

SAMPLE_DEVICE_IDS = ("RTR-101", "SW-102", "SRV-103")


async def probe_sequentially() -> list[dict[str, str | bool]]:
    return [await simulate_device_probe(device_id) for device_id in SAMPLE_DEVICE_IDS]


async def probe_concurrently() -> list[dict[str, str | bool]]:
    return list(await asyncio.gather(*(simulate_device_probe(device_id) for device_id in SAMPLE_DEVICE_IDS)))


async def main() -> None:
    for label, run in (("Sequential", probe_sequentially), ("Concurrent", probe_concurrently)):
        started = time.perf_counter()
        results = await run()
        elapsed = time.perf_counter() - started
        print(f"{label} probes ({len(results)} results) in {elapsed:.2f} seconds:")
        for result in results:
            print(f"  {result}")


if __name__ == "__main__":
    asyncio.run(main())