"""Keep the local form, official SSO and report in one isolated Chrome tab."""
import asyncio
import logging
from uuid import uuid4

from playwright.async_api import Error as PlaywrightError

from app import CAMPUS_CARD_ORIGIN as CARD, CAMPUS_LOGIN_ORIGIN as SSO, query_report
from library_seats import ORIGIN as LIBRARY


class DesktopTab:
    def __init__(self, page, home):
        self.page = page
        self.home = home
        self.key = None
        self.report_scope = uuid4().hex
        self.active = None
        self.expiry = None
        self.returning = False

    def signed_in_again(self):
        self.report_scope = uuid4().hex

    async def start(self):
        await self.page.expose_binding("thuDaysQuery", self.submit)
        self.page.on("framenavigated", self.on_navigation)
        await self.page.goto(self.home)

    def on_navigation(self, frame):
        # Going back to the form cancels the wait for SSO, so a retry can start immediately.
        if (frame == self.page.main_frame and frame.url.startswith(self.home)
                and not self.returning and self.active and not self.active.done()):
            self.active.cancel()
            self.schedule_expiry()

    def submit(self, source, service, start, end, key):
        # Bindings survive navigation. Only accept calls from our top-level local form.
        frame = source["frame"]
        if (frame != self.page.main_frame or frame.url.partition("?")[0] != self.home
                or service not in ("library", "dining") or not all(isinstance(v, str) for v in (start, end, key))
                or (self.active and not self.active.done())):
            return False
        self.active = asyncio.create_task(self.query(service == "library", start, end, key))
        return True

    async def clear_sites(self, origins):
        # Only the dedicated browser context is touched, never the user's Chrome profile.
        cdp = await self.page.context.new_cdp_session(self.page)
        try:
            for origin in origins:
                await cdp.send("Storage.clearDataForOrigin", {"origin": origin, "storageTypes": "all"})
        finally:
            await cdp.detach()

    async def reset(self):
        self.key = None
        self.signed_in_again()
        if not self.page.is_closed():
            await self.page.context.clear_cookies()
            await self.clear_sites([CARD, LIBRARY, SSO])

    async def query(self, library, start, end, key):
        if self.expiry:
            self.expiry.cancel()
        try:
            if self.key and self.key != key:
                await self.reset()
            self.key = key
            previous = self.report_scope
            result = await query_report(library, start, end, key, desktop=self)
            if self.report_scope != previous:
                await self.clear_sites([CARD if library else LIBRARY])
        except Exception:
            result = {"success": False, "error": "查询未完成，请重试。"}
        if self.page.is_closed():
            return
        self.schedule_expiry()
        target = self.home + ("?module=library" if library else "")
        try:
            self.returning = True
            await self.page.goto(target, wait_until="domcontentloaded")
            await self.page.evaluate(
                """({target, result}) => {
                    if (location.href === target) finishQuery(result);
                }""", {"target": target, "result": result})
        except PlaywrightError:
            if not self.page.is_closed():
                logging.warning("未能显示报告，请返回本机首页重试。")
        finally:
            self.returning = False

    def schedule_expiry(self):
        if self.expiry:
            self.expiry.cancel()
        self.expiry = asyncio.get_running_loop().call_later(1800, self.expire)

    def expire(self):
        self.active = asyncio.create_task(self.reset())

    async def close(self):
        if self.expiry:
            self.expiry.cancel()
        if self.active and not self.active.done():
            self.active.cancel()
            await asyncio.gather(self.active, return_exceptions=True)
