"""Challenge the fixed-location proof, five-way action table and live map."""

from __future__ import annotations

import itertools
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from leviathan import calibrated, forced, placement, planner, remedy
from leviathan.evidence import CHECKS
from leviathan.records import read
from verification.obligations import select

ROOT = Path(__file__).resolve().parents[1]


def test_guarantees_and_measurement_contact():
    checks = placement.study()
    record = checks["five"]["surveys"]["excluded"]["conservative"]
    assert record["counts"] == [3868, 275678, 200080, 43680]
    assert record["revised"]["minimum_um"] == 1_100_137
    assert record["revised"]["nearest"] == [48, 824]
    assert record["initial"]["minimum_um"] == 801_517
    assert len(record["initial"]["blocked"]) == 7
    table = planner.parse(placement.example("revised-five"))
    assert planner.plan(table, 8, "0.55", 0)["conservative"]["frontier"][0]["cost"] == 5
    assert planner.plan(table, 8, "0.550070", 0)["status"] == "impossible"
    assert (
        planner.plan(planner.parse(placement.example("first-five")), 8, "0.55", 0)["status"]
        == "guaranteed"
    )
    assert (
        planner.plan(planner.parse(placement.example("screened-five")), 8, "0.55", 0)["status"]
        == "impossible"
    )
    with pytest.raises(ValueError):
        placement.example("mystery")


def test_singletons_or_pairs_make_every_action_indispensable():
    c = placement.study()
    records = forced.cases(c)
    assert records == select()
    assert sum(len(d["worlds"]) for d in records) == 16
    costs = placement.costs(c, True)
    for record in records:
        key = record["command"]
        core = record["witness"]
        assert len(core) in {1, 2}
        for i in range(5):
            column = c["five"]["layouts"]["revised"]["levels_um"][i]
            for w in core:
                assert all(abs(z - record["report_um"][i]) <= 550000 for z in column[w])
        for side in [0, 1]:
            options = [
                {
                    name
                    for name, span in zip(placement.COMMANDS, costs[w], strict=True)
                    if span[side] < 8000000
                }
                for w in core
            ]
            assert set.intersection(*options) == {key}
    assert [
        a for a, span in zip(placement.COMMANDS, costs[5], strict=True) if span[0] < 8000000
    ] == ["B2"]


def test_pairs_alone_do_not_detect_failed_layout():
    checks = placement.study()
    costs = placement.costs(checks, True)
    z = checks["five"]["layouts"]["initial"]["levels_um"]
    bad = checks["five"]["surveys"]["excluded"]["optimistic"]["initial"]["blocked"]
    for group in bad:
        assert len(group) == 3
        admitted = [{j for j, span in enumerate(costs[w]) if span[0] < 8000000} for w in group]
        assert not set.intersection(*admitted)
        assert all(a & b for a, b in itertools.combinations(admitted, 2))
        for v in z:
            assert max(v[w][1] for w in group) - min(v[w][0] for w in group) <= 1100000
    last = checks["placement"]["extra"]["levels_um"]
    assert (
        min(max(last[w][0] for w in group) - min(last[w][1] for w in group) for group in bad)
        == 2921531
    )


def proof_steps(sets, n, slots):
    """Tiny generator for testing the proof reader, without using its search order."""
    full = (1 << n) - 1

    def prove(index, available):
        if index == len(sets):
            return None
        hit = sets[index]
        if any((box & hit) == box for box in available):
            return prove(index + 1, available)
        tape = [index]
        for i, box in enumerate(available):
            if not box & hit:
                continue
            child = prove(index + 1, [*available[:i], box & hit, *available[i + 1 :]])
            if child is None:
                return None
            tape += child
            if box == full:
                break
        return tape

    return prove(0, [full] * slots)


