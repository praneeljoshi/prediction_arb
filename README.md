# Purpose

To identify and execute arbitrage in prediction markets as atomically as possible. The purpose is execute no-risk arbitrage trades in high frequency while minimizing execution risks, limiting asymetric exposure. 

# Scope

Right now, the repo is being built to identify and log opportunities for:
1. intra-market arbitrage. To start, when sum(p(outcomes)) != 1 for single predictions
2. cross-market arbutrage. To start, when spreads are misaligned accross markets like kalshi-polymarket

The goal is to then create a system for low-risk execution. 

https://arxiv.org/pdf/2508.03474

polymarket

https://docs.polymarket.com/developers/CLOB/orders/create-order
https://docs.polymarket.com/developers/CTF/overview