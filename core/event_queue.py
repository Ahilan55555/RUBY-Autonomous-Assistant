import asyncio


event_queue = asyncio.PriorityQueue()


async def event_worker():
    """Process command events and resolve optional result futures for MIXED requests."""
    try:
        while True:
            priority, event = await event_queue.get()
            completion_future = event.get("_completion_future")
            result = None

            print(f"Processing priority {priority}")
            event_type = event.get("type")

            try:
                if event_type == "command":
                    command = event["command"]
                    handler = event["handler"]
                    args = event.get("args", [])
                    if args:
                        result = handler(command, args)
                    else:
                        result = handler()
                    print(f"[HANDLER RESULT] {result}")

                elif event_type == "fixed_command":
                    command = event["command"]
                    handler = event["handler"]
                    result = handler()
                    print(f"[FIXED HANDLER RESULT] {result}")

                else:
                    result = {
                        "success": False,
                        "status": "failed",
                        "error": f"Unknown event type: {event_type}",
                    }
                    print(f"Unknown event type: {event_type}")

            except Exception as exc:
                result = {
                    "success": False,
                    "status": "failed",
                    "error": f"{type(exc).__name__}: {exc}",
                }
                print(f"Worker Error: {exc}")

            finally:
                if completion_future is not None and not completion_future.done():
                    completion_future.set_result(result)
                event_queue.task_done()

    except asyncio.CancelledError:
        print("\nEvent worker stopped.\n")
