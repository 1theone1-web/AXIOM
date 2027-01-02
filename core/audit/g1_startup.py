"""Measure one log2 kernel check before warming the toolchain with Doctor."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def uptime():
    try:
        return int(time.clock_gettime(time.CLOCK_BOOTTIME))
    except (AttributeError, OSError):
        return None


def battery():
    result = {}
    for name, divisor in [('capacity', 1), ('temp', 10)]:
        try:
            value = int((Path('/sys/class/power_supply/battery') / name).read_text())
        except (OSError, ValueError):
            value = None
        result['percent' if name == 'capacity' else 'temperature_c'] = (
            None if value is None else value / divisor)
    return result


def probe(first, seconds):
    report = dict(schema='axiom.g1.startup.v1', uptime_s=seconds,
                  cache_state='unknown', operator_reports_first_run=first,
                  status='INCONCLUSIVE')
    if first and (seconds is None or not 0 <= seconds <= 600):
        return dict(report, reason='BOOT_WINDOW_UNCONFIRMED')
    report['battery_before'] = battery()
    start = time.monotonic()
    child = subprocess.run([sys.executable, 'audit/leancert_check.py', 'log2'],
                           cwd=ROOT, stdout=subprocess.PIPE)
    report.update(wall_ms=round((time.monotonic()-start)*1000),
                  battery_after=battery(), exit_code=child.returncode)
    if child.returncode:
        return dict(report, reason='CHECK_PROCESS_FAILED')
    try:
        proof = json.loads(child.stdout)
        if not isinstance(proof, dict) or not isinstance(proof.get('trust', {}), dict):
            raise ValueError
    except ValueError:
        return dict(report, reason='INVALID_OUTPUT')
    report['proof'] = proof
    trust = proof.get('trust', {})
    deps = trust.get('axioms')
    if (proof.get('status') == 'PROVED' and trust.get('mode') == 'kernel'
            and trust.get('verification') == 'LOCAL_KERNEL'
            and isinstance(deps, list) and all(a in ('propext', 'Classical.choice', 'Quot.sound') for a in deps)):
        return dict(report, status='PASS')
    return dict(report, reason=proof.get('reason', 'KERNEL_CHECK_INCOMPLETE'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--first-after-boot', action='store_true',
                        help='Operator attests first Lean run within 600 seconds after reboot')
    result = probe(parser.parse_args().first_after_boot, uptime())
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result['status'] == 'PASS' else 1)
