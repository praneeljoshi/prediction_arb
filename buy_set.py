import requests
import time
import argparse
from typing import Optional
from datetime import datetime, timezone, timedelta

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"


def get_series():
    """Fetch all series and return the raw list."""
    url = f"{BASE_URL}/series"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json().get("series", [])


def matches_series_keyword(s, keyword: str = "football"):
    keyword_lower = (keyword or "").lower()
    if not keyword_lower:
        return True

    category = (s.get("category") or "").lower()
    title = (s.get("title") or "").lower()

    raw_tags = s.get("tags") or []
    tags = [t.lower() for t in raw_tags]

    text_blobs = [category, title] + tags
    return any(keyword_lower in t for t in text_blobs)


def get_series_tickers(keyword: str = "football", ticker_limit: int = 10):
    """Return a list of series_ticker strings that match the keyword."""
    series_list = get_series()
    matched_series = [s for s in series_list if matches_series_keyword(s, keyword)][0:ticker_limit]

    print(f"Found {len(matched_series)} series matching '{keyword}'.")
    for s in matched_series:
        print(f"  - {s['ticker']}: {s['title']} (category={s.get('category')}, tags={s.get('tags')})")

    return [s["ticker"] for s in matched_series]


def parse_iso_ts(ts_str):
    """Parse Kalshi ISO timestamp into aware datetime (UTC)."""
    if ts_str is None:
        return None
    # Kalshi uses ISO 8601 like "2023-11-07T05:31:56Z"
    # datetime.fromisoformat doesn't like the 'Z' directly before 3.11, so normalize
    if ts_str.endswith("Z"):
        ts_str = ts_str[:-1] + "+00:00"
    return datetime.fromisoformat(ts_str)


def get_upcoming_markets(window_hours: Optional[int] = 6, ticker_limit: int = 10, keyword: str = "football"):
    """
    Fetch open events for series matching `keyword` and return markets closing
    within the next `window_hours` hours.

    If `window_hours` is falsy (e.g., 0 or None), no time filtering will be applied.
    """
    series_tickers = get_series_tickers(keyword=keyword, ticker_limit=ticker_limit)
    now_ts = int(time.time())
    now_dt = datetime.now(timezone.utc)
    max_dt = now_dt + timedelta(hours=window_hours) if window_hours else None

    upcoming_markets = []

    for series_ticker in series_tickers:
        cursor = None
        while True:
            params = {
                "series_ticker": series_ticker,
                "status": "open",
                "with_nested_markets": "true",
                "min_close_ts": now_ts,
                "limit": 200,
            }
            if cursor:
                params["cursor"] = cursor

            url = f"{BASE_URL}/events"
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            events = data.get("events", [])
            for event in events:
                event_title = event.get("title")
                event_ticker = event.get("event_ticker")
                markets = event.get("markets", []) or []
                print(f"Processing event {event_ticker} with {len(markets)} markets...")

                for m in markets:
                    print(f"  Checking market {m.get('ticker')}...")
                    close_time = parse_iso_ts(m.get("close_time"))
                    if close_time is None:
                        continue

                    # Filter to markets closing within next window_hours
                    if max_dt is not None and not (now_dt <= close_time <= max_dt):
                        continue

                    # Basic odds data
                    yes_bid = m.get("yes_bid")
                    no_bid = m.get("no_bid")
                    yes_ask = m.get("yes_ask")
                    no_ask = m.get("no_ask")

                    # Implied probs from mid prices (if bids/asks exist)
                    def prob_from_cents(price_cents):
                        if price_cents is None:
                            return None
                        return price_cents / 100.0

                    # Choose mid where possible, else use bid as proxy
                    mid_yes = None
                    if yes_bid is not None and yes_ask is not None:
                        mid_yes = (yes_bid + yes_ask) / 2.0
                    elif yes_bid is not None:
                        mid_yes = yes_bid
                    elif yes_ask is not None:
                        mid_yes = yes_ask

                    implied_yes_prob = prob_from_cents(mid_yes) if mid_yes is not None else None

                    upcoming_markets.append({
                        "event_ticker": event_ticker,
                        "event_title": event_title,
                        "market_ticker": m.get("ticker"),
                        "market_title": m.get("title"),
                        "close_time": close_time,
                        "yes_bid": yes_bid,
                        "yes_ask": yes_ask,
                        "no_bid": no_bid,
                        "no_ask": no_ask,
                        "implied_yes_prob": implied_yes_prob,
                    })

            cursor = data.get("cursor")
            if not cursor:
                break

    # Sort by close time
    upcoming_markets.sort(key=lambda x: x["close_time"])
    return upcoming_markets


def main():
    parser = argparse.ArgumentParser(
        description="Fetch Kalshi markets for series matching a keyword and closing within a window"
    )
    parser.add_argument("-k", "--keyword", default="football", help="series keyword to match (case-insensitive)")
    parser.add_argument("-w", "--hours", type=int, default=6, help="closing window in hours (0 = no limit)")
    parser.add_argument("-n", "--ticker-limit", type=int, default=20, help="max number of series tickers to examine")

    args = parser.parse_args()

    markets = get_upcoming_markets(window_hours=args.hours, ticker_limit=args.ticker_limit, keyword=args.keyword)
    if not markets:
        print(f"No markets matching '{args.keyword}' closing in the next {args.hours} hours (based on current filters).")
        return

    print(f"\nMarkets matching '{args.keyword}' closing in the next {args.hours} hours: {len(markets)}\n")
    for m in markets:
        ct_local = m["close_time"].astimezone()  # convert to your local timezone
        prob = m["implied_yes_prob"]
        prob_str = f"{prob:.1%}" if prob is not None else "N/A"

        print(f"[{ct_local.strftime('%Y-%m-%d %H:%M:%S %Z')}] "
              f"{m['event_title']} — {m['market_title']} "
              f"(market: {m['market_ticker']})")
        print(f"    YES bid/ask: {m['yes_bid']} / {m['yes_ask']}, "
              f"NO bid/ask: {m['no_bid']} / {m['no_ask']}, "
              f"Implied YES prob (mid): {prob_str}")
        print()


if __name__ == "__main__":
    main()