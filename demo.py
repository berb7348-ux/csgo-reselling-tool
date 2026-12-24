"""Deterministic fictional series, never sourced from a marketplace."""

from datetime import datetime, timedelta, timezone
import random, json


def demo():
    rng = random.Random(731)

    def stamp(i):
        return (
            datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=i)
        ).isoformat()

    items = []
    for j, name in enumerate(
        [
            "Solar Drift",
            "Carbon Bloom",
            "Tidal Shift",
            "Red Circuit",
            "Moon Dust",
            "Night Signal",
            "Ash Cloud",
            "Copper Wire",
            "Polar Light",
            "Afterglow",
            "Violet Storm",
            "Desert Echo",
        ]
    ):
        p = 8 + j**2
        obs = []
        for i in range(120):
            p *= 1 + rng.gauss(0.001, 0.028)
            obs.append(
                dict(
                    timestamp=stamp(i),
                    price_usd=round(p, 2),
                    volume=rng.randrange(10, 320),
                    source_id="demo",
                )
            )
        items.append(
            dict(
                id=str(j),
                name=name,
                category=["AK-47", "AWP", "M4A1-S", "Glock-18"][j % 4],
                collection=["Orbit", "Delta", "Flux"][j % 3],
                rarity=["Rare", "Epic"][j % 2],
                wear=["FN", "MW", "FT"][j % 3],
                float_value=[0.04, 0.11, 0.25][j % 3],
                observations=obs,
            )
        )
    return dict(
        schema_version="1.0",
        mode="synthetic",
        currency="USD",
        generated_at=stamp(120),
        sources=[
            dict(
                id="demo",
                name="Synthetic generator",
                url="urn:skinlab:demo",
                retrieved_at=stamp(120),
            )
        ],
        notes=["Fictional items and observations for software testing only"],
        items=items,
    )


if __name__ == "__main__":
    print(json.dumps(demo()))
