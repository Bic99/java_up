# Golden master provenance

Captured: 2026-12-20
Legacy source commit: 127ddf74545cefdebbc61d91ebb63906f3353ec8
Build: `harness/build_legacy.sh` (see its header — a plain build fails)
JDK: Picked up JAVA_TOOL_OPTIONS: -Djavax.net.ssl.trustStore=/etc/ssl/certs/java/cacerts -Djavax.net.ssl.trustStoreType=JKS -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=37961 -Dhttp.nonProxyHosts=localhost|127.0.0.1|::1|127.*|0.*|::|169.254.*|api.anthropic.com|api-staging.anthropic.com|api-pr-preview.anthropic.com|mcp-proxy.anthropic.com|mcp-proxy-staging.anthropic.com|registry.npmjs.org|jsr.io|npm.jsr.io|pypi.org|files.pythonhosted.org|index.crates.io|proxy.golang.org|host.docker.internal|10.*|172.16.*|172.17.*|172.18.*|172.19.*|172.20.*|172.21.*|172.22.*|172.23.*|172.24.*|172.25.*|172.26.*|172.27.*|172.28.*|172.29.*|172.30.*|172.31.*|192.168.*|100.64.0.0/10|*.svc.cluster.local|*.svc.cluster.local -Djdk.http.auth.tunneling.disabledSchemes= -Djdk.http.auth.proxying.disabledSchemes=
Parameter grid: BLOSUM62 10.0/0.5, 10.0/1.0, 12.0/2.0; BLOSUM50 10.0/0.5

68 captured outputs across 17 cases (16 original + `star-residue`).

Legacy jar: `legacy/jaligner.jar`, SHA-256 `15a8682b7b2041b3e9f72b41e263a1bda48f7df3571897d2ee65cd5ba3141a88`.
Command per capture: `harness/run_jaligner.sh corpus/<case> <matrix> <open> <extend> corpus/<case>/expected/jaligner-<matrix>-<open>-<extend>.txt`
(runs the `Drive` class from `build/legacy-classes`, built from the commit above).

`star-residue` (added after the first capture, same build and commit): ADR 0008's own
example, `ACD*FGHIK` vs `ACDEFGHIKLMNPQRSTVWY`, the only corpus case containing `*`.
Captured scores: 44.0 (BLOSUM62, all three gap settings), 58.0 (BLOSUM50). 44.0 matches the
figure ADR 0008 quotes; scoring `*` as 0.0 would give 48.0.

**Never edit a file under `expected/`.** If a value looks wrong, that is a
finding to escalate, not a number to correct. Regenerate with
`harness/crosscheck_sweep.sh` only after rebuilding from the same commit.

`LEGACY_FAILED=1` in a captured file means the jar threw; the exception text
follows. That is the captured behaviour for that input, not a capture error.

`residue-j-o` (ADR 0007): **no legacy reference.** The original's `SequenceParser` rejects `J` and `O`,
so there is no jar score, no `expected/` directory and no EMBOSS comparison; `meta.json` carries
`no_legacy_reference`. `tests/golden` checks the port's specified behaviour instead: both bundled
matrices lack J/O, so it must raise `UnknownResidueError`. The "matrix that defines J/O accepts them"
half of ADR 0007 is a unit test (needs a custom matrix), not a corpus case.
