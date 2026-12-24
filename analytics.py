from statistics import mean, pstdev
from itertools import groupby
from adapter import utc


def series(data):
    for item in data["items"]:

        def key(o):
            return (o["source_id"], o["venue"], o["price_type"])

        for group, rows in groupby(sorted(item["observations"], key=key), key):
            days = {}
            for o in rows:
                days.setdefault(utc(o["timestamp"])[:10], []).append(o)
            candles = []
            prices = []
            changes = []
            for day, entries in days.items():
                values = [o["price_usd"] for o in entries]
                volumes = [o["volume"] for o in entries]
                close = values[-1]
                if prices:
                    changes.append(close - prices[-1])
                prices.append(close)
                window = prices[-20:]
                avg = mean(window)
                width = 2 * pstdev(window)
                recent = changes[-14:]
                total = sum(map(abs, recent))
                candles.append(
                    dict(
                        time=day,
                        open=values[0],
                        high=max(values),
                        low=min(values),
                        close=close,
                        volume=None if None in volumes else sum(volumes),
                        sma=avg if len(window) == 20 else None,
                        upper=avg + width if len(window) == 20 else None,
                        lower=avg - width if len(window) == 20 else None,
                        rsi=None
                        if len(recent) < 14
                        else 100 * sum(max(0, x) for x in recent) / total
                        if total
                        else 50,
                    )
                )
            returns = [100 * x / p for x, p in zip(changes, prices)]
            anomalies = [
                dict(time=candles[i + 1]["time"], move=v)
                for i, v in enumerate(returns)
                if i >= 20
                and abs(v - mean(returns[i - 20 : i])) > 2 * pstdev(returns[i - 20 : i])
            ]
            yield {
                **{k: v for k, v in item.items() if k != "observations"},
                "group": group,
                "bars": candles,
                "change": returns[-1] if returns else None,
                "volatility": pstdev(returns) if returns else None,
                "anomalies": anomalies,
                "last": entries[-1]["timestamp"],
            }


def simulate(bars, capital, fee, delay, strategy):
    cash = peak = capital
    units = drawdown = wins = losses = 0
    orders = []
    curve = []
    for i, b in enumerate(bars):
        price = b["close"]
        if i >= delay:
            signal = bars[i - delay]
            hold = (
                strategy == "hold"
                or signal["sma"] is not None
                and signal["close"] > signal["sma"]
            )
            if hold and not units:
                cost = cash
                units = int(cash / (price * (1 + fee)))
                cash -= units * price * (1 + fee)
                if units:
                    orders.append(
                        dict(time=b["time"], side="Buy", units=units, price=price)
                    )
            elif units and not hold:
                cash += units * price * (1 - fee)
                wins += cash > cost
                losses += cash < cost
                orders.append(
                    dict(time=b["time"], side="Sell", units=units, price=price)
                )
                units = 0
        equity = cash + units * price
        peak = max(peak, equity)
        drawdown = max(drawdown, 100 * (1 - equity / peak))
        curve.append(dict(time=b["time"], close=equity))
    return dict(
        percent=100 * (equity / capital - 1),
        pnl=equity - capital,
        drawdown=drawdown,
        wins=wins,
        losses=losses,
        orders=orders,
        curve=curve,
    )
