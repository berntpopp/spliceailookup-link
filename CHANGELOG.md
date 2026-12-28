# Changelog

All notable changes to `spliceailookup-link` are documented here. This project
adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [4.4.4] - 2026-12-28

### Changed

- Migrated `docker/docker-compose.npm.yml` to GeneFoundry Deploy Contract Standard v1:
  literal project name (`spliceailookup-link`), unified
  `${GF_IMAGE:-${SPLICEAILOOKUP_LINK_IMAGE}}` image reference, and external proxy network
  only (dropped single-service internal network).

## [4.4.3] - 2026-12-23

### Fixed

- Headlines, the minimal-mode `gene` and the combined `gene` name the transcript that carries the reported maximum delta. They used the first transcript, so a variant over two genes (or `transcripts='all'`) could read "no predicted splicing impact" beside a high score, or name the unaffected gene.
- Overlapping genes with identical scores are no longer merged into one transcript block, which dropped the second gene.
- A slow upstream failure no longer uses up the local queue budget: retries were refused as "Local concurrency limit saturated" although a slot was free.
- A non-JSON or non-object HTTP 200 body is reported as `upstream_unavailable` (retryable), not as invalid caller input.
- `_meta.cache` reports a refetch after cache expiry or eviction as a `miss`; it was reported as a warm `hit`.
- An Ensembl fault in the nearest-transcript lookup is no longer cached for 24 hours.

### Changed

- Refreshed `uv.lock` and the CodeQL action pins.

## [4.4.2] - 2026-12-03

### Changed

- Updated `python:3.14-slim` base image digest and pinned container `app` UID/GID to `999:999` in `docker/Dockerfile`; tightened `.dockerignore` build context exclusions.
- Removed unused runtime dependencies (`orjson`, `gunicorn`).
- Updated vendored conformance checks for RFC 3339 UTC-Z timestamps, split CI static checks (`lint-all`) from coverage runs, pinned `uv` cache/version in the conformance workflow, and added workflow timeouts in `security.yml`.

## [4.4.1] - 2026-11-26

### Fixed

- `_meta.next_commands` and `fallback_args` no longer carry the caller's unvalidated input (GTS-CORE-TXT-04): on an invalid, not-found or ambiguous variant, `predict_spliceai`, `predict_pangolin` and `predict_splicing` forward the variant to `resolve_variant` only after it parsed into a normalized coordinate, rsID or strict HGVS form; otherwise the only step is `get_server_capabilities`. The ambiguous-variant fallback message no longer interpolates the input.

## [4.4.0] - 2026-11-26

### Added

- Response-Envelope v1.2 provenance: every successful data result carries `_meta.source`
  (`spliceai`, `pangolin`, or `ensembl_vep` for `resolve_variant`), `_meta.data_version`
  (`live`; the upstreams publish no release identifier) and `_meta.retrieved_at` (UTC). The
  fetch time is cached with the payload, so a cache hit reports the original upstream fetch;
  a call with several fetches reports the oldest.
- `_meta.elapsed_ms` on every envelope (Response-Envelope v1, section 4), and
  `_meta.request_id` on the unknown-tool error.

### Deprecated

- `_meta.timing.elapsed_ms` is a copy of `_meta.elapsed_ms` and will be removed in the next
  minor release.

### Tests

- Every data tool result is validated against the published envelope JSON Schema v1.2.0,
  vendored with a pinned SHA-256 (`tests/conformance/envelope-v1.2.schema.json`).
- Re-vendored the behaviour gate, which now checks the provenance rule.

## [4.3.4] - 2026-11-22

### Fixed

