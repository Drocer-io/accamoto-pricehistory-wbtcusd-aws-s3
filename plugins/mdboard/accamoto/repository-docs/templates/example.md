# WBTC/USD daily candles from Ethereum swap logs

This Drocer project reads Ethereum logs from the AWS Public Blockchain Data dataset and exports daily WBTC/USD open, high, low and close prices as JSON. Each day uses UTC. The configured pools determine which trades contribute. A day without qualifying trades can have no candle.

## Check the local reader

From the repository root, use Bash and a Drocer build supporting the project's Parquet reader and command resolution. The script grants filesystem and network capabilities and selects a local fixture.

```sh
bash tests/integration/source_fixture.sh
```

The integration test expects this success line.

```text
source fixture ok: objects=1 rows=2
```

The reader found one synthetic Parquet object containing two rows. This checks the input format. It leaves live S3 access, swap decoding and candle accuracy untested. If the check fails, confirm that Drocer is on PATH and compare the fixture against the checksum in `tests/fixtures/README.md`.

## Interpret a real day

The scan documented in `docs/golden-sample.md` found 13 logs at configured pool addresses on 1 July 2020, including five with a Swap topic. On 5 May 2020 the scan found no matching pool logs. Treat that missing candle separately from a zero price. Check source completeness before attributing a gap to trading activity.

## Choose a next step

- Consumers can look up fields and provenance in `docs/api-data-dictionary.md`.
- Operators can check scheduling and recovery in `docs/operations-runbook.md`.
- Contributors can inspect the assertion in `tests/integration/source_fixture.sh`.

---

**Editorial directions for the author.** This excerpt is a template inside the package. Convert the path labels to relative links when moving it to the root. Preserve the existing setup requirements, configuration details, export examples and known limitations. Keep one export example near the real-day explanation and explicitly require populated storage. Move detailed job procedures into the existing runbook and link them. Replace transient batch status with tested capabilities. Recheck all observations before publishing.
