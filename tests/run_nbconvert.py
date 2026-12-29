"""
Run nbconvert, checking for the kernel's reply once a second.

When a cell shows a slider, nbclient sends a widget message to the kernel on
the same socket on which it waits for the reply. If the reply arrives just
before that send, the send uses up the "message arrived" signal: nbclient then
sleeps with the reply already there, until the time limit of the cell. Because
it finds the reply at the time limit, the notebook passes, only 1,000 s late.

Waiting in short steps looks at the socket again at every step.
The time limit of a cell stays the same.

usage: python run_nbconvert.py (nbconvert arguments)
"""
import functools
import time
from queue import Empty

RECHECK_SEC = 1.0


def recheck(get_msg, step=RECHECK_SEC):
    """
    Wrap get_msg() to wait in steps of at most `step` seconds
    """
    @functools.wraps(get_msg)
    async def wrapper(self, timeout=None):
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            if deadline is None:
                remaining = step
            else:
                remaining = min(step, max(0, deadline - time.monotonic()))
            try:
                return await get_msg(self, timeout=remaining)
            except Empty:
                if deadline is not None and time.monotonic() >= deadline:
                    raise

    return wrapper


def main():
    from jupyter_client.asynchronous import AsyncKernelClient
    from nbconvert.nbconvertapp import main as nbconvert_main

    # The name of this class differs between versions of jupyter_client
    channel_class = AsyncKernelClient().shell_channel_class
    channel_class.get_msg = recheck(channel_class.get_msg)
    nbconvert_main()


if "__main__" == __name__:
    main()
