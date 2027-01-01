"""Performance index and price source (prices.py). Offline: canned responses."""

import json
from datetime import date, datetime, timezone

import prices


def chart(closes, start="2026-07-01"):
    """A Yahoo-shaped response with one close per calendar day."""
    first = int(datetime.fromisoformat(start).replace(
        hour=14, tzinfo=timezone.utc).timestamp())
    return json.dumps({"chart": {"result": [{
        "meta": {"gmtoffset": -14400},
        "timestamp": [first + i * 86400 for i in range(len(closes))],
        "indicators": {"quote": [{"close": closes}],
                       "adjclose": [{"adjclose": closes}]},
    }]}})


def fake_fetch(url):
    if "/NVDA?" in url:
        return chart([100, 102, 104])
    if "/SPY?" in url:
        return chart([500, 505, 510])
    raise RuntimeError("no fixture for " + url)


def dead_source(url):
    raise RuntimeError("source down")


STATE = {"congress": {"recent_trades": [
    {"person": "Nancy Pelosi", "ticker": "NVDA", "side": "buy",
     "amount": "$1,000,001 - $5,000,000", "transaction_date": "2026-07-01"},
]}}


def test_index_and_benchmark_are_rebased_to_100(tmp_path):
    out = tmp_path / "perf.json"
    assert prices.run(fetch=fake_fetch, state=STATE, out_file=str(out)) == 0
    perf = json.loads(out.read_text())
    assert perf["index"] == [["2026-07-01", 100.0], ["2026-07-02", 102.0],
                             ["2026-07-03", 104.0]]
    assert perf["benchmark"] == {"symbol": "SPY", "series": [
        ["2026-07-01", 100.0], ["2026-07-02", 101.0], ["2026-07-03", 102.0]]}


def test_missing_benchmark_is_left_out_not_faked(tmp_path):
    def no_spy(url):
        return dead_source(url) if "/SPY?" in url else fake_fetch(url)
    out = tmp_path / "perf.json"
    prices.run(fetch=no_spy, state=STATE, out_file=str(out))
    perf = json.loads(out.read_text())
    assert perf["benchmark"] is None and perf["index"]


def test_dead_source_keeps_last_good_chart_and_warns(tmp_path, capsys):
    out = tmp_path / "perf.json"
    prices.run(fetch=fake_fetch, state=STATE, out_file=str(out))
    good = out.read_text()
    assert prices.run(fetch=dead_source, state=STATE, out_file=str(out)) == 0
    assert out.read_text() == good
    assert "::warning::" in capsys.readouterr().out


def test_browser_check_page_is_a_failed_fetch_not_a_crash():
    """What Stooq started returning with a 200 status."""
    page = "<!DOCTYPE html><html>Please enable JavaScript</html>"
    day = date(2026, 7, 1)
    assert prices.fetch_prices("NVDA", day, day, fetch=lambda u: page) == {}


def test_null_closes_are_skipped():
    assert list(prices.parse_chart(chart([100, None, 104])).values()) == [100, 104]


def test_class_share_symbols_are_translated():
    seen = []
    day = date(2026, 7, 1)
    prices.fetch_prices("BRK.B", day, day, fetch=lambda u: seen.append(u) or "{}")
    assert "/BRK-B?" in seen[0]


def test_ticker_cap_keeps_newest_not_alphabetical():
    windows = {"AAA": [(date(2026, 1, 1), None)], "MMM": [(date(2026, 3, 1), None)],
               "ZZZ": [(date(2026, 2, 1), None)]}
    assert prices.pick_tickers(windows, limit=2) == ["MMM", "ZZZ"]


def test_sell_closes_the_holding_window():
    d = date
    trades = [(d(2026, 1, 1), "p", "AAA", 100.0), (d(2026, 2, 1), "p", "AAA", -100.0)]
    assert prices.membership_windows(trades) == {
        "AAA": [(d(2026, 1, 1), d(2026, 2, 1))]}
