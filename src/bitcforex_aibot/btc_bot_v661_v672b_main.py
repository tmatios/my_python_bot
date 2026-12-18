#!/usr/bin/env python3
"""V672-B production entry-only wrapper for V661-V12A.

Keeps V668-B selected BB_OUTER hourly HMA34 veto, adds NORMAL shock veto.
No source changes, no signal re-ranking, EXIT and reporting stay in V661.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'btc_bot_v661_v12a.py'


def install_filter(bot):
    if getattr(bot, '_v672b_filter_installed', False):
        return
    original = bot.v656a_signal

    def v672b_signal(prices, decision_time):
        sig, detail = original(prices, decision_time)
        if not sig:
            return sig, detail
        route = sig['route']
        side = sig['side']
        if route == 'BB_OUTER_REVERSION':
            hourly = bot.bars(prices, 60)
            h, hp = bot.hma(hourly, 34), bot.hma(hourly[:-1], 34)
            sign = 1 if side == 'LONG' else -1
            if h is None or hp is None or sign * (h - hp) < 0:
                return None, detail + ' | V668_B_VETO'
        if route == 'NORMAL':
            risk = bot.recent_tick_risk(prices, prices[-1][0]) if prices else None
            if (risk is None or risk['max_jump_jpy'] > 100
                    or risk['range_jpy'] > 250):
                return None, detail + ' | V672_B_NORMAL_SHOCK_VETO'
        return sig, detail

    bot.v656a_signal = v672b_signal
    bot._v672b_filter_installed = True


def main():
    if not SOURCE.is_file():
        raise SystemExit(f'V661 source not found: {SOURCE}')
    spec = importlib.util.spec_from_file_location('btc_bot_v661_v12a', SOURCE)
    if spec is None or spec.loader is None:
        raise SystemExit(f'Unable to import V661 source: {SOURCE}')
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    install_filter(bot)
    print('[V672_B_ENABLED] V668-B BB hourly HMA veto + NORMAL recent shock veto '
          '(max_jump>100 JPY or range>250 JPY per 0.05 BTC); '
          'V661 EXIT, state, LINE, FTP unchanged.', flush=True)
    bot.main()


if __name__ == '__main__':
    main()
