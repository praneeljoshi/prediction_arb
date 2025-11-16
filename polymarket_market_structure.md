# Polymarket Market Object Structure

This document explains the structure of a market object returned by the Polymarket API.

## Core Market Information

- **`id`** (`str`): Unique market identifier (e.g., `'516728'`)
- **`question`** (`str`): The prediction question (e.g., `'Will 5 Fed rate cuts happen in 2025?'`)
- **`slug`** (`str`): URL-friendly version of the question (e.g., `'will-5-fed-rate-cuts-happen-in-2025'`)
- **`description`** (`str`): Detailed explanation of how the market resolves
- **`conditionId`** (`str`): On-chain condition ID (hex string starting with `0x`)
- **`questionID`** (`str`): Unique question identifier (hex string)

## Market Status & Lifecycle

- **`active`** (`bool`): Whether the market is currently active
- **`closed`** (`bool`): Whether the market has closed
- **`archived`** (`bool`): Whether the market is archived
- **`new`** (`bool`): Whether this is a new market
- **`featured`** (`bool`): Whether the market is featured
- **`approved`** (`bool`): Whether the market has been approved
- **`ready`** (`bool`): Whether the market is ready for trading
- **`funded`** (`bool`): Whether the market is funded
- **`acceptingOrders`** (`bool`): Whether the market is currently accepting orders
- **`acceptingOrdersTimestamp`** (`str`): ISO timestamp when orders started being accepted
- **`pendingDeployment`** (`bool`): Whether deployment is pending
- **`deploying`** (`bool`): Whether the market is currently deploying

## Dates & Timing

- **`startDate`** (`str`): ISO timestamp when market started (e.g., `'2024-12-29T22:47:57.16237Z'`)
- **`endDate`** (`str`): ISO timestamp when market ends/resolves (e.g., `'2025-12-10T12:00:00Z'`)
- **`startDateIso`** (`str`): Date portion only (e.g., `'2024-12-29'`)
- **`endDateIso`** (`str`): Date portion only (e.g., `'2025-12-10'`)
- **`hasReviewedDates`** (`bool`): Whether dates have been reviewed
- **`createdAt`** (`str`): ISO timestamp when market was created
- **`updatedAt`** (`str`): ISO timestamp when market was last updated

## Outcomes & Prices

- **`outcomes`** (`str`): JSON string array of outcome names (e.g., `'["Yes", "No"]'`)
- **`outcomePrices`** (`str`): JSON string array of current prices (e.g., `'["0.004", "0.996"]'`)
  - Prices are in decimal format (0.0 to 1.0), where 1.0 = 100% probability
  - In your example: Yes = 0.4% (0.004), No = 99.6% (0.996)

## Trading & Order Book

- **`enableOrderBook`** (`bool`): Whether order book is enabled
- **`orderPriceMinTickSize`** (`float`): Minimum price increment (e.g., `0.001` = 0.1¢)
- **`orderMinSize`** (`int`): Minimum order size (e.g., `5` = $5)
- **`bestBid`** (`float`): Best bid price (highest price someone is willing to buy)
- **`bestAsk`** (`float`): Best ask price (lowest price someone is willing to sell)
- **`lastTradePrice`** (`float`): Price of the last trade executed
- **`spread`** (`float`): Current bid-ask spread (e.g., `0.002` = 0.2¢)

## Volume & Liquidity

- **`volume`** (`str`): Total volume traded (string format, e.g., `'1984442.48345'`)
- **`volumeNum`** (`float`): Total volume as number (e.g., `1984442.48345`)
- **`volume24hr`** (`float`): Volume in last 24 hours
- **`volume1wk`** (`float`): Volume in last week
- **`volume1mo`** (`float`): Volume in last month
- **`volume1yr`** (`float`): Volume in last year
- **`liquidity`** (`str`): Total liquidity (string format)
- **`liquidityNum`** (`float`): Total liquidity as number
- **`liquidityClob`** (`float`): CLOB (Central Limit Order Book) liquidity
- **`volumeClob`** (`float`): CLOB volume
- **`volume24hrClob`** (`float`): CLOB 24hr volume
- **`volume1wkClob`** (`float`): CLOB 1wk volume
- **`volume1moClob`** (`float`): CLOB 1mo volume
- **`volume1yrClob`** (`float`): CLOB 1yr volume

