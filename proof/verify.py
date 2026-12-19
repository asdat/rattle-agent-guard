"""Prove the step relation and its session invariants. Query the negation each time."""
from pathlib import Path
import z3 as z
from mir import MAX, interpret
from source import evaluate

FIELDS = ("budget calls changes last id op target cost rows allowed ceiling "
          "ticket approved_op approved_target approved_cost approved_rows")
args = z.Ints(FIELDS)
budget, calls, changes, last, seq, op, target, cost, rows, allowed, ceiling = args[:11]
domain = z.And(*[z.And(0 <= x, x <= MAX) for x in args])


def equal(xs, ys):
    return z.And(*[x == y for x, y in zip(xs, ys, strict=True)])


# Independent relation: enumerate operation classes, then require capacity.
signed_off = equal(args[4:9], args[11:])
read = z.And(op == 1, rows == 0)
mutation = z.And(z.Or(op == 2, op == 3), rows >= 1, signed_off)
admit = z.And(z.Or(read, mutation), allowed == op, target >= 1, seq >= last + 1,
              cost <= ceiling, budget - cost >= 0, calls - 1 >= 0, changes - rows >= 0)
accept = (budget - cost, calls - 1, changes - rows, seq, 1)
deny = (*args[:4], 0)


def checks(out):
    money, remaining, records, watermark, flag = out
    yes = flag == 1
    # Ghost counters count only accepted work. Their sums need not fit a machine word.
    initial = z.Ints('initial_budget initial_calls initial_rows')
    consumed = z.Ints('spent dispatched changed')
    delta = (cost, 1, rows)
    inv = z.And(*[z.And(0 <= used, start <= MAX, used + left == start)
                  for start, used, left in zip(initial, consumed, args[:3], strict=True)])
    updated = z.And(*[z.And(used + z.If(yes, d, 0) + left == start, left >= 0)
                      for start, used, left, d in zip(initial, consumed, out[:3], delta, strict=True)])
    return {
        'admission': yes == admit,
        'exact_transition': z.If(admit, equal(out, accept), equal(out, deny)),
        'atomic_rejection': z.Implies(z.Not(yes), equal(out, deny)),
        'budget': z.Implies(yes, z.And(money + cost == budget, cost <= ceiling)),
        'calls': z.Implies(yes, remaining + 1 == calls),
        'changes': z.Implies(yes, records + rows == changes),
        'authorization': z.Implies(yes, z.And(target > 0, op == allowed, op >= 1, op <= 3)),
        'approval': z.Implies(z.And(yes, op != 1), signed_off),
        'shape': z.Implies(yes, (op == 1) == (rows == 0)),
        'replay': z.And(watermark >= last, z.Implies(yes, z.And(seq > last, watermark == seq))),
        'ranges': z.And(*[z.And(0 <= v, v <= MAX) for v in out], z.Or(flag == 0, yes)),
        'session_induction': z.Implies(inv, updated),
    }


def obligations():
    direct, unsafe = evaluate(Path('guard/src/lib.rt').read_text(), args, 5)
    paths, risk = interpret('guard', args, 5)
    cases = {'source_contracts': [unsafe], 'overflow_or_missing_return': [risk]}
    for path, output in paths:
        claims = checks(output)
        claims['source_equals_mir'] = equal(output, direct)
        for key, claim in claims.items():
            cases.setdefault(key, []).append(z.And(path, z.Not(claim)))
    return {key: z.And(domain, z.Or(*bad)) for key, bad in cases.items()}


if __name__ == '__main__':
    for name, formula in obligations().items():
        solver = z.Solver()
        solver.add(formula)
        Path('build', name + '.smt2').write_text(solver.to_smt2())
        answer = solver.check()
        if answer != z.unsat:
            raise SystemExit(f'{name}: {solver.model() if answer == z.sat else solver.reason_unknown()}')
        print(name, 'UNSAT')
