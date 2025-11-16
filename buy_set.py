import requests
import time
import argparse
import difflib
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta

KALSHI_BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
POLYMARKET_BASE_URL = "https://clob.polymarket.com"


def get_series():
    """Fetch all series and return the raw list."""
    url = f"{KALSHI_BASE_URL}/series"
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

            url = f"{KALSHI_BASE_URL}/events"
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            events = data.get("events", [])
            for event in events:
                event_title = event.get("title")
                event_ticker = event.get("event_ticker")
                markets = event.get("markets", []) or []

                for m in markets:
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


# ============================================================================
# POLYMARKET API FUNCTIONS
# ============================================================================


def get_polymarket_markets(window_hours: Optional[int] = 6, keyword: str = "football") -> List[Dict[str, Any]]:
    """
    Fetch Polymarket markets matching `keyword` and closing within `window_hours`.
    
    Polymarket's CLOB API returns all active markets. We filter by:
    1. Question text contains keyword (case-insensitive)
    2. Closes within the next window_hours (if specified)
    """
    try:
        url = f"{POLYMARKET_BASE_URL}/markets"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        all_markets = resp.json()
    except Exception as e:
        print(f"Error fetching Polymarket markets: {e}")
        return []

    # Handle API response structure - could be list or dict
    if isinstance(all_markets, dict):
        all_markets = all_markets.get("markets", all_markets.get("data", []))
    if not isinstance(all_markets, list):
        print(f"Unexpected API response format: {type(all_markets)}")
        return []

    now_dt = datetime.now(timezone.utc)
    max_dt = now_dt + timedelta(hours=window_hours) if window_hours else None
    keyword_lower = (keyword or "").lower()

    filtered_markets = []
    for m in all_markets:
        # Skip if not a dict (API sometimes returns mixed types)
        if not isinstance(m, dict):
            continue

        # Check if market is active
        if not m.get("active"):
            continue

        # Filter by keyword in question text
        question = (m.get("question") or "").lower()
        if keyword_lower and keyword_lower not in question:
            continue

        # Parse close time using end_date_iso field
        end_date_str = m.get("end_date_iso")
        if end_date_str:
            try:
                close_time = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
                # Filter by closing window
                if max_dt is not None and close_time > max_dt:
                    continue
            except Exception:
                close_time = None
        else:
            close_time = None

        # Extract price info from tokens array
        tokens = m.get("tokens", [])
        yes_price = None
        no_price = None
        
        if len(tokens) >= 2:
            # Typically first token is "Yes" and second is "No"
            for token in tokens:
                if isinstance(token, dict):
                    outcome = (token.get("outcome") or "").lower()
                    price = token.get("price")
                    if isinstance(price, (int, float)):
                        price_cents = price * 100
                        if "yes" in outcome:
                            yes_price = price_cents
                        elif "no" in outcome:
                            no_price = price_cents

        filtered_markets.append({
            "source": "polymarket",
            "market_id": m.get("id"),
            "market_title": m.get("question"),
            "close_time": close_time,
            "yes_price_cents": yes_price,
            "no_price_cents": no_price,
            "implied_yes_prob": (yes_price / 100.0) if isinstance(yes_price, (int, float)) else None,
            "raw": m,
        })

    filtered_markets.sort(key=lambda x: x["close_time"] or datetime.max.replace(tzinfo=timezone.utc))
    return filtered_markets


# ============================================================================
# FUZZY MATCHING AND COMPARISON
# ============================================================================


