"""Require a concrete witness for each deliberate bug in a temporary copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import z3

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'proof'))
from verify import obligations

source = (root / 'guard/src/lib.rt').read_text()
bugs = [
    ('replay', 'id <= last', 'id < last'),
    ('authorization', 'op != allowed || ', ''),
    ('budget', 'cost > ceiling || ', ''),
    ('calls', 'calls - 1', 'calls'),
    ('changes', 'changes - rows', 'changes'),
    ('admission', 'cost > budget', 'cost >= budget'),
    ('atomic_rejection', 'changes, last, 0', 'changes, id, 0'),
] + [('approval', f' && {field} == {name}', '') for field, name in zip(
    'ticket approved_op approved_target approved_cost approved_rows'.split(),
    'id op target cost rows'.split(), strict=True)]

with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('guard/src').mkdir(parents=True)
    for prop, old, new in bugs:
        if old not in source:
            raise RuntimeError(old)
        Path('guard/src/lib.rt').write_text(source.replace(old, new, 1))
        subprocess.run([root / 'compile.sh'], check=True)
        s = z3.Solver()
        s.add(obligations()[prop])
        if s.check() != z3.sat:
            raise RuntimeError(f'No counterexample for {prop} after changing {old}')
        print('Detected', prop, old.strip())
    os.chdir(root)