## Price Changes

- **`oneWeekPriceChange`** (`float`): Price change over one week (e.g., `-0.001` = -0.1¢)
- **`oneMonthPriceChange`** (`float`): Price change over one month (e.g., `-0.011` = -1.1¢)

## CLOB (Central Limit Order Book) Tokens

- **`clobTokenIds`** (`str`): JSON string array of CLOB token IDs
  - These are large integers representing the tokens on the order book
  - Example: `'["302273160494790559492931429044277112497487176914839291053945756072421867571", "71168072025438256100937333610884784661496543167790290367141049156834121296266"]'`

## UMA (Universal Market Access) Bond

- **`umaBond`** (`str`): UMA bond amount (e.g., `'500'` = $500)
- **`umaReward`** (`str`): UMA reward amount (e.g., `'5'` = $5)
- **`umaResolutionStatuses`** (`str`): JSON string array of resolution statuses

## Resolution

Polymarket uses UMA's Optimistic Oracle for market resolution. Markets can be resolved permissionlessly by anyone who proposes an outcome.

### Resolution Fields

- **`resolutionSource`** (`str`): Source URL or description used for market resolution (empty string if not yet resolved)
  - Example: `''` (empty) = not resolved yet
  - When resolved: Contains URL or description of the data source used to determine outcome
  
- **`resolvedBy`** (`str`): Ethereum address that resolved the market (hex string starting with `0x`)
  - Example: `'0x2F5e3684cb1F318ec51b00Edba38d79Ac2c0aA9d'`
  - This is the address of the proposer who successfully resolved the market
  - May be set even if market is not yet fully resolved (during challenge period)
  
- **`closed`** (`bool`): Whether the market has closed and trading has stopped
  - `False` = Market is still open for trading
  - `True` = Market is closed, no more trading allowed
  
- **`active`** (`bool`): Whether the market is currently active
  - `True` = Market is active and tradeable
  - `False` = Market is inactive (may be closed, resolved, or not yet started)
  
- **`endDate`** / **`endDateIso`**: Scheduled end date/time for the market
  - Markets can resolve before or after this date
  - This is the target resolution date, not a hard deadline
  
- **`umaResolutionStatuses`** (`str`): JSON string array of UMA resolution statuses
  - Parse with `json.loads()` to get array
  - Example: `'[]'` = no resolution proposals yet
  - May contain statuses like: `["proposed", "challenged", "resolved"]`
  
- **`umaBond`** (`str`): Bond amount required to propose resolution (e.g., `'500'` = $500)
- **`umaReward`** (`str`): Reward amount for successful resolution proposal (e.g., `'5'` = $5)

### How Resolution Works

1. **Proposal Phase**: Anyone can propose a resolution by posting a bond (usually $500-$750 USDC.e)
   - The proposer specifies which outcome won
   - If proposal is correct and unchallenged, proposer gets bond back + reward

2. **Challenge Period**: 2-hour window after proposal where anyone can dispute
   - Challenger must post same bond amount
   - If challenged, enters debate period (24-48 hours)

3. **Debate/Voting**: UMA token holders vote on correct outcome
   - Majority vote determines winner
   - Winner gets bond back + half of loser's bond as bounty

4. **Finalization**: Once resolved:
   - Winning shares become worth $1 each
   - Losing shares become worthless ($0)
   - Trading stops (`closed=True`, `active=False`)

### Checking Resolution Status

```python
import json

def is_resolved(market):
    """Check if market is fully resolved."""
    return market.get('closed', False) and not market.get('active', True)

def has_resolution_proposal(market):
    """Check if resolution has been proposed."""
    resolved_by = market.get('resolvedBy', '')
    return bool(resolved_by and resolved_by != '0x0000000000000000000000000000000000000000')

def get_resolution_statuses(market):
    """Get UMA resolution statuses."""
    statuses_str = market.get('umaResolutionStatuses', '[]')
    try:
        return json.loads(statuses_str)
    except:
        return []

# Example usage
if is_resolved(market):
    print(f"Market resolved by: {market['resolvedBy']}")
    print(f"Resolution source: {market['resolutionSource']}")
elif has_resolution_proposal(market):
    statuses = get_resolution_statuses(market)
    print(f"Resolution proposed by: {market['resolvedBy']}")
    print(f"Statuses: {statuses}")
else:
    print("Market not yet resolved")
```

