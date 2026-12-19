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


## Round

## Round 2

### Q11 Source location
Question: Which exact location and table set should the project use for the AWS Public Blockchain Data Ethereum dump?
Alternatives:
- s3://aws-public-blockchain/v1.0/eth/
- Another bucket/prefix
- Local mirror of the same dataset
- Confirm after inspecting the bucket
Recommendation: s3://aws-public-blockchain/v1.0/eth/.
Answer: s3://aws-public-blockchain/v1.0/eth/ with read-only public access; confirm the exact prefix and tables during implementation.

### Q12 Backfill start
Question: Where should the initial historical backfill begin?
Alternatives:
- Earliest qualifying trade in the dump
- 2020-01-01
- 2021-01-01
- Another date
Recommendation: Earliest qualifying trade in the dump.
Answer: Earliest qualifying trade in the dump.

### Q13 Backfill end
Question: Where should the initial backfill end?
Alternatives:
- Latest complete UTC day
- Latest available data
- A fixed end date
Recommendation: Latest complete UTC day.
Answer: Latest complete UTC day.

### Q14 Backfill strategy
Question: How should the historical backfill be made safe to run and re-run?
Alternatives:
- Resumable date-by-date checkpoints
- One full scan each time
- Stream objects continuously
Recommendation: Resumable date-by-date checkpoints.
Answer: Resumable date-by-date checkpoints.

### Q15 Backfill filtering
Question: How much of the Ethereum dump should the backfill read?
Alternatives:
- Only relevant contracts, logs and date partitions
- Scan all blocks and transactions
- Start with a small date sample, then scale
Recommendation: Only relevant contracts, logs and date partitions.
Answer: Only relevant contracts, logs and date partitions.

### Q16 Daily job time
Question: What timezone and local time should the 02:00 daily job use?
Alternatives:
- 02:00 Europe/Berlin
- 02:00 UTC
- Configurable in project config
- Another timezone/time
Recommendation: 02:00 Europe/Berlin.
Answer: 02:00 Europe/Berlin.

### Q17 Daily target day
Question: Which day should the daily job aim to close?
Alternatives:
- Most recent complete UTC day
- Previous Europe/Berlin day
- Current UTC day so far
Recommendation: Most recent complete UTC day.
Answer: Most recent complete UTC day.

### Q18 Source not ready
Question: What should the daily job do when the S3 data for the target day is not available yet?
Alternatives:
- Leave the day pending and retry next run
- Fail the job and alert
- Process a partial day and repair later
- Wait and retry within the same run
Recommendation: Leave the day pending and retry next run.
Answer: Leave the day pending and retry next run.

### Q19 Scheduler
Question: How should the daily 02:00 job be scheduled and deployed?
Alternatives:
- Drocer built-in scheduler if available, otherwise host cron/systemd
- Host cron or systemd only
- AWS EventBridge/ECS/Lambda
- GitHub Actions schedule
- No preference; choose the simplest deployable option
Recommendation: Drocer built-in scheduler if available, otherwise host cron/systemd.
Answer: Drocer built-in scheduler if available, otherwise host cron/systemd.

### Q20 Corrections
Question: Can the daily job update an existing candle if late source data changes it?
Alternatives:
- Upsert by date and recompute a rolling 7-day window
- Upsert by date and recompute any date
- Append-only; never modify a finalized candle
- Rebuild everything from source each run
Recommendation: Upsert by date and recompute a rolling 7-day window.
Answer: Upsert by date and recompute a rolling 7-day window.

