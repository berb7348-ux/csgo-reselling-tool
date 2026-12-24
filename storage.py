import os
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    String,
    JSON,
    Integer,
    select,
    delete,
    insert,
)
from dotenv import load_dotenv
from demo import demo
from adapter import validate

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///skinlab.db"))
metadata = MetaData()


def table(name):
    return Table(
        name,
        metadata,
        Column("id", Integer, primary_key=True),
        Column("payload", JSON, nullable=False),
    )


settings = table("application_settings")
items = table("items")
sources = table("data_sources")
collections = table("collections")
observations = table("market_observations")
prices = table("historical_prices")
sentiment = table("sentiment_observations")
events = table("economic_events")
portfolios = table("simulation_portfolios")
transactions = table("simulated_transactions")
results = table("backtest_results")
logs = table("logs")


def save(data):
    with engine.begin() as c:
        for t in [settings, items, sources, collections, observations, prices]:
            c.execute(delete(t))

        def write(t, rows):
            if rows:
                c.execute(insert(t), [dict(payload=r) for r in rows])

        write(
            settings, [{k: v for k, v in data.items() if k not in ("items", "sources")}]
        )
        write(sources, data["sources"])
        write(
            collections,
            sorted({i["collection"] for i in data["items"] if i.get("collection")}),
        )
        write(
            items,
            [
                {k: v for k, v in i.items() if k != "observations"}
                for i in data["items"]
            ],
        )
        for i in data["items"]:
            write(observations, [dict(item=i["id"], row=o) for o in i["observations"]])
            write(
                prices,
                [
                    dict(
                        item=i["id"],
                        **{
                            k: o[k]
                            for k in (
                                "timestamp",
                                "price_usd",
                                "source_id",
                                "venue",
                                "price_type",
                            )
                        },
                    )
                    for o in i["observations"]
                ],
            )
        write(
            logs,
            [
                dict(
                    action="Loaded " + data["mode"],
                    generated=data["generated_at"],
                    items=len(data["items"]),
                )
            ],
        )


def read():
    with engine.begin() as c:

        def rows(t):
            return list(c.scalars(select(t.c.payload).order_by(t.c.id)))

        index = {i["id"]: dict(i, observations=[]) for i in rows(items)}
        for entry in rows(observations):
            index[entry["item"]]["observations"].append(entry["row"])
        return dict(
            rows(settings)[0], items=list(index.values()), sources=rows(sources)
        )


def init():
    metadata.create_all(engine)
    with engine.connect() as c:
        empty = c.scalar(select(settings.c.id)) is None
    if empty:
        save(validate(demo()))