### Resolution Outcomes

When a market resolves:
- **Winning outcome**: Shares become worth $1.00 each
- **Losing outcome**: Shares become worth $0.00
- **Prices**: `outcomePrices` will show `["1.0", "0.0"]` or `["0.0", "1.0"]` depending on which outcome won
- **Trading**: Stops completely (`acceptingOrders=False`, `closed=True`)

### Important Notes

- Markets can resolve **before** `endDate` if the outcome becomes clear early
- Markets can resolve **after** `endDate` if no one has proposed resolution yet
- The `resolvedBy` address may be set even during challenge period (not fully resolved yet)
- Use `closed=True` + `active=False` as the definitive check for fully resolved markets
- `resolutionSource` is only populated after resolution is finalized

## Risk & Restrictions

- **`negRisk`** (`bool`): Whether negative risk is enabled
- **`negRiskMarketID`** (`str`): Related negative risk market ID (hex string)
- **`negRiskRequestID`** (`str`): Negative risk request ID (hex string)
- **`negRiskOther`** (`bool`): Other negative risk flag
- **`restricted`** (`bool`): Whether the market is restricted (e.g., geo-restricted)

## Market Maker & Creator

- **`marketMakerAddress`** (`str`): Address of the market maker (empty if none)
- **`submitted_by`** (`str`): Address of the user who submitted the market (hex string)

## Rewards & Fees

- **`rewardsMinSize`** (`int`): Minimum size for rewards (e.g., `200` = $200)
- **`rewardsMaxSpread`** (`float`): Maximum spread for rewards (e.g., `3.5` = 3.5%)
- **`holdingRewardsEnabled`** (`bool`): Whether holding rewards are enabled
- **`feesEnabled`** (`bool`): Whether fees are enabled

## UI & Display

- **`image`** (`str`): URL to market image
- **`icon`** (`str`): URL to market icon
- **`seriesColor`** (`str`): Color for series display (empty if not set)
- **`showGmpSeries`** (`bool`): Whether to show GMP series
- **`showGmpOutcome`** (`bool`): Whether to show GMP outcome

## Group/Series Information

- **`groupItemTitle`** (`str`): Title within a group (e.g., `'5 (125 bps)'`)
- **`groupItemThreshold`** (`str`): Threshold value for group item (e.g., `'5'`)

## Market Configuration

- **`automaticallyActive`** (`bool`): Whether market becomes active automatically
- **`clearBookOnStart`** (`bool`): Whether to clear order book on start
- **`manualActivation`** (`bool`): Whether activation is manual
- **`competitive`** (`float`): Competitive score (0-1, e.g., `0.8025579125789717`)
- **`pagerDutyNotificationEnabled`** (`bool`): Whether PagerDuty notifications are enabled

## Other Features

- **`cyom`** (`bool`): "Create Your Own Market" flag
- **`rfqEnabled`** (`bool`): Whether RFQ (Request for Quote) is enabled

## Key Fields for Trading

For most trading/arbitrage purposes, you'll primarily care about:

1. **`id`**: Market identifier
2. **`question`**: What the market is about
3. **`active`**: Is it tradeable?
4. **`endDate`** / **`endDateIso`**: When does it close?
5. **`outcomePrices`**: Current prices (parse the JSON string)
6. **`bestBid`** / **`bestAsk`**: Current order book prices
7. **`spread`**: Bid-ask spread
8. **`volume`** / **`liquidity`**: Market activity metrics
9. **`clobTokenIds`**: Token IDs for CLOB API calls
10. **`orderMinSize`**: Minimum trade size

## Example Usage

```python
import json

# Parse outcome prices
outcomes = json.loads(market['outcomes'])  # ['Yes', 'No']
prices = json.loads(market['outcomePrices'])  # ['0.004', '0.996']

# Get Yes/No prices as floats
yes_price = float(prices[0])  # 0.004 = 0.4%
no_price = float(prices[1])   # 0.996 = 99.6%

# Check if market is tradeable
if market['active'] and market['acceptingOrders']:
    # Market is open for trading
    pass

# Get best prices from order book
best_bid = market['bestBid']  # 0.003
best_ask = market['bestAsk']  # 0.005
spread = market['spread']     # 0.002
```

