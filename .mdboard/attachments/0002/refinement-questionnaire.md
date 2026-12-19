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


## Round

## Round 3

### Q21 Volume fields
Question: Which volume fields should each daily candle carry?
Alternatives:
- WBTC volume and USD volume
- WBTC volume only
- USD volume only
- Both, plus per-venue volume
Recommendation: WBTC volume and USD volume.
Answer: WBTC volume and USD volume.

### Q22 VWAP
Question: How should the daily VWAP be calculated?
Alternatives:
- Volume-weighted average of all qualifying trades
- Simple average of all qualifying trades
- Volume-weighted average of the closing hour
- Use the close price as VWAP
Recommendation: Volume-weighted average of all qualifying trades.
Answer: Volume-weighted average of all qualifying trades.

### Q23 JSON numbers
Question: How should prices and volumes be encoded in the JSON export?
Alternatives:
- JSON numbers
- Decimal strings
- Both numbers and decimal strings
Recommendation: JSON numbers.
Answer: JSON numbers.

### Q24 Precision
Question: What decimal precision should the exported values use?
Alternatives:
- USD prices/VWAP to 2 decimals; WBTC volume to 8; USD volume to 2
- All values to 8 decimals
- Full source precision
- All values to 2 decimals
Recommendation: USD prices/VWAP to 2 decimals; WBTC volume to 8; USD volume to 2.
Answer: All values to 8 decimals.

### Q25 JSON shape
Question: What should the top-level JSON export look like?
Alternatives:
- Object with metadata and a candles array
- Plain array of candle objects
- Object with metadata, candles and gaps arrays
- JSON Lines, one candle per line
Recommendation: Object with metadata and a candles array.
Answer: Object with metadata and a candles array.

### Q26 CLI shape
Question: How should the export CLI command be exposed?
Alternatives:
- Drocer #[command] entry point, run with drocer run <name>
- Project main with an export mode flag
- Thin wrapper script in the repository
- CLI plus an HTTP endpoint
Recommendation: Drocer #[command] entry point, run with drocer run <name>.
Answer: Drocer #[command] entry point, run with drocer run <name>.

### Q27 Export target
Question: Where should the export write its JSON by default?
Alternatives:
- stdout by default, optional --out <file>
- Always write to a default file
- Require --out <file>
- stdout only
Recommendation: stdout by default, optional --out <file>.
Answer: stdout by default, optional --out <file>.

### Q28 Date filters
Question: Should the export support date-range selection?
Alternatives:
- Full dataset by default; optional --from and --to
- Full dataset only
- Require --from and --to
- Single day via --date
Recommendation: Full dataset by default; optional --from and --to.
Answer: Full dataset by default; optional --from and --to.

### Q29 Date format
Question: How should the candle date be represented in JSON?
Alternatives:
- ISO date YYYY-MM-DD
- RFC 3339 midnight UTC timestamp
- Unix epoch seconds
- Both date and timestamp fields
Recommendation: ISO date YYYY-MM-DD.
Answer: ISO date YYYY-MM-DD.

### Q30 Gaps
Question: How should days without trades be reported by the export?
Alternatives:
- Include a gaps array in the export metadata
- Print gaps to stderr as warnings
- Separate gap-report command
- Only include gaps when they exist
Recommendation: Include a gaps array in the export metadata.
Answer: Include a gaps array in the export metadata.


## Round

## Round 4

### Q31 Finality
Question: Which Ethereum blocks may contribute to a finalized daily candle?
Alternatives:
- Only finalized blocks
- Latest blocks; repair on reorg
- A fixed number of confirmations
- No reorg handling
Recommendation: Only finalized blocks.
Answer: Only finalized blocks.

### Q32 Qualifying swaps
Question: Which on-chain events count as qualifying trades?
Alternatives:
- All executed WBTC/USDC and WBTC/USDT Uniswap v2/v3 swaps
- Only swaps above a minimum size
- Swaps plus other reserve/oracle events
- All WBTC token transfers
Recommendation: All executed WBTC/USDC and WBTC/USDT Uniswap v2/v3 swaps.
Answer: All executed WBTC/USDC and WBTC/USDT Uniswap v2/v3 swaps.

### Q33 Trade size filter
Question: Should there be a minimum qualifying trade size?
Alternatives:
- No minimum; include every qualifying swap
- Configurable minimum, default $100 equivalent
- Fixed minimum of $1,000 equivalent
- Statistical outlier filter
Recommendation: No minimum; include every qualifying swap.
Answer: No minimum; include every qualifying swap.

