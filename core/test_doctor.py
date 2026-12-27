from pathlib import Path
import tempfile,unittest
from doctor import probe,failure,correct

class Doctor(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.bin=self.root/'target/debug/axiom-core'
        self.bin.parent.mkdir(parents=True)

    def stub(self,command):
        self.bin.write_text('#!/bin/sh\ncat >/dev/null\n'+command+'\n')
        self.bin.chmod(0o700)

    def test_missing(self):
        self.assertEqual(probe(self.root,'symengine')[0],'MISSING')

    def test_core_absent(self):
        self.assertEqual(probe(self.root,'bullet')[0],'BLOCKED')

    def test_crash(self):
        self.stub('exit 9')
        self.assertEqual(probe(self.root,'bullet')[0],'FAILED')

    def test_incorrect(self):
        self.stub("""echo '{"status":"OK","value":[0,0]}'""")
        self.assertEqual(probe(self.root,'bullet')[0],'WRONG_RESULT')

    def test_timeout(self):
        self.stub('sleep 3')
        self.assertEqual(probe(self.root,'bullet',0.1)[0],'TIMEOUT')

    def test_missing_python(self):
        self.assertEqual(failure("ModuleNotFoundError: No module named 'symengine'",1),('MISSING','symengine'))

    def test_missing_lib(self):
        self.assertEqual(failure('libfoo.so.1: cannot open shared object file',1),('MISSING','libfoo.so.1'))

    def test_unknown_failure(self):
        self.stub("""echo '{"status":"INVALID_RUN","native_exit":4}'""")
        self.assertEqual(probe(self.root,'ginac')[0],'FAILED')

    def test_good(self):
        self.stub("""echo '{"status":"OK","value":[-19.62,-19.62]}'""")
        self.assertEqual(probe(self.root,'bullet')[0],'OK')

if __name__=='__main__':
    unittest.main()
