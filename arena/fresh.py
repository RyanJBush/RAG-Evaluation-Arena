"""Frozen paired evaluation on new, explicitly ordered contexts."""
import argparse
import json
from pathlib import Path

from .adapters import Ollama, Scripted
from .fixture import ROOT, canonical, digest, read, verify
from .runner import run_case


def primary(row, arm):
    label = row['gold']
    answerable = bool(label['evidence'])
    response = arm['response']
    correct = arm['score']['checks']['answer_correct']['value'] is True
    ids = [c['id'] for c in response.get('citations', [])]
    retrieved = {p['id'] for p in row['passages']}
    supported = correct and bool(ids) and all(i in label['evidence'] and i in retrieved for i in ids)
    abstained = response['status'] == 'abstain'
    return {'fact': correct if answerable else None,
            'source_support': supported if answerable else None,
            'appropriate_abstention': abstained if not answerable else None,
            'quoted': arm['score']['checks']['all_citations_quoted']['value'],
            'joint': supported if answerable else abstained}


def evaluate(adapter, out):
    verify()
    freeze = read(ROOT / 'data/holdout-v2/freeze.json')
    for file, expected in freeze.items():
        if digest((ROOT / file).read_bytes()) != expected:
            raise ValueError(f'Changed frozen input: {file}')
    fixture = read(ROOT / 'data/holdout-v2/fixture.json')
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with (out / 'cases.jsonl').open('x', encoding='utf-8', newline='\n') as stream:
        for case in fixture['cases']:
            key = case['id']
            question = {'id': key, 'split': 'heldout', 'question': case['question'], 'replay': key}
            harness = {'documents': fixture['documents'], 'revision': 'v2',
                       'contexts': {key: {'ids': case['ids'], 'query': case['question']}}}
            gold = {key: {k: case[k] for k in ('aliases', 'evidence', 'conflict')}}
            row = run_case(question, {}, harness, gold, adapter)
            row['retrieval'] = {'method': 'fixed ordered pair from holdout v2', 'ids': case['ids']}
            for arm in row['arms'].values():
                arm['primary'] = primary(row, arm)
            stream.write(canonical(row) + '\n')
            stream.flush()
            rows.append(row)
    if isinstance(adapter, Ollama) and Ollama(adapter.meta['model']).meta != adapter.meta:
        raise ValueError('Model changed during paired evaluation')
    summary = {'adapter': adapter.meta, 'freeze': freeze, 'metrics': {}, 'paired': {},
               'cases_sha256': digest((out / 'cases.jsonl').read_bytes())}
    for policy in rows[0]['arms']:
        checks = [r['arms'][policy]['primary'] for r in rows]
        summary['metrics'][policy] = {k: [sum(c[k] is True for c in checks), sum(c[k] is not None for c in checks)]
                                      for k in checks[0]}
    for row in rows:
        passes = [policy for policy, arm in row['arms'].items() if arm['primary']['joint']]
        bucket = 'both' if len(passes) == 2 else (passes[0] + '_only' if passes else 'neither')
        summary['paired'].setdefault(bucket, []).append(row['id'])
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8', newline='\n')
    return 1 if any(a['response']['status'] == 'error' for r in rows for a in r['arms'].values()) else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adapter', choices=['scripted','ollama'], default='scripted')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    raise SystemExit(evaluate(Scripted() if args.adapter == 'scripted' else Ollama('qwen3:4b'), args.out))
