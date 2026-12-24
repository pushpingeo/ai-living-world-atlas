"""atlas/net.py waits as long as a server's Retry-After says before its one retry, up to 20 s (24 Dec 2026)."""
import asyncio

from aiohttp import web

from atlas import net


def serve(headers):
    calls = {"n": 0}

    async def handler(request):
        if request.path == "/robots.txt":
            return web.Response(status=404)
        calls["n"] += 1
        return web.Response(status=429, headers=headers) if calls["n"] == 1 else web.Response(text="ok")

    return handler, calls


def get_once(headers, monkeypatch):
    waits = []

    async def main():
        handler, calls = serve(headers)
        app = web.Application()
        app.router.add_route("GET", "/{tail:.*}", handler)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        real = asyncio.sleep

        async def sleep(s):
            waits.append(s)
            await real(0)

        monkeypatch.setattr(net.asyncio, "sleep", sleep)
        try:
            async with net.Client() as c:
                r = await c.get(f"http://127.0.0.1:{port}/x")
        finally:
            monkeypatch.setattr(net.asyncio, "sleep", real)
            await runner.cleanup()
        return r, calls["n"]

    r, n = asyncio.run(main())
    return r, n, waits


def test_retry_after_is_honoured(monkeypatch):
    r, n, waits = get_once({"Retry-After": "7"}, monkeypatch)
    assert r.ok and n == 2 and waits == [7]


def test_capped_at_twenty_seconds_and_two_without_the_header(monkeypatch):
    assert get_once({"Retry-After": "600"}, monkeypatch)[2] == [20]
    assert get_once({}, monkeypatch)[2] == [2]
    assert get_once({"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}, monkeypatch)[2] == [2]   # a date: the usual wait
