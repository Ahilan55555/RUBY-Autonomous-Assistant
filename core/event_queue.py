import asyncio


event_queue = asyncio.PriorityQueue()


async def event_worker():

    try:

        while True:

            priority, event = await event_queue.get()

            print(
                f"Processing priority {priority}"
            )

            event_type = event["type"]

            try:

                if event_type == "command":

                    command = event["command"]

                    handler = event["handler"]

                    args = event["args"]

                    if args:
                        result = handler(
                            command,
                            args
                        )
                    else:
                        result = handler()

                    print(
                        f"[HANDLER RESULT] {result}"
                    )

                elif event_type == "fixed_command":

                    command = event["command"]

                    handler = event["handler"]

                    result = handler()

                    print(
                        f"[FIXED HANDLER RESULT] {result}"
                    )

                else:

                    print(
                        f"Unknown event type: "
                        f"{event_type}"
                    )

            except Exception as e:

                print(
                    f"Worker Error: {e}"
                )

            finally:

                event_queue.task_done()

    except asyncio.CancelledError:

        print(
            "\nEvent worker stopped.\n"
        )