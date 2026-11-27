"""Short-lived, in-memory Chrome sessions for queries from one local tab."""
import asyncio
from contextlib import asynccontextmanager
from uuid import UUID

from playwright.async_api import async_playwright


class TabSession:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.student = None
        self.state = None
        self.expiry = None


_sessions = {}


@asynccontextmanager
async def query_browser(key, student, fresh=False):
    if key and UUID(key).version != 4:
        raise ValueError("Invalid session key")
    session = _sessions.setdefault(key, TabSession()) if key else TabSession()
    async with session.lock:
        if session.expiry:
            session.expiry.cancel()
        if fresh or session.student != student:
            session.student, session.state = student, None
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(channel="chrome", headless=False)
                try:
                    context = await browser.new_context(storage_state=session.state)
                    yield context
                    if key:
                        session.state = await context.storage_state()
                finally:
                    await browser.close()
        finally:
            if key:
                session.expiry = asyncio.get_running_loop().call_later(1800, _sessions.pop, key, None)
