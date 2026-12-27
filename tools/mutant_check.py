"""Ruling 70A mutant testing: plain surviving-mutant report.

Copies src+tests to a temp dir per mutant, applies one source mutation,
and runs the ruling tests. A mutant is killed when tests fail.
Exit 1 if any mutant survives or cannot be applied. NOT_DEPLOYED.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = [
    ("device_count_8_to_7", "src/bavib/inputs.py", '"device_hardware_possession": 8', '"device_hardware_possession": 7'),
    ("same_key_allowed", "src/bavib/inputs.py", "str(first).strip() == str(second).strip()", "False"),
    ("plastic_override", "src/bavib/identity_proof.py", 'return "context_only_weak_enrollment"', 'return "override_grade"'),
    ("expiry_ignored", "src/bavib/identity_proof.py", "return (time.time() if now is None else now) >= self.expires_at", "return False"),
    ("epoch_binding_ignored", "src/bavib/identity_proof.py", "challenge.epoch == int(epoch)", "True"),
    ("replay_ignored", "src/bavib/identity_proof.py", "if nonce_hash in self._consumed_nonce_hashes:", "if False and nonce_hash in self._consumed_nonce_hashes:"),
    ("raw_biometric_allowed", "src/bavib/identity_proof.py", "return bool(payload) and any", "return False and bool(payload) and any"),
    ("mb_round_down", "src/bavib/pricing.py", "rounding=ROUND_CEILING", "rounding=ROUND_HALF_UP"),
    ("minimum_removed", "src/bavib/pricing.py", 'MINIMUM_MONTHLY_USD = Decimal("0.01")', 'MINIMUM_MONTHLY_USD = Decimal("0.00")'),
]


def run_one(name: str, rel: str, old: str, new: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(ROOT / "src", work / "src")
        shutil.copytree(ROOT / "tests", work / "tests")
        target = work / rel
        text = target.read_text()
        if old not in text:
            return f"UNAPPLIED {name}: pattern not found in {rel}"
        target.write_text(text.replace(old, new, 1))
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_rulings_65c_77a.py"], cwd=work, capture_output=True, text=True, timeout=120)
        return f"{'KILLED' if proc.returncode else 'SURVIVING'} {name}"


def main() -> int:
    results = [run_one(*m) for m in MUTANTS]
    for line in results:
        print(line)
    bad = [r for r in results if not r.startswith("KILLED")]
    print(f"mutants={len(results)} killed={len(results)-len(bad)} surviving_or_unapplied={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
