import argparse
import asyncio
import errno
import logging
import socket
import webbrowser

import uvicorn
from playwright.async_api import async_playwright, Error as PlaywrightError

HOST = "127.0.0.1"
PORT = 8000


class BrowserServer(uvicorn.Server):
    async def main_loop(self):
        from desktop import DesktopTab

        url = f"http://{self.config.host}:{self.config.port}/"
        print(f"THU-Days  {url}", flush=True)
        async with async_playwright() as playwright:
            try:
                browser = await playwright.chromium.launch(channel="chrome", headless=False)
            except PlaywrightError:
                logging.warning("无法启动 Chrome，请检查是否已安装 Google Chrome。")
                await asyncio.to_thread(webbrowser.open, url)
                return await super().main_loop()
            async with browser:
                page = await browser.new_page(no_viewport=True)
                tab = DesktopTab(page, url)
                try:
                    await tab.start()
                    await super().main_loop()
                finally:
                    await tab.close()


def local_listener():
    try:
        return socket.create_server((HOST, PORT))
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        return socket.create_server((HOST, 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true", help="在同一 Chrome 标签页中查询、登录和查看报告")
    if parser.parse_args().open:
        with local_listener() as listener:
            config = uvicorn.Config("app:app", host=HOST, port=listener.getsockname()[1])
            BrowserServer(config).run(sockets=[listener])
    else:
        uvicorn.run("app:app", host=HOST, port=PORT, reload=True)
