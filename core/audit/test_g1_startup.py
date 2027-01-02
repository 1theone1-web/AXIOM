import json
import unittest
from unittest.mock import patch
import g1_startup as g


@patch.object(g.subprocess, 'run')
class TestStartup(unittest.TestCase):
    def test_stale_or_missing_boot(self, run):
        for seconds in (None, -1, 601):
            self.assertEqual(g.probe(True, seconds)['reason'], 'BOOT_WINDOW_UNCONFIRMED')
        run.assert_not_called()

    def test_proof(self, run):
        run.return_value.returncode = 0
        for deps, expected in [(['propext'], 'PASS'), (['sorryAx'], 'INCONCLUSIVE')]:
            run.return_value.stdout = json.dumps(dict(status='PROVED', trust=dict(
                mode='kernel', verification='LOCAL_KERNEL', axioms=deps)))
            report = g.probe(True, 600)
            self.assertEqual(report['status'], expected)
            self.assertEqual(report['cache_state'], 'unknown')

    def test_failure(self, run):
        run.return_value.returncode = -15
        self.assertEqual(g.probe(False, None)['reason'], 'CHECK_PROCESS_FAILED')
        run.return_value.returncode = 0
        for output in ('', '[]', '{"status":"INCONCLUSIVE","reason":"PROOF_TIMEOUT"}'):
            run.return_value.stdout = output
            self.assertEqual(g.probe(False, None)['status'], 'INCONCLUSIVE')


if __name__ == '__main__':
    unittest.main()
