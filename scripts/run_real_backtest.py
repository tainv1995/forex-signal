"""Backtests against REAL historical XAU/USD candles from Twelve Data (not
MockProvider - see run_backtest_example.py for why that one is honestly useless
for performance numbers), using the exact production confluence/entry/risk
thresholds from the current environment (Settings()), not hardcoded defaults.

Usage:
    python scripts/run_real_backtest.py [TIMEFRAME] [CANDLE_COUNT]
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.backtest.engine import run_backtest
from app.core.config import Settings
from app.core.enums import Timeframe
from app.market_data.twelvedata import TwelveDataProvider


async def main() -> None:
    settings = Settings()
    timeframe = Timeframe(sys.argv[1]) if len(sys.argv) > 1 else Timeframe(settings.primary_timeframe)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 4999

    provider = TwelveDataProvider(settings.twelvedata_api_key, settings.twelvedata_symbol)
    try:
        candles = await provider.get_candles(settings.symbol, timeframe, limit=count)
    finally:
        await provider.aclose()

    print(f"Backtesting {settings.symbol} {timeframe.value} over {len(candles)} REAL candles")
    if candles:
        print(f"  Range: {candles[0].timestamp} -> {candles[-1].timestamp}\n")

    result = await run_backtest(
        candles,
        timeframe,
        settings.symbol,
        min_rr=settings.min_rr,
        entry_max_chase_atr_mult=settings.entry_max_chase_atr_mult,
        weights=settings.strategy_weights,
        min_agreement=settings.min_method_agreement,
        strong_agreement=settings.strong_method_agreement,
    )
    stats = result.stats

    print(f"Total signals:      {stats.total_signals}")
    print(f"BUY / SELL:         {stats.buy_count} / {stats.sell_count}")
    print(f"Win / SL / Cancel:  {stats.win_count} / {stats.sl_count} / {stats.cancelled_count}")
    print(
        f"Win Rate:           {stats.win_rate:.1%}"
        if stats.win_rate is not None
        else "Win Rate:           N/A"
    )
    print(
        f"SL Rate:            {result.sl_rate:.1%}"
        if result.sl_rate is not None
        else "SL Rate:            N/A"
    )
    for level in range(1, 6):
        print(f"  TP{level} rate:       {result.tp_hit_rates.get(level, 0.0):.1%}")
    print(
        f"Average R:          {stats.average_rr:.2f}"
        if stats.average_rr is not None
        else "Average R:          N/A"
    )
    print(
        f"Expectancy:         {result.expectancy:.2f}R"
        if result.expectancy is not None
        else "Expectancy:         N/A"
    )
    print(f"Max consec. losses: {result.max_consecutive_losses}")
    print(f"Signals / day:      {result.signals_per_day:.2f}")


if __name__ == "__main__":
    asyncio.run(main())
