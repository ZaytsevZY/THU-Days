import argparse
import webbrowser
from threading import Thread

import uvicorn

HOST = "127.0.0.1"
PORT = 8000


class BrowserServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started:
            url = f"http://{self.config.host}:{self.config.port}/"
            Thread(target=webbrowser.open, args=(url,), daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true", help="启动后在默认浏览器打开首页")
    if parser.parse_args().open:
        BrowserServer(uvicorn.Config("app:app", host=HOST, port=PORT)).run()
    else:
        uvicorn.run("app:app", host=HOST, port=PORT, reload=True)
