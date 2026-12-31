from pathlib import Path
import json,os,shutil,subprocess,sys
from unittest.mock import patch
from doctor import prerequisites
import tempfile,unittest
from doctor import probe,failure,correct

class Doctor(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.bin=self.root/'target'/('release' if os.getenv('AXIOM_BUILD_PROFILE')=='release' else 'debug')/'axiom-core'
        self.bin.parent.mkdir(parents=True)

    def stub(self,command):
        self.bin.write_text('#!/bin/sh\ncat >/dev/null\n'+command+'\n')
        self.bin.chmod(0o700)

    def test_x86_paths(self):
        with patch('doctor.platform.machine', return_value='x86_64'):
            self.assertIn('runtime/lean-native/bin/lean', prerequisites(self.root,'lean'))
            for name in ('lean','symengine','cantera','rdkit','mujoco'):
                self.assertNotIn('aarch64',str(prerequisites(self.root,name)))

    def test_cli_exit_codes(self):
        src=Path(__file__).resolve().parent
        home=self.root/'home'
        core=home/'.local/share/axiom/core'
        core.mkdir(parents=True)
        shutil.copy(src/'doctor.py',core)
        (core/'target').symlink_to(self.root/'target',target_is_directory=True)
        (home/'z3').symlink_to(sys.executable)
        self.stub("exit 1")
        self.bin.write_text("""#!/usr/bin/env python3
import json,sys
engine=json.load(sys.stdin)['engine']
print(json.dumps(dict(status='OK',value={'bullet':[-19.62,-19.62],'ginac':1,'z3':'unsat'}[engine])))
""")
        helper=src.parent/'skill/scripts/axiom'
        commands=[[sys.executable,str(core/'doctor.py')]]
        if helper.is_file():
            commands.append(['sh',str(helper),'doctor'])
        for cmd in commands:
            for args,code in [([],1),(['--json'],1),(['--core','--json'],0),(['--engine','lean'],1),(['--invalid'],2)]:
                r=subprocess.run(cmd+args,env=dict(os.environ,HOME=str(home),PATH=str(home)+os.pathsep+os.environ['PATH'],AXIOM_HOME=str(core.parent)),capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stderr)
                if '--json' in args:
                    report=json.loads(r.stdout)
                    self.assertEqual(report['exit_code'],code)
                    self.assertEqual(report['passed'],3)
                    self.assertEqual(report['total'],3 if '--core' in args else 8)
                elif code!=2:
                    self.assertIn(f'exit_code={code}',r.stdout)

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