def fuzzy_match_markets(
    kalshi_markets: List[Dict[str, Any]], polymarket_markets: List[Dict[str, Any]], threshold: float = 0.6
) -> List[Tuple[Optional[Dict], Optional[Dict]]]:
    """
    Match Kalshi and Polymarket markets by fuzzy string matching on market titles.
    
    Returns a list of tuples (kalshi_market, polymarket_market).
    If a market has no match, the other is None.
    threshold: SequenceMatcher ratio threshold (0-1) for a match to be considered valid.
    """
    matched = []
    used_poly_indices = set()

    for k_market in kalshi_markets:
        k_title = (k_market.get("market_title") or "").lower()
        best_match_idx = None
        best_ratio = threshold

        for p_idx, p_market in enumerate(polymarket_markets):
            if p_idx in used_poly_indices:
                continue

            p_title = (p_market.get("market_title") or "").lower()
            ratio = difflib.SequenceMatcher(None, k_title, p_title).ratio()

            if ratio > best_ratio:
                best_ratio = ratio
                best_match_idx = p_idx

        if best_match_idx is not None:
            used_poly_indices.add(best_match_idx)
            matched.append((k_market, polymarket_markets[best_match_idx]))
        else:
            matched.append((k_market, None))

    # Add unmatched Polymarket markets
    for p_idx, p_market in enumerate(polymarket_markets):
        if p_idx not in used_poly_indices:
            matched.append((None, p_market))

    return matched


def print_market_comparison(kalshi_market: Optional[Dict], polymarket_market: Optional[Dict]) -> None:
    """Print a side-by-side comparison of matched markets from both platforms."""
    print("=" * 120)

    if kalshi_market and polymarket_market:
        # Both markets exist
        print(f"PREDICTION: {kalshi_market.get('market_title', 'N/A')}")
        print()
        
        k_close = kalshi_market.get("close_time")
        p_close = polymarket_market.get("close_time")
        
        k_close_str = k_close.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z") if k_close else "N/A"
        p_close_str = p_close.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z") if p_close else "N/A"

        k_yes_prob = kalshi_market.get("implied_yes_prob")
        p_yes_prob = polymarket_market.get("implied_yes_prob")
        
        k_yes_str = f"{k_yes_prob:.1%}" if k_yes_prob is not None else "N/A"
        p_yes_str = f"{p_yes_prob:.1%}" if p_yes_prob is not None else "N/A"

        print(f"{'KALSHI':<60} | {'POLYMARKET':<60}")
        print(f"{'-' * 60} | {'-' * 60}")
        print(f"Close: {k_close_str:<54} | Close: {p_close_str:<54}")
        print(f"YES Prob: {k_yes_str:<49} | YES Prob: {p_yes_str:<49}")
        
        k_yes_bid = kalshi_market.get("yes_bid")
        k_yes_ask = kalshi_market.get("yes_ask")
        k_no_bid = kalshi_market.get("no_bid")
        k_no_ask = kalshi_market.get("no_ask")
        
        p_yes = kalshi_market.get("yes_price_cents")
        p_no = kalshi_market.get("no_price_cents")

        print(f"YES bid/ask: {k_yes_bid}/{k_yes_ask:<43} | YES/NO: {p_yes}/{p_no}¢")
        print(f"NO bid/ask: {k_no_bid}/{k_no_ask:<44} | Market ID: {polymarket_market.get('market_id', 'N/A')}")

    elif kalshi_market:
        # Kalshi only
        print(f"PREDICTION (Kalshi only): {kalshi_market.get('market_title', 'N/A')}")
        print()
        k_close = kalshi_market.get("close_time")
        k_close_str = k_close.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z") if k_close else "N/A"
        k_yes_prob = kalshi_market.get("implied_yes_prob")
        k_yes_str = f"{k_yes_prob:.1%}" if k_yes_prob is not None else "N/A"
        
        print(f"Close: {k_close_str}")
        print(f"YES Prob: {k_yes_str}")
        print(f"YES bid/ask: {kalshi_market.get('yes_bid')}/{kalshi_market.get('yes_ask')}")
        print(f"NO bid/ask: {kalshi_market.get('no_bid')}/{kalshi_market.get('no_ask')}")

    else:
        # Polymarket only
        print(f"PREDICTION (Polymarket only): {polymarket_market.get('market_title', 'N/A')}")
        print()
        p_close = polymarket_market.get("close_time")
        p_close_str = p_close.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z") if p_close else "N/A"
        p_yes_prob = polymarket_market.get("implied_yes_prob")
        p_yes_str = f"{p_yes_prob:.1%}" if p_yes_prob is not None else "N/A"
        
        print(f"Close: {p_close_str}")
        print(f"YES Prob: {p_yes_str}")
        print(f"YES/NO: {polymarket_market.get('yes_price_cents')}/{polymarket_market.get('no_price_cents')}¢")
        print(f"Market ID: {polymarket_market.get('market_id', 'N/A')}")

    print()


