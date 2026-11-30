# Refreshing and using the observatory

The generated [current report](../OBSERVATORY.md) contains the latest observations,
figures, scenario results and transfer opportunities. This page documents the
workflow; edit configuration or source logic rather than generated reports.

## Commands

```bash
python -m pip install -r requirements-observatory.txt
python -m observatory refresh
python -m observatory build
python -m observatory check
```

`refresh` fetches configured public API metadata, reconciles revisions and
withdrawals, and rebuilds outputs. Failed or incomplete fetches preserve prior
evidence and report partial status. Upstream code is never executed.
`build` regenerates from the committed compressed ledger without networking.
`check` verifies its identity and reproduces saved forecasts and transfer
classifications. `status` prints the manifest and source state.

Try a separate scenario without overwriting published artifacts:

```bash
mkdir -p local-results
cp observatory/config.json local-results/scenario.json
cp -R observatory/data local-results/scenario-data
python -m observatory build --config local-results/scenario.json \
  --data-dir local-results/scenario-data --output local-results/figures \
  --report local-results/OBSERVATORY.md --no-plots
```

Edit the copied [configuration](../observatory/config.json) as needed. `--no-plots`
needs no plotting dependencies. `--as-of YYYY-MM-DD` changes the scenario anchor;
it does not reconstruct historical review decisions that the source no longer
exposes. `refresh --snapshot PATH` reuses a saved collection envelope.

## Read the scenarios

Configuration defines eight views: separate exploratory/human views for
production secp256k1 work, 39-round SHA cost and maximum SHA rounds under a fixed
cost ceiling; a quantum point-addition proxy; and full SHA256d preimage coverage.
Units, thresholds and claim scope accompany every view.

All three continuation models are shown: constant rate, acceleration and jerk.
The default recent window is 90 days, with 30-day, 180-day and all-history
sensitivity. Unidentifiable derivatives fall back to zero explicitly. With
enough intervals, 1,000 moving-block bootstrap draws provide conditional bands;
otherwise that uncertainty remains unestimated. Flat progress can yield no
finite crossing. The absent preimage feed uses a declared generic baseline and
zero observed pace, not an exhaustive conclusion about cryptanalysis.

Compare matching evaluator/cost cohorts and evidence tiers. ECDSA.Fail's legacy
history carries an explicit evaluator-comparability assumption. Older accepted
CurveSmash evidence remains context when the current evaluator has no accepted
points. Round coverage, analytical work and quantum components answer different
questions; inspect the [transfer conditions](TRANSFER_POLICY.md) before reusing them.

## Outputs and contributions

`observatory/data/` holds the readable manifest, compressed observations and
revision history, forecasts and transfer queue. `docs/observatory/` holds figures
and supporting reports; root `OBSERVATORY.md` is generated. The six-hour GitHub
refresh commits these paths only. Raw response caches are local working evidence.

Add adapters through reviewed code and fixture tests for version changes,
duplicates, missing evidence and withdrawals. Preserve source URLs, attribution
and artifact hashes. A new qualifying upstream result can automatically update
its external metric and derived relationship; importing executable code or
promoting a local benchmark result still requires the separate
[contribution process](../CONTRIBUTING.md).
