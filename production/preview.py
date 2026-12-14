from aiohttp import web
from pathlib import Path

app = web.Application()
site = Path(__file__).resolve().parents[1] / "app"


async def index(request):
    return web.FileResponse(site / "index.html")


app.router.add_get("/", index)
app.router.add_static("/", site)
web.run_app(app, host="127.0.0.1", port=4513)
