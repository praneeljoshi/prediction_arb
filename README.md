# Purpose

To identify and execute arbitrage in prediction markets as atomically as possible. The purpose is execute no-risk arbitrage trades in high frequency while minimizing execution risks, limiting asymetric exposure. 

# Scope

Right now, the repo is being built to identify and log opportunities for:
1. intra-market arbitrage. To start, when sum(p(outcomes)) != 1 for single predictions
2. cross-market arbitrage. To start, when spreads are misaligned accross markets like kalshi-polymarket

The goal is to then create a system for low-risk execution. 

# Approach

- [] source live order books from kalshi and polymarket
- [] screen for opportunities where we find that:
         sum(bids) across all outcomes is > 1 (reedem profits now from seeded bets)
         sum(asks) across all outcomes is < 1 (redeem $1 at resolution)


paper:
https://arxiv.org/pdf/2508.03474

polymarket docs:
https://docs.polymarket.com/developers/CLOB/orders/create-order
https://docs.polymarket.com/developers/CTF/overview

kalshi docs:
https://docs.kalshi.com/api-reference/exchange/get-exchange-status