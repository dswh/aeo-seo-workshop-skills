"""Local packaging and workflow tests. No provider credentials required."""
import json
import re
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
names = {}
readme = (root/'README.md').read_text()
routing = (root/'ROUTING.md').read_text()
for f in entries:
    header=yaml.safe_load(f.read_text(encoding='utf8').split('---',2)[1])
    assert header['name']==f.parent.name and header['description'],f
    ui = yaml.safe_load((f.parent/'agents/openai.yaml').read_text())['interface']
    label = ui['display_name']
    assert label not in names and 1 <= len(label.split()) <= 2, label
    assert label.lower().replace(' ', '-') == header['name'], label
    names[label] = f.parent
    link = f'[{label}]({f.relative_to(root).as_posix()})'
    assert link in readme and link in routing, link
    for agent in ('.claude', '.agents'):
        assert (root/agent/f.relative_to(root)).samefile(f), label

campaign = (names['Campaign Runner']/'SKILL.md').read_text()
for line in campaign.splitlines():
    if re.match(r'^\| \d+ \|', line) and '.py' in line:
        label, commands = (part.strip() for part in line.split('|')[2:4])
        for script in re.findall(r'`([a-z_]+\.py)', commands):
            assert (names[label]/'scripts'/script).is_file(), (label, script)

for f in [*skills.rglob('*.py'),*Path(root/'scripts').glob('*.py')]:
    compile(f.read_bytes(),str(f),'exec')
run('-I',skills/'openaeo/scripts/tests/test_scripts.py')
run('-I',skills/'openaeo/scripts/tests/test_report.py')
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    (t/'brand.json').write_text(json.dumps(dict(brand='TestBrand',domain='testbrand.example')))
    base=dict(query_id='Q02',query_tested='Which planner supports shifts?',ok=True,engine_type='llm')
    rows=[dict(base,engine='alpha',llm_answer_text='Try TestBrand.',citation_urls=['https://help.testbrand.example/shifts']),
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
        item['recommended']=['TestBrand'] if item['engine']=='alpha' else []
    file.write_text(json.dumps(report))
    run('-I',scorer,t/'audit')
    assert json.loads(file.read_text())['summary']['brand_recommended']=='1/2'
    (t/'plan.csv').write_text('query,priority,action_type\nWhich planner supports shifts?,High,section_addition\n')
    run(skills/'content-planner/scripts/ingest_signals.py','--content-gaps-csv',t/'plan.csv','--out',t/'plan.json')
    plan = json.loads((t/'plan.json').read_text())
    assert plan['total_unique'] == 1 and plan['source_summary'] == {'content_gaps': 1}
    (t/'scores.csv').write_text('query_tested,optimization_priority,brand_mentioned\nWhich option?,High,false\n')
    run(skills/'content-planner/scripts/ingest_signals.py','--visibility-scorecard',t/'scores.csv','--out',t/'visibility.json')
    assert json.loads((t/'visibility.json').read_text())['source_summary'] == {'brand_visibility': 1}

    # The first audit can use a single question and no model API keys.
    (t/'audit/report.json').write_text(json.dumps({
        'actions':[dict(action='Check the answer',why='Verify wording',check='Retest',ids=['p02'])]
    }))
    run('-I',skills/'openaeo/scripts/render_report.py',t/'audit')
    assert 'data:text/csv;base64,' in (t/'audit/report.html').read_text()

with tempfile.TemporaryDirectory() as temp:
    t = Path(temp)
    profile, queries, scores, html = [t / name for name in ('profile.json','queries.json','scores.jsonl','dashboard.html')]
    profile.write_text(json.dumps({'brand_name':'TestBrand'}))
    queries.write_text(json.dumps({'queries':[{'id':'Q01','query':'Which option?', 'category':'A','category_name':'Discovery'}]}))
    cmd = [sys.executable, skills/'brand-visibility/scripts/render_dashboard.py',
           '--brand-profile',profile,'--queries',queries,'--scored',scores,'--out',html,
           '--runs-dir',t/'runs','--gaps',t/'gaps','--strategy-events',t/'events']
    for message in ('Missing scored answers', 'No scored answers'):
        result = subprocess.run(cmd, cwd=t, capture_output=True, text=True)
        assert result.returncode and message in result.stderr and not html.exists(), result.stderr
        scores.write_text('')
    scores.write_text(json.dumps(dict(query_id='Q01',engine='alpha',brands_mentioned_list=['TestBrand'],
                                      brand_mentioned=True,discovery_role='recommended',share_of_voice_percentage=100)))
    subprocess.run(cmd, cwd=t, check=True)
    page = html.read_text()
    assert 'TestBrand' in page and 'Single run' in page and 'DEMO DATA' not in page

print('15 skill manifests, Python sources, OpenAEO, importer, planner and dashboard checks passed.')
