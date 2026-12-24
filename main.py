import asyncio, json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import select, insert
import storage as db
import research
from adapter import validate
from analytics import series, simulate


@asynccontextmanager
async def lifespan(app):
    db.init()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
lock = asyncio.Lock()
clients = set()


@app.middleware("http")
async def local(request, call_next):
    from fastapi.responses import JSONResponse

    if request.method == "POST" and (
        request.headers.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
        or request.headers.get("content-type") != "application/json"
    ):
        return JSONResponse({"detail": "Local JSON requests only"}, 403)
    return await call_next(request)


@app.websocket("/ws")
async def ws(socket: WebSocket):
    await socket.accept()
    clients.add(socket)
    try:
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(socket)


@app.get("/api/export")
async def export():
    async with lock:
        return db.read()


@app.get("/api/data")
async def data():
    async with lock:
        d = db.read()
        with db.engine.connect() as c:
            logs = list(
                c.scalars(
                    select(db.logs.c.payload).order_by(db.logs.c.id.desc()).limit(10)
                )
            )
        return dict(
            mode=d["mode"],
            generated=d["generated_at"],
            sources=d["sources"],
            rows=list(series(d)),
            logs=logs,
            database=db.engine.dialect.name,
        )


async def request_body(request: Request):
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 8 * 1024 * 1024:
            raise HTTPException(413, "Maximum file size is 8 MiB")
    return bytes(raw)


@app.api_route("/api/research", methods=["GET", "POST"])
async def prices(request: Request):
    # POST is a transient preview. Research aggregates never enter the archive.
    try:
        if request.method == "POST":
            raw = await request_body(request)
        else:
            with research.SNAPSHOT.open("rb") as stream:
                raw = stream.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise HTTPException(413, "Maximum file size is 8 MiB")
        return await asyncio.to_thread(research.summarize, raw)
    except OSError:
        raise HTTPException(404, "Local research_data.json unavailable")
    except (ValueError, OverflowError, RecursionError) as exc:
        raise HTTPException(422, str(exc)[:200])


@app.post("/api/import")
async def upload(request: Request):
    raw = await request_body(request)
    try:
        d = validate(json.loads(raw))
        json.dumps(d, allow_nan=False).encode()
    except (ValueError, OverflowError, RecursionError) as e:
        raise HTTPException(422, str(e)[:200])
    async with lock:
        db.save(d)
    await asyncio.gather(
        *(s.send_text("refresh") for s in list(clients)), return_exceptions=True
    )
    return {"items": len(d["items"])}


class Run(BaseModel):
    item: str
    group: list[str]
    capital: float = Field(gt=0, le=1e9)
    fee: float = Field(ge=0, lt=100)
    delay: int = Field(ge=1, le=1000)
    strategy: Literal["hold", "trend"]


@app.post("/api/run")
async def run(r: Run):
    async with lock:
        d = db.read()
        row = next(
            (x for x in series(d) if x["id"] == r.item and list(x["group"]) == r.group),
            None,
        )
        if not row or len(row["bars"]) <= r.delay:
            raise HTTPException(422, "Choose a series longer than the delay")
        result = simulate(row["bars"], r.capital, r.fee / 100, r.delay, r.strategy)
        with db.engine.begin() as c:
            pid = c.execute(
                insert(db.portfolios).values(
                    payload=dict(
                        r.model_dump(), generated=d["generated_at"], mode=d["mode"]
                    )
                )
            ).inserted_primary_key[0]
            for o in result["orders"]:
                c.execute(
                    insert(db.transactions).values(payload=dict(o, portfolio=pid))
                )
            c.execute(insert(db.results).values(payload=dict(result, portfolio=pid)))
        return result


app.mount("/", StaticFiles(directory="dist", html=True, check_dir=False))
