"""Desktop entry point for the self-contained distribution."""
import argparse
import os
import sys

import uvicorn

from app import app
from run import BrowserServer, HOST


class SmokeTestServer(uvicorn.Server):
    async def main_loop(self):
        from playwright.async_api import async_playwright

        port = self.servers[0].sockets[0].getsockname()[1]
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel="chrome", headless=True)
            try:
                page = await browser.new_page()
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
                for path, title in [
                    ("/", "食堂消费统计"),
                    ("/?module=library", "图书馆预约统计"),
                    ("/report/example", "食堂消费账本"),
                    ("/library/example", "图书馆预约手记"),
                ]:
                    response = await page.goto(f"http://{HOST}:{port}{path}", wait_until="networkidle")
                    if response.status != 200 or title not in await page.title() or errors:
                        raise RuntimeError(f"Failed to render {path}: {errors}")
                print("Chrome and both example reports OK")
            finally:
                await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    # External Chrome and the Playwright driver need the system libraries on Linux.
    if sys.platform == "linux" and getattr(sys, "frozen", False):
        if "LD_LIBRARY_PATH_ORIG" in os.environ:
            os.environ["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH_ORIG"]
        else:
            os.environ.pop("LD_LIBRARY_PATH", None)
    server = SmokeTestServer if args.self_test else BrowserServer
    server(uvicorn.Config(app, host=HOST, port=0, access_log=False)).run()
