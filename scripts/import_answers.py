"""Prepare one unbranded Brand Visibility question for OpenAEO. Preserve search rows separately."""
import argparse
import json
from pathlib import Path
import re

def save(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('raw', type=Path)
    cli.add_argument('question', help='Brand Visibility ID such as Q02')
    cli.add_argument('brand', type=Path, help='OpenAEO brand.json')
    cli.add_argument('out', type=Path, help='A new folder for this run')
    args = cli.parse_args()
    if not re.fullmatch('Q[0-9]+', args.question):
        cli.error('Expected a Q number')
    brand = json.loads(args.brand.read_text(encoding='utf8'))
    if not brand.get('brand') or not brand.get('domain'):
        cli.error('brand and domain are required')
    records = [json.loads(line) for line in args.raw.read_text(encoding='utf8').splitlines() if line.strip()]
    rows = [r for r in records if r['query_id'] == args.question]
    questions = {r['query_tested'].strip() for r in rows}
    if len(questions) != 1:
        cli.error('Expected exactly one question for that ID')
    question = questions.pop()
    if re.search(r'[|\r\n]', question):
        cli.error('Use a single prompt without Markdown table separators')
    for name in [brand['brand'], brand['domain'], *brand.get('aliases', [])]:
        if name and re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', question, re.I):
            cli.error('Branded question detected. Keep branded accuracy checks separate.')
    pid = 'p' + args.question[1:]
    answers, organic, log = {}, [], []
    for row in rows:
        engine = row['engine']
        entry = {k:row.get(k) for k in ('row_id','engine','model','web_search_enabled','fetched_at','ok')}
        log.append(entry)
        if not row['ok']:
            entry['status'] = 'missing'
            continue
        if row['engine_type'] != 'llm':
            organic.append(row)
            entry['status'] = 'separate search evidence'
            continue
        if not re.fullmatch('[a-zA-Z0-9_-]+',engine) or engine in answers:
            cli.error('Choose one capture per engine with a valid name')
        text = row.get('llm_answer_text') or ''
        if not text.strip():
            entry['status'] = 'missing'
            continue
        urls = row.get('citation_urls') or []
        answers[engine] = text + '\n\n' + '\n'.join(urls) + '\n'
        entry['status'] = 'included'
    if not answers:
        cli.error('No successful AI answers')
    out = args.out
    if out.exists():
        cli.error('Use a fresh destination. Existing reviews are preserved.')
    out.mkdir(parents=True)
    save(out/'brand.json',brand)
    save(out/'search.json',organic)
    save(out/'captures.json',log)
    (out/'prompts.md').write_text(f'| ID | Prompt | Type | Words |\n|---|---|---|---|\n| {pid} | {question} | use case | buyer |\n',encoding='utf8')
    for engine,text in answers.items():
        folder = out/'answers'/engine
        folder.mkdir(parents=True)
        (folder/(pid+'.md')).write_text(text.replace(chr(8212),' - '),encoding='utf8')
    item = 'row' if len(organic) == 1 else 'rows'
    print(f'{pid} | {len(answers)} AI answers | {len(organic)} search {item} kept separate | {out}')

if __name__ == '__main__':
    main()