### Q34 Trade ordering
Question: How should trades be ordered within a UTC day for open and close?
Alternatives:
- Block number, transaction index, then log index
- Block timestamp only
- Arrival order in the S3 dump
- Per-venue first/last, then combine
Recommendation: Block number, transaction index, then log index.
Answer: Block number, transaction index, then log index.

### Q35 Pool configuration
Question: How should WBTC/stablecoin token and pool addresses be determined?
Alternatives:
- Versioned config with known WBTC, USDC, USDT and Uniswap v2/v3 pool addresses
- Discover pools from factory events
- Both config and discovery
- Hard-code addresses in the program
Recommendation: Versioned config with known WBTC, USDC, USDT and Uniswap v2/v3 pool addresses.
Answer: Versioned config with known WBTC, USDC, USDT and Uniswap v2/v3 pool addresses.

### Q36 Provenance
Question: What provenance should the store keep for each daily candle?
Alternatives:
- First/last trade refs, source partition/version, and algorithm version
- Source partition/version only
- No provenance; candle values only
- Full raw swap set per candle
Recommendation: First/last trade refs, source partition/version, and algorithm version.
Answer: First/last trade refs, source partition/version, and algorithm version.

### Q37 Raw data
Question: Should the project retain decoded swaps or raw S3 data after building candles?
Alternatives:
- Daily candles only; re-read S3 for corrections
- Keep all decoded swaps
- Keep raw S3 files
- Keep decoded swaps for the rolling correction window only
Recommendation: Daily candles only; re-read S3 for corrections.
Answer: Daily candles only; re-read S3 for corrections.

### Q38 S3 access
Question: How should the project authenticate to the S3 dump?
Alternatives:
- Public anonymous read-only
- Standard AWS credential chain / IAM role
- Explicit keys from environment variables
- Assume a configured role
Recommendation: Public anonymous read-only.
Answer: Public anonymous read-only.

### Q39 Failure handling
Question: What should happen when the daily job fails or the source is corrupt?
Alternatives:
- Log, leave the day pending, retry next run; alert after repeated failures
- Retry with backoff within the run, then alert
- Fail immediately and alert
- Ignore and continue
Recommendation: Log, leave the day pending, retry next run; alert after repeated failures.
Answer: Log, leave the day pending, retry next run; alert after repeated failures.

### Q40 Configuration
Question: Where should project settings such as schedule, contract addresses and filters live?
Alternatives:
- Versioned project config file, secrets from environment
- drocer.toml only
- Environment variables only
- Hard-coded constants
Recommendation: Versioned project config file, secrets from environment.
Answer: Versioned project config file, secrets from environment.


## Round

## Round 5

### Q41 Command name
Question: What should the export CLI command be named?
Alternatives:
- export-wbtc-ohlc
- export-wbtc-usd-ohlc
- export-json
- Another name
Recommendation: export-wbtc-ohlc.
Answer: export-wbtc-ohlc.

### Q42 Metadata
Question: Which metadata fields should the JSON export carry?
Alternatives:
- schemaVersion, symbol, interval, timezone, generatedAt, source, algorithmVersion, gaps, candles
- schemaVersion, symbol, interval, timezone, generatedAt, gaps, candles
- Minimal: symbol, interval, timezone, candles
- No metadata; candles only
Recommendation: schemaVersion, symbol, interval, timezone, generatedAt, source, algorithmVersion, gaps, candles.
Answer: schemaVersion, symbol, interval, timezone, generatedAt, source, algorithmVersion, gaps, candles.

### Q43 Deployment
Question: Where should the project run and keep its Drocer data directory?
Alternatives:
- Single always-on host with a persistent data directory
- AWS EC2/ECS with a persistent volume
- Container with an ephemeral store rebuilt from S3
- Managed serverless with an external database
Recommendation: Single always-on host with a persistent data directory.
Answer: Single always-on host with a persistent data directory.

### Q44 Testing
Question: What testing approach should the project have?
Alternatives:
- Unit tests on synthetic swaps plus a golden sample from a real date range
- Unit tests only
- Golden sample only
- No automated tests
Recommendation: Unit tests on synthetic swaps plus a golden sample from a real date range.
Answer: Unit tests on synthetic swaps plus a golden sample from a real date range.

### Q45 Cross-check
Question: Should validation compare the output with an external price reference?
Alternatives:
- No external dependency; a small manual cross-check
- Automated comparison with an external price source
- No external validation at all
- Independent on-chain implementation as oracle
Recommendation: No external dependency; a small manual cross-check.
Answer: No external dependency; a small manual cross-check.

