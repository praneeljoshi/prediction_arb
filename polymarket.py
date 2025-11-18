import requests
import json
from datetime import datetime
import os

gamma_url = "https://gamma-api.polymarket.com"
poly_url = "https://api.polymarket.com"

def get_poly_markets(data: list[dict] = None, end_date_iso: datetime = None) -> dict:
    '''
    Get Polymarket markets from API response.
    Args:
        data: list[dict] - API response data
        end_date_iso: datetime - End date to filter markets by
    Returns:
        dict - Dictionary of event markets
    Also saves markets to poly_markets_data/polymarkets_{data_time}.json
    '''
    if data is None:
        r = requests.get(f"{gamma_url}/events?closed=false")
        data = r.json()

    event_markets = {}
    for event in data:
        event_markets[event['id']] = {}
        for market in event['markets']:
            # Screen out closed, inactive, or resolved markets and markets not accepting orders
            if (market.get('closed', False) or 
                not market.get('active', True) or 
                not market.get('acceptingOrders', False) or
                not market.get('resolutionSource') == ''):
                    continue

            # Filter by end date if provided
            if end_date_iso and market.get('endDateIso') < end_date_iso:
                continue

            # Parse prices (yes/no) if available
            outcome_prices = None
            yes_price = None
            no_price = None
            if 'outcomePrices' in market and market['outcomePrices']:
                try:
                    outcome_prices = json.loads(market['outcomePrices'])
                    if len(outcome_prices) >= 2:
                        yes_price = float(outcome_prices[0])
                        no_price = float(outcome_prices[1])
                except:
                    pass
            
            # Parse CLOB token IDs if available
            clob_token_ids = None
            if 'clobTokenIds' in market and market['clobTokenIds']:
                try:
                    clob_token_ids = json.loads(market['clobTokenIds'])
                except:
                    continue
            
            market_data = {
                # Market identification
                'id': market.get('id'),
                'question': market.get('question') or market.get('title'),
                'slug': market.get('slug'),
                'description': market.get('description'),
                'conditionId': market.get('conditionId'),
                
                # Market status
                'active': market.get('active', False),
                'closed': market.get('closed', False),
                'acceptingOrders': market.get('acceptingOrders', False),
                
                # Order book prices (bestBid/bestAsk are for Yes outcome)
                # CLOB token IDs (needed for getting orderbook, placing orders)
                'outcomes': market.get('outcomes'),
                'clobTokenIds': clob_token_ids,
                'outcomePrices': market.get('outcomePrices'),
                'spread': market.get('spread'),
                'lastTradePrice': market.get('lastTradePrice'),
                
                # Trading constraints
                'orderMinSize': market.get('orderMinSize'),
                'orderPriceMinTickSize': market.get('orderPriceMinTickSize'),
                
                # Timing
                'endDate': market.get('endDate'),
                'endDateIso': market.get('endDateIso'),
                'startDate': market.get('startDate'),
                
                # Market activity metrics
                'volume': market.get('volumeNum') or market.get('volume'),
                'liquidity': market.get('liquidityNum') or market.get('liquidity'),
                'volume24hr': market.get('volume24hr'),
            }
            market_id = market.get('id')
            if market_id:
                event_markets[event['id']][market_id] = market_data

    data_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    os.makedirs("poly_markets_data", exist_ok=True)
    with open(f"poly_markets_data/polymarkets_{data_time}.json", "w") as file:
        file.write(json.dumps(event_markets, indent=4))
            
    print(f"Saved {len(event_markets)} markets to poly_markets_data/polymarkets_{data_time}.json")

    return event_markets

def get_poly_orderbook(event_id: str, market_id: str, path: str = "") -> dict:
    '''
    Get Polymarket orderbook from API response.
    Args:
        market_id: str - Market ID
    Returns:
        dict - Dictionary of orderbook
    '''
    url = "https://clob.polymarket.com/book"
    if path != "":
        with open(path, "r") as file:
            event_markets = json.load(file)
    else:
        event_markets = get_poly_markets()

    clob_token_ids = event_markets[event_id][market_id]['clobTokenIds']
    for clob_token_id in clob_token_ids:
        params = {"token_id": clob_token_id}
        r = requests.get(url, params=params)
        data = r.json()
        print(data)
    return data


def main():
    # GET POLYMARKET MARKETS:
    # event_markets = get_poly_markets(data)
    # print(f"Found {len(event_markets)} markets")

    # GET POLYMARKET ORDERBOOK:
    event_id = "16084"
    market_id = "516706"
    get_poly_orderbook(event_id=event_id, market_id=market_id, path="poly_markets_data/polymarkets_2025-11-16_18-36-57.json")

if __name__ == "__main__":
    main()