def main():
    parser = argparse.ArgumentParser(
        description="Fetch prediction markets from Kalshi and/or Polymarket matching a keyword"
    )
    parser.add_argument("-k", "--keyword", default="football", help="market keyword to match (case-insensitive)")
    parser.add_argument("-w", "--hours", type=int, default=6, help="closing window in hours (0 = no limit)")
    parser.add_argument("-n", "--ticker-limit", type=int, default=20, help="max number of series tickers to examine (Kalshi only)")
    parser.add_argument(
        "-s", "--source",
        choices=["kalshi", "polymarket", "both"],
        default="both",
        help="data source to fetch from (default: both)"
    )

    args = parser.parse_args()

    kalshi_markets = []
    polymarket_markets = []

    # Fetch from Kalshi if requested
    if args.source in ("kalshi", "both"):
        print(f"[Kalshi] Fetching markets matching '{args.keyword}'...\n")
        kalshi_markets = get_upcoming_markets(
            window_hours=args.hours,
            ticker_limit=args.ticker_limit,
            keyword=args.keyword
        )
        print(f"[Kalshi] Found {len(kalshi_markets)} markets.\n")

    # Fetch from Polymarket if requested
    if args.source in ("polymarket", "both"):
        print(f"[Polymarket] Fetching markets matching '{args.keyword}'...\n")
        polymarket_markets = get_polymarket_markets(window_hours=args.hours, keyword=args.keyword)
        print(f"[Polymarket] Found {len(polymarket_markets)} markets.\n")

    # Handle output based on source
    if args.source == "both":
        if not kalshi_markets and not polymarket_markets:
            print(f"No markets found matching '{args.keyword}' on either platform.")
            return

        print("\n" + "=" * 120)
        print("SIDE-BY-SIDE COMPARISON")
        print("=" * 120 + "\n")

        matched_pairs = fuzzy_match_markets(kalshi_markets, polymarket_markets)
        for k_market, p_market in matched_pairs:
            print_market_comparison(k_market, p_market)

    elif args.source == "kalshi":
        if not kalshi_markets:
            print(f"No markets matching '{args.keyword}' on Kalshi.")
            return

        print(f"\n[Kalshi] Markets matching '{args.keyword}': {len(kalshi_markets)}\n")
        for m in kalshi_markets:
            ct_local = m["close_time"].astimezone() if m["close_time"] else None
            prob = m["implied_yes_prob"]
            prob_str = f"{prob:.1%}" if prob is not None else "N/A"

            close_str = ct_local.strftime("%Y-%m-%d %H:%M:%S %Z") if ct_local else "N/A"
            print(f"[{close_str}] {m['market_title']}")
            print(f"    YES prob (mid): {prob_str}, YES bid/ask: {m['yes_bid']}/{m['yes_ask']}")
            print()

    else:  # polymarket
        if not polymarket_markets:
            print(f"No markets matching '{args.keyword}' on Polymarket.")
            return

        print(f"\n[Polymarket] Markets matching '{args.keyword}': {len(polymarket_markets)}\n")
        for m in polymarket_markets:
            ct_local = m["close_time"].astimezone() if m["close_time"] else None
            prob = m["implied_yes_prob"]
            prob_str = f"{prob:.1%}" if prob is not None else "N/A"

            close_str = ct_local.strftime("%Y-%m-%d %H:%M:%S %Z") if ct_local else "N/A"
            print(f"[{close_str}] {m['market_title']}")
            print(f"    YES prob: {prob_str}, YES/NO: {m['yes_price_cents']}/{m['no_price_cents']}¢")
            print()


if __name__ == "__main__":
    main()