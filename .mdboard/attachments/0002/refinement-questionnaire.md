# Refinement questionnaire for #0002

## Cycle 1

## Round

## Round 1

### Q1 Source dump
Question: Which AWS S3 Ethereum dump is the source of truth, and what are the bucket, prefix, and available tables (`blocks`, `transactions`, `logs`, `traces`, `token_transfers`)?
Alternatives:
- AWS Public Blockchain Data Ethereum dataset
- AWS Open Data ethereum-etl dataset
- Another public S3 bucket
- Private S3 bucket
- Local mirror of the dump
Recommendation: AWS Public Blockchain Data Ethereum dataset.
Answer: AWS Public Blockchain Data Ethereum dataset; exact bucket, prefix, and tables to be confirmed.

### Q2 Price source
Question: May the project use only on-chain DEX trades from the Ethereum dump, or may it add external price data?
Alternatives:
- Only on-chain DEX trades from the dump
- On-chain DEX plus CEX/oracle
- External source only
Recommendation: Only on-chain DEX trades from the dump.
Answer: Only on-chain DEX trades from the dump.

### Q3 Venues
Question: Which DEX venues should define WBTC/USD initially?
Alternatives:
- Uniswap v2 and v3 only
- Uniswap v2/v3 plus SushiSwap
- Uniswap v2/v3 plus SushiSwap and Curve
- All WBTC/stablecoin DEX venues in the dump
Recommendation: Uniswap v2 and v3 only.
Answer: Uniswap v2 and v3 only.

### Q4 Stablecoins
Question: Which USD stablecoins should count as USD for the WBTC price?
Alternatives:
- USDC and USDT only
- USDC, USDT and DAI
- All USD stablecoins
- USDC only
Recommendation: USDC and USDT only.
Answer: USDC and USDT only.

### Q5 Venue aggregation
Question: How should trades from multiple venues be combined within one day?
Alternatives:
- Aggregate all qualifying trades into one candle
- Use one canonical pool
- One candle per venue
Recommendation: Aggregate all qualifying trades into one candle.
Answer: Aggregate all qualifying trades into one candle.

### Q6 Trade price
Question: What price should each qualifying trade contribute?
Alternatives:
- Executed stablecoin amount / executed WBTC amount
- Pool mid-price
- External quote
Recommendation: Executed stablecoin amount / executed WBTC amount.
Answer: Executed stablecoin amount / executed WBTC amount.

### Q7 Day boundary
Question: Which timezone defines a daily candle?
Alternatives:
- UTC
- Europe/Berlin
- Exchange/market close
Recommendation: UTC.
Answer: UTC.

### Q8 OHLC method
Question: How should open, high, low and close be derived from the qualifying trades?
Alternatives:
- First / max / min / last trade
- Roll up minute candles
- Volume-weighted values
Recommendation: First / max / min / last trade.
Answer: First / max / min / last trade.

### Q9 Candle fields
Question: Should the public candle model stay strictly OHLC, or include volume and trade statistics?
Alternatives:
- Strict OHLC only
- OHLC plus volume
- OHLC plus volume, VWAP and trade count
Recommendation: Strict OHLC only.
Answer: OHLC plus volume, VWAP and trade count.

### Q10 Missing days
Question: How should days with no qualifying trades be represented?
Alternatives:
- No candle; report the gap
- Carry forward the previous close
- Zero-volume candle
- Interpolate
Recommendation: No candle; report the gap.
Answer: No candle; report the gap.

