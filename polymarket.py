import requests
import json
from datetime import datetime

gamma_url = "https://gamma-api.polymarket.com"
poly_url = "https://api.polymarket.com"

def get_poly_markets(data: list[dict]) -> dict:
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

            # Parse outcome prices if available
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
                # CLOB token IDs (needed for placing orders)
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

def get_poly_orderbook(market_id: str) -> dict:
    r = requests.get(f"{gamma_url}/markets/{market_id}/orderbook")
    print(r)


def main():
    # GET POLYMARKET MARKETS:
    # r = requests.get(f"{gamma_url}/events?closed=false")
    # data = r.json()
    # event_markets = get_poly_markets(data)
    # print(f"Found {len(event_markets)} markets")

    # GET POLYMARKET ORDERBOOK:
    market_id = "516719"
    get_poly_orderbook(market_id)

if __name__ == "__main__":
    main()
