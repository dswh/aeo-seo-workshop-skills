"""Local packaging and demo tests. No provider credentials required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

root=Path(__file__).resolve().parents[1]
skills=root/'skills'
def run(*args):
    subprocess.run([sys.executable, *args],cwd=root,check=True)

entries=list(skills.glob('*/SKILL.md'))
assert len(entries)==15
for f in entries:
    header=yaml.safe_load(f.read_text(encoding='utf8').split('---',2)[1])
    assert header['name']==f.parent.name and header['description'],f
for f in [*skills.rglob('*.py'),*Path(root/'scripts').glob('*.py')]:
    compile(f.read_bytes(),str(f),'exec')
run('-I',skills/'openaeo/scripts/tests/test_scripts.py')
run('-I',skills/'openaeo/scripts/tests/test_report.py')
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    (t/'brand.json').write_text(json.dumps(dict(brand='Lark',domain='lark.example')))
    base=dict(query_id='Q02',query_tested='Which planner supports shifts?',ok=True,engine_type='llm')
    rows=[dict(base,engine='alpha',llm_answer_text='Try Lark.',citation_urls=['https://help.lark.example/shifts']),
          dict(base,engine='beta',llm_answer_text='Consider alternatives.',citation_urls=[]),
          dict(base,engine='organic',engine_type='serp'),dict(base,engine='failed',ok=False)]
    (t/'source.jsonl').write_text('\n'.join(map(json.dumps,rows)))
    run('scripts/import_answers.py',t/'source.jsonl','Q02',t/'brand.json',t/'audit')
    scorer=skills/'openaeo/scripts/score_answers.py'
    run('-I',scorer,t/'audit')
    file=t/'audit/results.json'
    report=json.loads(file.read_text())
    assert report['summary']['brand_named']==report['summary']['own_site_cited']=='1/2'
    for item in report['answers']:
        item['recommended']=['Lark'] if item['engine']=='alpha' else []
    file.write_text(json.dumps(report))
    run('-I',scorer,t/'audit')
    assert json.loads(file.read_text())['summary']['brand_recommended']=='1/2'
    (t/'plan.csv').write_text('query,priority,action_type\nWhich planner supports shifts?,High,section_addition\n')
    run(skills/'content-planner/scripts/ingest_signals.py','--aeo-02-csv',t/'plan.csv','--out',t/'plan.json')
    assert json.loads((t/'plan.json').read_text())['total_unique']==1
print('15 skill manifests, Python sources, OpenAEO fixtures, importer, review and planner checks passed.')
