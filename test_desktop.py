"""Exercise the real Chrome tab against local fixtures. No campus account is used."""
import asyncio
import json
import unittest
from unittest.mock import patch

import uvicorn
from playwright.async_api import async_playwright

from app import app
from desktop import CARD, LIBRARY, SSO, DesktopTab


class DesktopTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error"))
        self.task = asyncio.create_task(self.server.serve())
        self.addAsyncCleanup(self.stop_server)
        while not self.server.started:
            if self.task.done():
                await self.task
                self.fail("Server failed to start")
            await asyncio.sleep(0.01)
        port = self.server.servers[0].sockets[0].getsockname()[1]
        self.home = f"http://127.0.0.1:{port}/"
        pw = await async_playwright().start()
        self.addAsyncCleanup(pw.stop)
        self.browser = await pw.chromium.launch(channel="chrome", args=["--host-resolver-rules=MAP *.tsinghua.edu.cn ~NOTFOUND"])
        self.addAsyncCleanup(self.browser.close)
        self.page = await self.browser.new_page()
        self.page.set_default_timeout(8000)
        self.popups = []
        self.page.context.on("page", lambda page: self.popups.append(page))
        self.tab = DesktopTab(self.page, self.home)
        self.addAsyncCleanup(self.tab.close)
        self.authorized = False
        await self.page.context.route("**/*", self.fixture)
        await self.tab.start()

    async def stop_server(self):
        self.server.should_exit = True
        await self.task

    async def fixture(self, route):
        url = route.request.url
        if url.startswith(self.home):
            return await route.continue_()
        if url.startswith(SSO + "/"):
            target = CARD + "/userselftrade" if "card" in url else LIBRARY + "/user/index/book"
            body = f'<form><input name="username"></form><a href="{target}">Continue</a>'
        elif url in (CARD + "/userselftrade", LIBRARY + "/user/index/book"):
            if not self.authorized:
                service = "card" if url.startswith(CARD) else "library"
                return await route.fulfill(content_type="text/html", body=f'<script>location.replace("{SSO}/{service}")</script>')
            if url.startswith(CARD):
                body = '<script>fetch("/business/querySelfTradeList?idserial=test")</script>'
            else:
                body = """<table><tr><th>预约号</th><th>预约空间</th><th>开始时间</th>
                  <th>结束时间</th><th>当前状态</th></tr><tr><td>1</td><td>西馆-二层:A</td>
                  <td>2026-01-02 09:00:00</td><td>2026-01-02 10:00:00</td><td>已使用</td></tr></table>"""
        else:
            return await route.fulfill(status=204)
        await route.fulfill(content_type="text/html; charset=utf-8", body=body)

    async def login(self, service):
        await self.page.fill('[name="start_date"]', "2026-01-01")
        await self.page.fill('[name="end_date"]', "2026-12-31")
        await self.page.click('[type="submit"]')
        await self.page.wait_for_url(SSO + "/" + service)
        self.authorized = True
        await self.page.click("text=Continue")

    async def test_single_tab_both_reports_and_switch(self):
        records = [{"txdate": "2026-01-02 12:00:00", "mername": "食堂_窗口", "txamt": 1200}]
        with patch("app.fetch_all_records", return_value=records):
            await self.login("card")
            await self.page.wait_for_url(self.home + "report")
        self.assertEqual(await self.page.evaluate("reportSession.read().total"), 1200)
        await self.page.context.add_cookies([{"url": CARD, "name": "mock", "value": "first"}])
        await self.page.click("text=切换账号")
        self.authorized = False
        await self.page.click('a[href="/?module=library"]')
        await self.login("library")
        await self.page.wait_for_url(self.home + "library")
        self.assertEqual(await self.page.evaluate("reportSession.read('library').rows.length"), 1)
        self.assertIsNone(await self.page.evaluate("reportSession.read()"))
        self.assertFalse(await self.page.context.cookies(CARD))
        self.assertFalse(self.popups)

    async def test_card_json_request_from_same_tab(self):
        calls = []

        async def trade(route):
            request = route.request
            calls.append((request.method, request.frame.url, request.post_data_json))
            await route.fulfill(json={"data": "fixture"})

        await self.page.route(CARD + "/business/querySelfTradeList", trade)
        sample = {"txdate": "2026-01-02 12:00:00", "mername": "食堂_窗口", "txamt": 1200}
        content = {"resultData": {"rows": [sample], "total": 1}}
        with patch("app.decrypt_aes_ecb", return_value=json.dumps(content)):
            await self.login("card")
            await self.page.wait_for_url(self.home + "report")
        self.assertEqual(calls, [("POST", CARD + "/userselftrade", {
            "currPage": 1, "pageNumber": 0, "pageSize": 5000, "total": 0, "totalPage": 1,
            "starttime": "2026-01-01", "endtime": "2026-12-31", "idserial": "test", "tradetype": "-1",
        })])
        self.assertEqual(await self.page.evaluate("reportSession.read().total"), 1200)
        self.assertFalse(self.popups)

    async def test_card_error_code(self):
        async def reject(route):
            await route.fulfill(json={"success": False, "message": "CORE70235", "resultData": None})

        await self.page.route(CARD + "/business/querySelfTradeList", reject)
        await self.login("card")
        await self.page.wait_for_selector("#status:text('CORE70235')")
        self.assertNotIn("日期", await self.page.inner_text("#status"))

    async def test_back_cancels_login_and_allows_retry(self):
        await self.page.click('[type="submit"]')
        await self.page.wait_for_url(SSO + "/card")
        await self.page.go_back()
        await self.page.wait_for_url(self.home)
        await self.page.click('[type="submit"]')
        await self.page.wait_for_url(SSO + "/card")
        self.assertFalse(self.popups)

    async def test_manual_tab_uses_local_api(self):
        page = await self.browser.new_page()
        page.set_default_timeout(8000)
        await page.goto(self.home)
        with patch("app.query_report", return_value={"success": False, "error": "test fallback"}) as api:
            await page.click('[type="submit"]')
            await page.wait_for_selector("#status:text('test fallback')")
            api.assert_awaited_once()
        await page.close()

    async def test_error_returns_to_form(self):
        with patch("app.fetch_all_records", side_effect=ValueError()):
            await self.login("card")
            await self.page.wait_for_selector("#status:not(:empty)")
        self.assertEqual(self.page.url, self.home)
        self.assertIn("未能读取", await self.page.inner_text("#status"))
        self.assertTrue(await self.page.is_enabled('[type="submit"]'))
        self.assertFalse(self.popups)


if __name__ == "__main__":
    unittest.main()