def test_assignment_reader_on_small_games_and_forgeries():
    rng = random.Random(42326)
    fixtures = []
    for _ in range(130):
        n = rng.randrange(2, 9)
        k = rng.randrange(1, 5)
        rows = [rng.randrange(1, 2**n - 1) for _ in range(rng.randint(1, 8))]
        exists = any(
            all(hit & mask for hit in rows) for mask in range(1, 2**n) if mask.bit_count() <= k
        )
        proof = proof_steps(rows, n, k)
        assert exists == (proof is None)
        if not exists:
            fixtures.append((rows, proof, k, n))
    assert len(fixtures) > 20
    code = """import json,sys
from placement import reject_cover
for sets,stream,k,n in json.load(sys.stdin):
    result=reject_cover(sets,stream,k,n)
    if result['nodes']!=len(stream):raise AssertionError()
    for fault in (stream[:-1],stream+[0],[True],[-1], [0,0],[len(sets)]):
        try:reject_cover(sets,fault,k,n)
        except ArithmeticError:pass
        else:raise AssertionError(fault)
"""
    subprocess.run(
        [sys.executable, "-B", "-c", code],
        input=json.dumps(fixtures),
        cwd=CHECKS,
        text=True,
        check=True,
    )


def test_full_lower_witness_against_rebuilt_cell_domains():
    # Read the frozen integer domains anew. The optimization program is not needed.
    command = """import json
from placement import verify
print(json.dumps(verify()))"""
    value = json.loads(
        subprocess.check_output([sys.executable, "-B", "-c", command], cwd=CHECKS)
    )
    assert value == read(CHECKS / "placement.json")
    assert value["lower"] == dict(
        cells=294912,
        depth=29,
        error_um=530000,
        excluded=4,
        leaves=23898,
        nodes=81258,
        pairs=355,
    )
    assert value["extra"]["maximum_um"] - value["extra"]["minimum_um"] == 1
    assert len(value["moves"]) == 5 and sum(x["refined"] for x in value["moves"]) == 15


@pytest.mark.skipif(not shutil.which("node"), reason="Browser arithmetic requires Node")
def test_portable_map_and_exact_tables():
    program = r"""const p=require('./leviathan/web/placement.js')
const fs=require('node:fs'),assert=require('node:assert/strict')
const s=JSON.parse(fs.readFileSync('./leviathan/web/evidence.js','utf8').slice('const Study = '.length,-2))
const c=s.checks, sea=s.results.twins.sea
for(let j=-1;j<5;j++){
  const g=p.groups(c,j)
  const field=p.field(sea,g)
  const img=p.color(field,.55)
  assert.equal(img.clear>0,j===-1)
  assert.equal(img.pixels.length,field.width*field.height*4)
  if(j===-1) {
    assert.equal(p.color(field,1.46).clear,0)
    const zoom=p.field(sea,g,[-317.77,58.995])
    assert.ok(p.color(zoom,1.46).clear>0)
    assert.equal(zoom.step*zoom.width,24)
    for(const t of g) assert.ok(p.shared(c.five.layouts.initial.levels_um,t).every(x=>x!==null))
  }
  for(let i=5;i<field.radii.length;i+=631){
    const x=field.left+(i%field.width+.5)*field.step
    const y=field.north-(Math.floor(i/field.width)+.5)*field.step
    const gap=Math.min(...p.spreads(sea,g,x,y))
    assert.ok(Math.abs(2*field.radii[i]-gap)<1e-12)
  }
}
console.log(JSON.stringify(Object.fromEntries(Object.keys(p.cases).map(k=>[k,p.csv(k,c)]))))"""
    generated = json.loads(subprocess.check_output(["node", "-e", program], cwd=ROOT))
    assert set(generated) == set(placement.EXAMPLES) | set(remedy.LAYOUTS) | set(
        calibrated.EXAMPLES
    )
    for k, text in generated.items():
        module = (
            calibrated
            if k in calibrated.EXAMPLES
            else remedy
            if k in remedy.LAYOUTS
            else placement
        )
        assert module.example(k) == text