### Q46 Acceptance
Question: What must be true for #0002 to be considered done?
Alternatives:
- Backfill from first qualifying trade to latest complete UTC day; idempotent daily job; JSON CLI; tests and docs
- Backfill plus daily job only; defer CLI
- CLI export only on a limited date range
- Other
Recommendation: Backfill from first qualifying trade to latest complete UTC day; idempotent daily job; JSON CLI; tests and docs.
Answer: Backfill from first qualifying trade to latest complete UTC day; idempotent daily job; JSON CLI; tests and docs.

### Q47 Out of scope
Question: What is explicitly out of scope?
Alternatives:
- No web UI/API, no real-time data, no other assets or chains, no trading
- Also no documentation beyond the README
- Include a minimal HTTP API
- Other
Recommendation: No web UI/API, no real-time data, no other assets or chains, no trading.
Answer: No web UI/API, no real-time data, no other assets or chains, no trading.

### Q48 Documentation
Question: What documentation should be delivered?
Alternatives:
- README with setup, data model, CLI usage, S3 layout and scheduling; plus a data dictionary
- README only
- Minimal comments only
- Full operations runbook and API reference
Recommendation: README with setup, data model, CLI usage, S3 layout and scheduling; plus a data dictionary.
Answer: Full operations runbook and API reference.

### Q49 Classification
Question: How should #0002 be classified for the changelog?
Alternatives:
- epic
- story
- task
- docu
- tech-debt
Recommendation: epic.
Answer: epic.

### Q50 Final check
Question: Are there any remaining constraints or corrections before the questionnaire is closed?
Alternatives:
- No additional constraints; the answers above are complete
- I want to add a constraint
- I want to revisit an earlier answer
- Pause refinement; do not finalize yet
Recommendation: No additional constraints; the answers above are complete.
Answer: The AWS S3 dump is huge; favour a stream-based/partial-processing approach. Provide a progress bar with ETA for job completion (for both, the initial bootstrap load and the daily update).


## Round

## Round 6

### Q51 Streaming unit
Question: What unit should the backfill and daily update stream and checkpoint?
Alternatives:
- One UTC date partition at a time, streaming within it
- One S3 object at a time
- Fixed-size block or log chunks across partitions
- One UTC date partition fully in memory
Recommendation: One UTC date partition at a time, streaming within it.
Answer: One UTC date partition at a time, streaming within it.

### Q52 Partial dates
Question: What should happen if a job stops partway through a UTC date?
Alternatives:
- Do not mark the date complete; resume from its checkpoint or reprocess the date
- Mark the date complete with partial data
- Keep a temporary partial candle
- Discard all progress and restart the job
Recommendation: Do not mark the date complete; resume from its checkpoint or reprocess the date.
Answer: Do not mark the date complete; resume from its checkpoint or reprocess the date.

### Q53 Progress output
Question: Where and when should the progress bar be shown?
Alternatives:
- stderr in an interactive terminal; periodic line logs when non-interactive
- stdout always
- Interactive only; silent in cron
- Always plain line logs, no bar
Recommendation: stderr in an interactive terminal; periodic line logs when non-interactive.
Answer: stderr in an interactive terminal; periodic line logs when non-interactive.

### Q54 ETA basis
Question: What should the ETA estimate be based on?
Alternatives:
- Processed UTC date partitions out of the known total
- S3 bytes/objects read
- Trade rows or log entries processed
- A combination of partitions and bytes
Recommendation: Processed UTC date partitions out of the known total.
Answer: Processed UTC date partitions out of the known total.

### Q55 Progress detail
Question: What should each progress line show?
Alternatives:
- Current date, percent complete, elapsed, rate and ETA
- Also current S3 table/object and bytes
- Percent and ETA only
- Only a spinning indicator
Recommendation: Current date, percent complete, elapsed, rate and ETA.
Answer: Current date, percent complete, elapsed, rate and ETA.

### Q56 JSON output
Question: Should progress or ETA appear in the JSON export?
Alternatives:
- No; CLI progress only on stderr
- Yes; include progress/ETA fields in metadata
- Yes; write a separate progress JSON file
Recommendation: No; CLI progress only on stderr.
Answer: No; CLI progress only on stderr.


## Agreement

- Human: Agree — close the questionnaire with classification epic and the decisions as recorded.
- Agent: questionnaire complete with 56 question(s).
