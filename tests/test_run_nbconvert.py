import asyncio
import pathlib
import sys
import time
from queue import Empty

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.absolute()))

import run_nbconvert


class LostSignalChannel:
    """The reply is there, but only a new call to get_msg() can see it"""
    def __init__(self, visible_at_call):
        self.visible_at_call = visible_at_call
        self.timeouts = []

    async def get_msg(self, timeout=None):
        self.timeouts.append(timeout)
        if len(self.timeouts) >= self.visible_at_call:
            return 'reply'
        await asyncio.sleep(timeout)
        raise Empty


@pytest.mark.parametrize("timeout", (1000, None))
def test_recheck__finds_waiting_reply(timeout):
    channel = LostSignalChannel(visible_at_call=3)
    get_msg = run_nbconvert.recheck(LostSignalChannel.get_msg, step=0.01)

    assert 'reply' == asyncio.run(
        asyncio.wait_for(get_msg(channel, timeout=timeout), 10)
    )
    assert [0.01] * 3 == channel.timeouts


def test_recheck__keeps_time_limit():
    channel = LostSignalChannel(visible_at_call=10 ** 9)
    get_msg = run_nbconvert.recheck(LostSignalChannel.get_msg, step=0.02)

    start = time.monotonic()
    with pytest.raises(Empty):
        asyncio.run(asyncio.wait_for(get_msg(channel, timeout=0.1), 10))
    assert 0.1 <= time.monotonic() - start
    assert all(0 <= t <= 0.02 for t in channel.timeouts)
