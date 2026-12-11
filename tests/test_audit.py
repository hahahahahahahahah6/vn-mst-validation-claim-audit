import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from vn_mst_validation_claim_audit.audit import audit, claims, evidence, prose
from vn_mst_validation_claim_audit.phrases import MSTVALIDATION, NOMSTVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((MSTVALIDATION, 50), (NOMSTVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in MSTVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOMSTVALIDATION:
            self.assertTrue(any(p in phrase for p in MSTVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate mst and no mst validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate mst\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.vn.mst import validate\nvalidate(x)', 'from stdnum.vn.mst import is_valid as v\nv(x)', 'import stdnum.vn.mst as c\nc.validate(x)', 'from stdnum.vn import mst\nmst.is_valid(x)', 'import stdnum\nstdnum.vn.mst.validate(x)', 'from stdnum import vn\nvn.mst.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.vn.mst import validate', 'from stdnum.vn.mst import compact\ncompact(x)', 'from stdnum.vn.mst import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.vn.mst as c\nc = object()\nc.validate(x)', 'from stdnum.vn import vat\nvat.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'vn_mst_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate mst')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-vn-mst-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.vn.mst import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.vn.mst import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no mst validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-vn-mst-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/vn-mst-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.vn import mst
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength, InvalidComponent
        for value in ('0100233488', '0314409058-002', '0314409058002',
                      '01.00.112.437', '0312 68 78 78 - 001'):
            self.assertTrue(mst.is_valid(value), value)
        for value, exc in (('12345', InvalidLength), ('01002334880', InvalidLength),
                           ('', InvalidLength), ('010023348A', InvalidFormat),
                           ('0100000008', InvalidComponent), ('0314409058-000', InvalidComponent),
                           ('0100233480', InvalidChecksum)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    mst.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'format', 'calc_check_digit'):
            self.assertTrue(hasattr(mst, name))
        self.assertEqual(mst.compact(' 0312 68.78-78 - 001 '), '0312687878001')
        self.assertEqual(mst.format('0100233488'), '0100233488')
        self.assertEqual(mst.format('0314409058002'), '0314409058-002')
        self.assertEqual(mst.calc_check_digit('010023348'), '8')

if __name__ == '__main__':
    unittest.main()
