# Reproducible observation ledger

These are generated outputs. Change the reviewed adapter, configuration or
forecasting code, then run `python -m observatory refresh` (live sources) or
`python -m observatory build` (saved observations). Check them offline with
`python -m observatory check`.

| File | Meaning |
|---|---|
| `current.json` | Source URLs, fetch state and raw response hashes; current evaluator metadata; observation counts and canonical archive hash |
| `observations.json.gz` | All normalized current metric observations, including evidence status, exact metric/cohort, submission identity and source attribution |
| `revisions.jsonl.gz` | Append-only ingestion events; replaced or withdrawn observations retain their previous full record |
| `forecasts.json` | Eight scoped views, three models per view, all assumptions, selected source IDs, numerical curves, bootstrap diagnostics and window sensitivity |
| `transfers.json.gz` | Attributed frontier improvements, scope-preserving derived relationships, and local experiment leads |

Compression uses gzip with a zero timestamp. JSON is UTF-8. Read an archive with
`json.load(gzip.open(path, 'rt'))`; the revision file is newline-delimited JSON.
The observation hash is SHA-256 of sorted-key compact JSON, as implemented in
`observatory.sync.canonical`. `load_ledger` checks the hash and row count before
any forecast is built.

A hash-checked write-ahead transaction publishes the three ledger files with the
manifest last. Loading after an interrupted publication completes that pending
transaction; an interrupted preparation leaves the preceding ledger readable.
Unverified pending bytes fail closed. Temporary transaction files are ignored by
Git and removed after successful publication. Derived forecasts can then be
reproduced with `build`; `check` refuses a stale or mismatched derived file.

`record_key` identifies an upstream submission and metric; `observation_id`
identifies that record's current content. A review, correction, rejection or
withdrawal can change a historical frontier. Fetching the same record again does
not create progress. The `date` is when its qualifying evidence was published,
not when this repository fetched it. Old evaluator cohorts remain in the archive
and contextual plots, but are excluded from a current-cohort fit.

The forecast replays currently valid records at their evidence dates. It is not
a reconstruction of what a reader would have believed on each historical day;
earlier review states may not be exposed by the upstream API. Since this
observatory began collecting, the revision log preserves observed changes.

Raw HTTP responses are content-hashed in the local `.observatory-cache`, outside
Git. The ledger contains scalar metadata and attribution, not executable
submissions or reproduced claim manuscripts. Raw hashes document fetched bytes;
they do not independently certify an upstream result. A failed or partial source
refresh preserves its previous complete records and marks the report stale.

No imported result directly changes the local benchmark leaderboard. Read
[transfer rules](../../docs/TRANSFER_POLICY.md),
[source interpretation](../../docs/OBSERVATORY_SOURCES.md), and
[forecast assumptions](../../docs/FORECAST_METHOD.md) before comparing scores.