- An outbound HTTP-policy rejection (a redirect to a non-allowlisted or non-https
  URL, redirect exhaustion, or an oversized body) is now a named, non-retryable
  `upstream_unavailable` error with `error_subtype: upstream_policy` and a fixed
  per-reason message, instead of `internal` "Internal error: DisallowedURLError".
  The rejected scheme/host/port and reason are logged at WARNING (never path or
  query). Batch items now retry only when the envelope says `retryable`, so a
  policy rejection is not retried in-batch (#122).
- The inner scoring deadline is now 80% of `PREDICT_SOFT_DEADLINE_SECONDS`
  (44 s of 55 s) instead of the same value as the whole-tool deadline, which also
  covers variant prep and Ensembl preflights and so always fired first. The
  descriptive "Scoring exceeded the server's 44s deadline" error now wins; if the
  whole-tool deadline still fires, its message names the deadline instead of the
  bare string `TimeoutError`. The total budget stays 55 s, under the clients'
  60 s MCP timeout (#123).

## [4.3.3] - 2026-11-21

### Fixed

- `genome_build` now accepts the UCSC aliases `hg19` / `hg38` and any casing of
  `GRCh37` / `GRCh38`, normalised to the canonical build before validation, on
  every tool that takes it (`predict_splicing`, `predict_spliceai`,
  `predict_pangolin`, `predict_splicing_batch`, `resolve_variant`, `warmup`).
  The advertised schema enum lists the aliases so schema and runtime agree
  (#120).

## [4.3.2] - 2026-11-19

### Changed

- Dropped MCP background-task support (`task=True`) from `predict_splicing`,
  `predict_spliceai`, `predict_pangolin` and `predict_splicing_batch`; tool
  definitions are now protocol-version independent (no `execution.taskSupport` on
  2025-06-18), so the release-attested definition digest matches what the router
  sees on 2026-07-28. The foreground soft deadline is unchanged; the
  `background_execution` capabilities block, the `fastmcp[tasks]` extra and
  `DOCKET_URL` are removed.

## [4.3.1] - 2026-11-19

- Tool descriptions lead with what each tool returns (D1, Tool-Schema Documentation v1.1).

## [4.3.0] - 2026-11-19

### Fixed

- An unreachable Ensembl REST no longer stalls `predict_*` / `resolve_variant` for 55-185 s
  behind an error that blamed the scoring service. The optional Ensembl pre-checks (REF base,
  transcript overlap, nearest transcript) now use a short timeout
  (`ENSEMBL_PREFLIGHT_TIMEOUT_SECONDS`, default 3) and no retries; they already failed open (#115).
- A failed Ensembl REF/overlap lookup is no longer cached for the 24 h TTL, so the pre-check
  resumes as soon as Ensembl is back.

### Added

- `degraded_mode` on `predict_*` and `resolve_variant` results when the Ensembl pre-check could
  not run, naming Ensembl and stating that scores are unaffected (the scoring service checks
  REF itself).

## [4.2.0] - 2026-11-18

### Fixed

- `_meta.see_also` examples named tools/arguments that do not exist (gtex `search_gtex_genes`,
  uniprot `find_proteins(gene=...)`), and bare names were rewritten by the GeneFoundry gateway
  to non-existent `spliceai_*` tools. Examples now carry the gateway name
  (`gnomad_get_variant_frequencies`, `gtex_search_genes`, `uniprot_find_proteins(gene_symbol=...)`,
  ...), which the gateway leaves untouched (#113).
- `predict_splicing_batch` `next_commands` passed `variant` instead of `variant_id`.

### Added

- Compact-mode `see_also` entries now include `tool` (the callable gateway name).
- Guard test `tests/unit/test_hint_targets.py`: every tool/argument named in a hint template or
  emitted hint must exist in this server's schemas or a pinned sibling-tool parameter set.

## [4.1.0] - 2026-11-18

### Changed

- Upgrade FastMCP 3.4 → 4.2.2 and MCP SDK 1.x → 2.x; supports the 2026-07-28 sessionless
  protocol era alongside the legacy handshake.
- Background tasks now run through the `fastmcp-tasks` SEP-2663 extension
  (`io.modelcontextprotocol/tasks`, registered via `TasksExtension()`); tasks are negotiated only
  on the 2026-07-28 era, legacy-handshake clients get synchronous calls. The capabilities
  `background_execution.how_to` text is updated accordingly.
- Not-found reflection guard Layer 3 ported to the SDK 2 request-handler API; resource/prompt
  backstop errors keep JSON-RPC code -32602.

### Security

- MCP SDK 2 echoes an unknown JSON-RPC method name in the METHOD_NOT_FOUND `data`; a lowlevel
  middleware now strips it (both eras), and the log scrub covers `mcp.server.runner`.

### Deploy notes

- Task backend is still `FASTMCP_DOCKET_URL` (default `memory://`).

## [4.0.14] - 2026-11-13

### Changed

- Release built with genefoundry-router v0.10.17 reusable workflows (recovery/attestation fixes).
- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.17 (`2cd86e3`), picking up the release recovery-path platform fix (v0.10.14), `validate-config` applying the evidence assembler's data predicate (v0.10.16), and recovery attestation verification, the GHCR tag race and partial-rerun evidence lookup fixes (v0.10.17).

## [4.0.13] - 2026-11-11

### Security

- Fleet dependency sweep: fastmcp 3.4.11 (floor >=3.4.10), joserfc 1.8.0, opentelemetry-api 1.45.2,
  filelock 4.2.10, virtualenv 21.15.6 (Dependabot alerts 24-52); full `uv lock --upgrade`.
- GitHub Actions: setup-python v7.1.0, setup-uv v10.3.3, codeql-action v4.39.1.

## [4.0.12] - 2026-10-28

### Fixed

- Re-release of 4.0.11: pin the router reusable workflows to genefoundry-router v0.10.10, whose
  refreshed control ledger lets the container release pass "Enforce fleet release controls" (4.0.11 was
  tagged but never published).

## [4.0.11] - 2026-10-28

### Security

- Authlib 1.9.1 (CVE-2026-96760 critical, CVE-2026-114615/114616 high) and dnspython 2.9.0
  (CVE-2026-114605 high); both transitive, lock-only bump.

## [4.0.10] - 2026-10-20

### Security

- certifi 2026.10.19: drops emSign root CAs whose intermediate CA keys were compromised (critical).

### Changed

- Unify on Python 3.14 (`requires-python`, ruff/mypy targets, CI single-version matrix,
  router reusable workflows v0.10.5); cancel superseded PR runs; Dependabot no longer
  proposes Python minor jumps.

## [4.0.9] - 2026-10-20

### Security

- Fix Dependabot alert for `mcp` (fixed in 1.30.0): raise the floor to `mcp[cli]>=1.30.0`.

### Changed

- Consolidated Dependabot updates: `mcp` 1.30.0, `fastapi`, `pydantic`, `pydantic-core`, `pydantic-settings`, `typer`, `ruff`, `mypy`, `orjson`, `async-lru`, `pre-commit`, `librt`, `ast-serialize`, `typing-inspection`.
- Pin GitHub Actions: `astral-sh/setup-uv` v10.3.0, `actions/upload-artifact` v7.0.2, `github/codeql-action` v4.38.3.
- Pin `genefoundry-router` reusable workflows to v0.10.4.

## [4.0.8] - 2026-10-03

- Update FastAPI and pytest-mock to the current dependency releases.

## [4.0.7] - 2026-10-03

### Security

- Refresh targeted dependency security updates, including PyJWT, and pin reusable container workflows to the verified router v0.9.3 source.

### Changed

- Refresh the digest-pinned Python 3.14 slim base image and update pinned GitHub Actions.

## [4.0.6] - 2026-09-18

### Changed

- Consolidated Dependabot updates: bump `gunicorn` to 26.2.0, `pydantic` to 2.13.5, `typer` to 0.27.2, `ruff` to 0.16.8, and `mypy` to 2.3.1.
- Pin `genefoundry-router` reusable workflows to v0.9.1.
- Pin GitHub Actions: `astral-sh/setup-uv` v10.1.0 and `github/codeql-action` v4.38.0.
- Group Dependabot updates for python-dependencies and github-actions.

## [4.0.5] - 2026-09-02

### Changed

- Deploy: declare the image's numeric uid:gid in docker/docker-compose.npm.yml so the fleet
  controller can deploy the service; a guard test keeps `user` out of the release Compose files.

## [4.0.4] - 2026-08-31

### Changed

- Consolidate current runtime/tooling updates, use router container workflows at v0.8.3,
  refresh the pinned Python base image, and make the production server restart persistent.
- README validation now identifies the Git remote, so an isolated Git worktree validates
  the repository badges correctly.
- Upgrade Debian packages during the image build and remove bootstrap `setuptools` from the
  production virtual environment to remediate fixable OpenSSL and packaging-tool findings.
- Bound Ensembl-backed variant resolution and the full foreground prediction pipeline with an
  in-band, retryable upstream error before an MCP client's behavior-probe timeout, while retaining
  the upstream request timeout and background-task budget.

## [4.0.3] - 2026-08-10

### Security

- Refresh runtime dependencies, including `cryptography` 50.0.0, and remove
  unused vulnerable packaging tooling from the production image.

### Changed

- Refresh pinned CI actions and use the released genefoundry-router v0.7.6
  reusable container workflows.

## [4.0.2] - 2026-07-30

### Changed

- **CI tests the interpreter that actually ships.** The `quality` job now runs
  on a `["3.12", "3.14"]` matrix instead of 3.12 only. `docker/Dockerfile` ships
  `python:3.14-slim`, so until now the test suite was never exercised on the
  interpreter that reaches production — only the image itself was, via
  `container-ci`/`conformance`. A 3.14-only stdlib or typing regression would
  have shipped uncaught. 3.12 stays in the matrix because it is the declared
  `requires-python` floor; dropping it would make that floor a false claim. The
  coverage gate still runs once (on 3.14, push to `main`).
  `requires-python`, ruff `target-version` and mypy `python_version` are
  deliberately unchanged at 3.12.
- **The matrix is forced with `UV_PYTHON`, not just `setup-python`.** `uv`
  resolves its interpreter from `.python-version` (pinned to 3.12 for local dev)
  *before* it consults `PATH`, so `actions/setup-python` alone does not move it:
  both legs would have built a 3.12 environment and the "3.14" leg would have
  tested the floor twice — green, and meaningless. The job now exports
  `UV_PYTHON: ${{ matrix.python-version }}`, which outranks `.python-version`
  and applies to every `uv run` inside `make ci-local`.
- **New guard `tests/unit/test_ci_python_matrix.py`.** Pins the matrix against
  `pyproject.toml`'s floor and the Dockerfile's `FROM python:<x.y>-slim`, so a
  base-image bump that is not mirrored into CI fails instead of silently
  re-opening the blind spot.

## [4.0.1] - 2026-07-30

Dependency-supply-chain maintenance. This repository had **no
`.github/dependabot.yml`**, so its Python dependencies, GitHub Actions and Docker
base image had never been auto-bumped — the "0 open Dependabot PRs" signal was the
absence of a watcher, not health. This release establishes the watcher and sweeps
the drift it had been hiding.

### Added

- `.github/dependabot.yml` — fleet-standard coverage for four ecosystems: `uv` at
  `/`, `github-actions` at `/`, and `docker` + `docker-compose` at `/docker`. Weekly
  Monday, Europe/Berlin, staggered 04:00/04:15/04:30/04:45, limit 5 PRs each,
  commit-message prefixes `deps` (uv/docker) and `ci` (actions).

### Changed

- Refreshed the whole lock (`uv lock --upgrade`): 39 packages moved. Notable direct
  dependencies — `fastapi` 0.136.3 → 0.141.1, `uvicorn` 0.49.0 → 0.52.0,
  `mcp` 1.28.1 → 1.29.0, `fastmcp` 3.4.4 → 3.4.5, `typer` 0.26.7 → 0.27.0,
  `mypy` 2.1.0 → 2.3.0, `pytest` 9.0.3 → 9.1.1, `ruff` 0.15.16 → 0.16.0.
- Raised `mcp[cli]` floor to `>=1.28.1`. The lock already pinned a fixed `mcp`, but
  the old `>=1.27.0` floor still *permitted* a fresh resolve to land on a release
  vulnerable to GHSA "WebSocket server transport does not support Host/Origin
  validation". The floor now makes that resolve impossible.
- Raised `fastmcp[tasks]` floor to `>=3.4.5` and `pytest` floor to `>=9.1.1`,
  keeping the repo's floor-tracks-lock convention for those pins.
- Ruff config now uses `select` instead of `extend-select` with the identical rule
  list. Ruff 0.16.0 grew its implicit default rule set from 59 to 413 rules, so
  `extend-select` would have silently inherited ~350 unopted rules. The pinned list
  already supersets ruff's pre-0.16 default (E4/E7/E9 + F), so enforced lint policy
  is byte-identical to what this repo has always enforced.
- Docker base image re-pinned to the current `python:3.14-slim` digest
  (`sha256:cea0e604…`, was `sha256:b877e50b…`).
- GitHub Actions bumped and re-pinned by SHA: `actions/checkout` v7.0.0 → v7.0.1
  (and the stale v6.0.3 pin in `container-security.yml` brought onto the same
  version as the rest of the fleet), `actions/setup-python` v6 → v7.0.0,
  `astral-sh/setup-uv` v8.2.0 → v9.0.0.
- Synced the generated `CITATION.cff` `version:` line (3.0.8 → 4.0.1); the file is
  otherwise centrally regenerated by genefoundry-router and is not hand-edited.

## [4.0.0] - 2026-07-15

MCP contract-hardening (fleet-wide sweep). The server now passes the fleet's
**Behaviour Conformance v1** gate (0 fail, 0 UNGATED); the vendored probe is wired
into CI so it can never silently regress.

### Changed

- Re-vendored the behaviour conformance gate from genefoundry-router `56db958`
  (`docs/conformance/behaviour.py` blob `c69801687`) so live MCP contract checks
  treat not-found example probes as inconclusive and keep empty auxiliary objects from hiding counted rows.

- **BREAKING (wire error taxonomy): `error_code` is now the closed six-value fleet
  enum** `{invalid_input, not_found, ambiguous_query, upstream_unavailable,
  rate_limited, internal}` (Response-Envelope Standard v1). The finer classifications
  the server used to emit on the wire — `validation_failed`, `ref_mismatch`,
  `ambiguous`, `build_mismatch`, `unsupported_contig`, `internal_error` — are no longer
  wire codes. They now map onto the canonical enum (all six mapped values above are
  `invalid_input` except `ambiguous`→`ambiguous_query` and `internal_error`→`internal`)
  and are preserved **additively** on the same envelope under a new `error_subtype`
  field, so no diagnostic detail is lost. A client that only ever needed to know a call
  failed, or that branched on the closed enum, is unaffected; a client that branched on
  the old finer strings must read `error_subtype`. The capabilities/reference resources
  and the batch semantics prose were updated to match (canonical `error_codes` list plus
  a separate `error_subtypes` section). Normalisation happens at the single error
  **egress** (`error_tool_result`), so every path — including a raw `McpToolError` whose
  hand-built payload never passed through the classification helpers — is guaranteed to
  emit a canonical code on the wire.
- Batch per-item error envelopes carry the same `error_subtype` when present, mirroring
  the single-call envelope.

### Added

- Every `predict_splicing_batch` input property now carries a `description`, and its
  required `variant_ids` array carries an array-form `examples` value
  (Tool-Schema Documentation Standard v1). Previously the tool could not be behaviourally
  probed at all (reported UNGATED); it is now fully gated.
- Vendored `tests/conformance/behaviour.py` + `test_behaviour_v1.py` (byte-identical to
  the router's Behaviour Conformance v1 gate) and a "Run behaviour probe" step in
  `conformance.yml`.

### Removed

- The advisory `outputSchema` is no longer published on any tool (`output_schema=None`),
  and `FastMCP(dereference_schemas=False)` avoids inlining `$defs` at every use site
  (Tool-Surface Budget Standard v1). No `structuredContent` is lost — every tool returns
  a dict envelope. Advertised tool surface drops from ~4,223 to ~4,072 tokens with the
  `outputSchema` share going from 7% to 0% and input-property documentation from 88% to
  100%.

## [3.0.8] - 2026-07-14

### Changed

- **The NPM deployment pulls the released image instead of building from source.**
  `docker/docker-compose.npm.yml` carried `build:`, so a deploy rebuilt the image on the
  server even though CI had already published an attested, digest-addressable image to
  GHCR — the published image was never consumed. The overlay now requires
  `SPLICEAILOOKUP_LINK_IMAGE` pinned to a digest and fails closed when it is unset.
  Nothing else changed: `container_name`, the Compose project name, the healthcheck,
  networks, `expose` and `command` are all preserved, so the deployed topology is
  untouched. Research use only.

## [3.0.7] - 2026-07-13

### Fixed

- Re-pin the reusable container CI and container release callers to the corrected
  GeneFoundry container release standard, which fixes latent defects in the shared
  release pipeline (notably GHCR authentication before the version alias is
  pushed). No runtime behaviour change. Research use only.

## [3.0.6] - 2026-07-13

### Added

- Adopt the GeneFoundry container release standard with SHA-pinned reusable
  container CI/release callers, release metadata, digest-only production Compose,
  and complete OCI image labels. Research use only.

### Changed

- **Container port is now `8000`**, aligning with the GeneFoundry fleet standard
  (every `-link` container listens on `8000`; the HOST port stays the tunable).
  The image `ENV`/`EXPOSE`/`HEALTHCHECK`/`CMD`, the base Compose service, and the
  production overlay all move from container port `8603` to `8000`. Local dev is
  unchanged: the base Compose still publishes `127.0.0.1:8603` on the host (it
  now maps `8603 -> 8000`), and the host-side CLI default (`make dev`) still
  binds `8603`. This is what the self-contained NPM overlay already did.

## [3.0.5] - 2026-07-12

### Security

- Adopted the canonical outbound HTTP Policy v1 for configured SpliceAI,
  Pangolin, and Ensembl origins. Redirect hops are validated against the
  configured origins, decoded response bodies have bounded reads, and policy
  failures use fixed, identifier-free errors. The production client is bound to
  the shared conformance suite. Research use only.

## [3.0.4] - 2026-07-11

### Security

- **Security (defense in depth): guard the FastMCP-core not-found reflection
  surface. FastMCP core echoes the caller's OWN requested tool name / resource
  URI / prompt name back to the caller and to logs BEFORE backend middleware
  runs. A new `NotFoundGuard` middleware preflights the tool name (unknown ->
  fixed name-free `not_found` envelope) and fixes the `on_read_resource`
  boundary; a protocol-handler backstop covers the unknown-tool return path and
  the unknown-prompt surface; a validation-log scrub filter neutralizes the
  FastMCP/MCP-SDK records ("Handler called", "Tool cache miss for", "Failed to
  validate request") that would echo the caller-supplied name/URI (and its
  control/zero-width/bidi/NUL code points) into a log sink. Caller
  self-reflection surface; research use only.**

## [3.0.3] - 2026-07-11

### Security

- **Security (defense in depth): caller-visible error messages are sanitized of
  control/zero-width/bidi/NUL code points; upstream SpliceAI/Ensembl/scoring
  error bodies are no longer echoed; the arg-validation frame redacts unexpected
  argument names; the recent-error telemetry sink is sanitized. Research use
  only.**

## [3.0.2] - 2026-07-11

### Security

- **Re-enabled FastMCP 3.4.4 strict Host/Origin protection** with configurable
  allowlists (`ALLOWED_HOSTS` / `ALLOWED_ORIGINS`). Deploy prerequisite: set the
  proxied public host in `ALLOWED_HOSTS` or router federation will 421.
- **Fixed FastMCP 3.4.4 `ValidationError` handling** (regression from the
  3.2 → 3.4.4 upgrade).

## [3.0.1] — 2026-07-07

### Security

- **Base `docker-compose.yml` now loopback-binds its published host port**
  (`127.0.0.1:${SPLICEAILOOKUP_LINK_HOST_PORT:-8603}:8603`). Copying the base
  compose to a server previously bound `0.0.0.0`, which bypasses the host
  firewall and would publish the unauthenticated backend on the public IP.
  Production continues to reach the container only via the reverse proxy
  (`prod`/`npm` overlays drop the port with `ports: !reset []`). Added a unit
  guard (`tests/unit/test_docker_compose_loopback.py`) asserting every published
  base-compose port is loopback-bound.

## [3.0.0] — 2026-07-03

### Changed — adopted the ratified GeneFoundry Response-Envelope Standard v1 (BREAKING)

**Response shape changed for every tool** (pre-alpha, no shims): single-item
tools (`predict_spliceai`, `predict_pangolin`, `predict_splicing`,
`resolve_variant`, `get_server_capabilities`, `warmup`) now nest their domain
payload under a `result` object (`{"success": true, "result": {...}, "_meta": {...}}`)
instead of returning the fields flat at the top level next to `success`/`_meta`.
`predict_splicing_batch` is unchanged (it already returned the SS1 collection
frame: a `results` array plus sibling `count`/`summary`/`summary_top_variant`).

- **Errors are now delivered in-band, reversing v2.2.0**: a failing tool call
  returns a normal MCP result with `isError: true` **and** the flat error
  envelope (`error_code`, `message`, `retryable`, `recovery_action`,
  `fallback_tool`, `next_commands`, `_meta`, ...) present as
  `structuredContent` on that same result, instead of a raised
  `fastmcp.exceptions.ToolError` carrying only a text message. Verified
  against the installed fastmcp 3.4.2: a tool may return a
  `fastmcp.tools.tool.ToolResult(is_error=True, structured_content=...)`,
  which `Tool.convert_result` passes straight through untouched.
- **Typed cold-latency hints**: `predict_spliceai` / `predict_pangolin`
  (`cost_tier: "medium"`, `expected_cold_latency_ms: 30000`),
  `predict_splicing` (`"high"`, `60000`), and `predict_splicing_batch`
  (`"high"`, scaled by submitted item count) now carry these fields in
  `_meta` so a caller can plan for a slow call before it blocks a turn.
- **`execution.taskSupport` was already correctly declared** (via `task=True`
  on the prediction tools, backed by the installed fastmcp 3.4.2
  `Tool.task_config.mode` -> `ToolExecution(taskSupport="optional")` on the
  wire MCP `Tool`); this release adds the `_meta` latency hint alongside it.
- Batch per-item failures are unchanged: they stay embedded in a successful
  `predict_splicing_batch` envelope so one bad variant never fails its
  siblings.

## [2.2.1] — 2026-06-29

### Security — adopted the GeneFoundry Container & Deployment Hardening Standard v1

Added a `docker/docker-compose.prod.yml` hardening overlay (read-only rootfs +
explicit writable tmpfs, `cap_drop: ALL`, `no-new-privileges`, `init`, and
memory/CPU/PID limits; expose-only with `ports: !reset []`), added a
`HEALTHCHECK` to the Dockerfile, digest-pinned the `python:3.14-slim` base image,
added a root `.dockerignore`, added a `container-security` CI workflow (Trivy
scan failing on fixable HIGH/CRITICAL + CycloneDX SBOM artifact), and fixed the
CORS middleware to never pair wildcard origins with `allow_credentials=True`.

## [2.2.0] — 2026-06-16

### Changed — MCP tool errors are now raised, fleet-uniform (`isError: true`)

Tool failures now surface as an **MCP error result** (`isError: true`) carrying
a `fastmcp.exceptions.ToolError`, instead of an in-band `{"success": false, …}`
tool result. This matches the rest of the GeneFoundry `*-link` fleet
(`gtex-link` / `genereviews-link` `error_passthrough`), so a single
gateway/agent error-handling path works across every server.

- The **full structured envelope is preserved**: the `ToolError` message is the
  same compact-JSON body as before (`error_code`, `message`, `retryable`,
  `recovery_action`, `fallback_tool`, `fallback_args`, `recovery`,
  `next_commands`, `_meta`, plus the situational `field_errors` /
  `variant_ids` / `other_build_hint` / `nearest_transcript` / `rate_budget`).
  Clients that consume the structured recovery fields keep working — they now
  read them from the error result's content rather than a success body.
- `ToolError` is passed through `mask_error_details=True` unredacted by design,
  so the structured body always reaches the client.
- **Batch is intentionally unchanged**: `predict_splicing_batch` still returns a
  successful envelope whose per-item failures stay in-band under `results[…]`
  (one bad variant must never fail its siblings). Argument-level failures
  (e.g. an over-cap batch) raise, like every other top-level tool.

Migration: a client that branched on `result["success"] is False` should branch
on the MCP error result (`isError`) and JSON-decode the error content instead.

## [2.1.0] — 2026-06-15

### Added

- Self-contained Docker NPM deployment overlay
  (`docker/docker-compose.npm.yml`) + `.env.docker.example` for deployment
  behind nginx-proxy-manager at `spliceailookup-link.genefoundry.org`.

## [2.0.0] — 2026-06-15

### Breaking — GeneFoundry Logging & CLI Standard v1 (closes #3)

Adopts the fleet-wide **GeneFoundry Logging & CLI Standard v1**. This is a
front-end + logging change only: the **MCP tool surface, services, and
`/health` / `/mcp` endpoints are unchanged**, so the `genefoundry-router`
gateway is unaffected.

**CLI: `argparse` → `typer`.**

- New `spliceailookup_link/cli.py` is a single `typer.Typer(...)` app
  (`no_args_is_help=True`, `rich` output) with commands `serve`, `config
  [--validate]`, `health [--url]`, and `version`. There is **no bare-serve**;
  start the server with `spliceailookup-link serve …`.
- `serve` options: `--transport {unified,http}` (default `unified`), `--host`,
  `--port`, `--mcp-path`, `--log-level`, `--disable-docs`, `--dev`.
- Single console script `spliceailookup-link = "spliceailookup_link.cli:app"`.
  The root `server.py` / `mcp_server.py` scripts and the
  `spliceailookup-link-mcp` entry point are **removed**.

**Logging: stdlib `logging` → `structlog`.**

- `spliceailookup_link/logging_config.py` configures structlog on the canonical
  processor chain (`merge_contextvars → add_log_level → TimeStamper(iso) →
  StackInfoRenderer → format_exc_info → static fields`) and renders **JSON in
  production / `ConsoleRenderer` in dev**, selected by `LOG_FORMAT` (default
  `json`). The `asgi-correlation-id` request id is bound onto every event and
  surfaced as `request_id`.

**Transport / ops.**

- **stdio is removed everywhere** (config Literals, server manager, Docker,
  Makefile, README). Streamable HTTP only; MCP at `/mcp`, health at `/health`.
- Docker `CMD`, the `Makefile` (`dev` / `run-prod`), and the README now invoke
  `spliceailookup-link serve …`.
- New `asgi-correlation-id` dependency. Config drops `MCP_LOG_LEVEL` /
  `STDIO_LOG_LEVEL` and adds `LOG_FORMAT`.

**Migration:** replace `python server.py --transport …` /
`spliceailookup-link --transport …` with `spliceailookup-link serve
--transport …`; drop any `stdio` transport or `spliceailookup-link-mcp` usage
and connect over Streamable HTTP at `/mcp`.

## [1.0.0] — 2026-06-15

### Breaking — GeneFoundry Tool-Naming Standard v1 (closes #2)

Adopts the fleet-wide **GeneFoundry Tool-Naming & Normalization Standard v1** so
this server composes cleanly behind the `genefoundry-router` gateway (mounted under
the namespace token **`spliceai`**; tools surface as `spliceai_<tool>`). No
deprecation aliases — the old argument names are removed immediately.

**Argument renames (fleet canon, Rule 4):**

- `variant` → `variant_id` on `predict_splicing`, `predict_spliceai`,
  `predict_pangolin`, and `resolve_variant`.
- `variants` → `variant_ids` on `predict_splicing_batch`.

`_meta.next_commands` and error `fallback_args` hints now emit the canonical
`variant_id` / `variant_ids` keys so they remain directly callable.

**`response_mode` enum:** now the fleet ladder `minimal | compact | standard |
full` (added `standard`, which behaves as `compact` in this server). `compact`
remains the default.

**Migration:** rename `variant=` to `variant_id=` on `predict_splicing`, and
rename `variants=` to `variant_ids=` on `predict_splicing_batch`.
Tool names are unchanged (`predict_*`, `resolve_variant`,
`get_server_capabilities`, `warmup`).

### Notes

- Tool names were already unprefixed `verb_noun` snake_case and within the length
  budget. Per issue #2 (resolution A), `predict` is part of this server's
  canonical verb set (ML splice-score inference); the `ops`-tagged `warmup`
  utility is exempt from the verb rule.
- `serverInfo.name` remains the stable identity `spliceailookup-link`; the gateway
  namespace token `spliceai` is now documented in the README (Rule 5).
- CI guard added: `tests/unit/test_tool_names.py` asserts every registered tool
  name matches `^[a-z0-9_]{1,50}$`, starts with a canonical verb (or is
  `ops`-tagged), does not self-prefix `spliceai_`, and that the variant argument
  and `response_mode` enum follow the fleet canon (Rule 8).
