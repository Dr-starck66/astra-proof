import json, tempfile, subprocess, sys
from pathlib import Path
from astra_proof.demo import fixture

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    policy, claim, _ = fixture(root)
    (root/'policy.json').write_text(json.dumps(policy))
    (root/'claim.json').write_text(json.dumps(claim))
    cmd = [sys.executable, '-m', 'astra_proof.cli', 'verify', '--policy', str(root/'policy.json'), '--claim', str(root/'claim.json'), '--evidence', str(root)]
    report = root/'tests.xml'
    original = report.read_bytes()
    def run(label):
        proc = subprocess.run(cmd, capture_output=True, text=True)
        receipt = json.loads(proc.stdout)
        print(json.dumps({'case':label,'exit':proc.returncode,'verdict':receipt['verdict'],'checks':receipt['checks']},indent=2))
        return receipt['verdict'], proc.returncode
    assert run('Intact demo observation') == ('PASS',0)
    report.unlink()
    assert run('Missing JUnit evidence') == ('PARTIAL',2)
    report.write_bytes(original.replace(b'arithmetic',b'changed'))
    assert run('Modified JUnit evidence') == ('FAIL',1)
    report.write_bytes(original)
    assert run('Restored evidence') == ('PASS',0)
