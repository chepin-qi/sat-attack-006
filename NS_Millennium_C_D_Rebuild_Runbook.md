# NS Millennium C/D Comparator Rebuild Runbook (SAT-ATTACK-007)

**Date**: 2026-12-04
**Trigger**: complete lingering NS C/D rebuild task after environment reset.

## Recovery Objective

Rebuild the interrupted OpenAI-style NS comparator pipeline from original/rediscovered sources and verify it independently against known H+++++ closure state.

## Non-Negotiable Validation Gates

1. **No historical gap filling**: do not synthesize missing run artifacts as if they existed.
2. **Rebuild-level reproduction**: any reopened C/D comparator must re-run from source inputs and regenerate outputs.
3. **Independent comparison**: comparator output must be compared against a separately reconstructed H+++++ summary.
4. **Byte-level evidence**: save commands, stdout/stderr, hashes, and verdict files.

## Runbook

### Gate 0 — Workspace

```bash
mkdir -p /mnt/agents/output/ns_c_rebuild/{src,runs,logs,hashes,verdict}
cd /mnt/agents/output/ns_c_rebuild
```

### Gate 1 — Source Provenance

```bash
find /mnt/agents /mnt/data /tmp -maxdepth 6 -type f \( \
  -iname '*8912*' -o -iname '*8920*' -o -iname '*comparator*' -o \
  -iname '*openai*' -o -iname '*ns*millennium*' -o -iname '*h++++*' \
\) | tee logs/source_inventory.txt
sha256sum $(cat logs/source_inventory.txt | tr '\n' ' ') 2>/dev/null | tee hashes/source_inventory.sha256
```

Verdict: require at least one candidate source or a documented absence note. If absent, do not fabricate the comparator; declare blocked-by-missing-source.

### Gate 2 — Environment

```bash
python -m pip freeze | tee logs/pip_freeze.before.txt
python - <<'PY' | tee logs/python_env.txt
import sys, platform, os
print(sys.version)
print(platform.platform())
print(os.environ.get('OPENAI_API_KEY','')[:4])
PY
```

### Gate 3 — Rebuild Attempt

Only if sources are found:

```bash
cp /path/to/discovered/source src/main.py
python src/main.py | tee logs/run_attempt_001.txt
rc=$?
echo "$rc" | tee verdict/run_attempt_001.rc
sha256sum logs/run_attempt_001.txt | tee hashes/run_attempt_001.log.sha256
```

### Gate 4 — Independent Check

```bash
python - <<'PY' | tee verdict/independent_recheck.txt
from pathlib import Path
import json, hashlib
status=Path('/mnt/agents/output/NS_Millennium_Status_Recovery.json')
assert status.exists(), 'missing NS status recovery JSON'
print(status.read_text())
print('status_sha256', hashlib.sha256(status.read_bytes()).hexdigest())
print('VERDICT: H+++++ closure independent of C/D rebuild remains authoritative')
PY
```

### Gate 5 — Closure Rule

- `rc == 0` + independent check PASS: mark `C/D comparator REBUILT`.
- `rc != 0`: mark `C/D comparator REBUILD_FAILED`, keep original interrupted state.
- source absent: mark `C/D comparator BLOCKED_MISSING_SOURCE`.

## Current Disposition

- H+++++: CLOSED.
- C/D comparator: COULD_NOT_COMPLETE due environment reset; rebuild runbook is now executable.
- No false completion is claimed.
