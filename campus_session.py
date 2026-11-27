"""Short-lived, in-memory Chrome sessions for queries from one local tab."""
import asyncio
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from playwright.async_api import async_playwright


class TabSession:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.report_scope = uuid4().hex
        self.state = None
        self.expiry = None

    def signed_in_again(self):
        self.state = None
        self.report_scope = uuid4().hex


_sessions = {}


@asynccontextmanager
async def query_browser(key, service_host, fresh=False):
    if key and UUID(key).version != 4:
        raise ValueError("Invalid session key")
    session = _sessions.setdefault(key, TabSession()) if key else TabSession()
    async with session.lock:
        if session.expiry:
            session.expiry.cancel()
        if fresh:
            session.signed_in_again()
        previous_scope = session.report_scope
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(channel="chrome", headless=False)
                try:
                    context = await browser.new_context(storage_state=session.state)
                    yield context, session
                    if key:
                        state = await context.storage_state()
                        if session.report_scope != previous_scope:
                            # A person may choose a different account on the official form.
                            # Drop the previous account's other service, keeping the school's SSO cookies.
                            other = "card.tsinghua.edu.cn" if service_host == "seat.lib.tsinghua.edu.cn" else "seat.lib.tsinghua.edu.cn"
                            state["cookies"] = [c for c in state["cookies"] if c["domain"].lstrip(".") != other]
                            state["origins"] = [o for o in state["origins"] if o["origin"] != f"https://{other}"]
                        session.state = state
                finally:
                    await browser.close()
        finally:
            if key:
                session.expiry = asyncio.get_running_loop().call_later(1800, _sessions.pop, key, None)
