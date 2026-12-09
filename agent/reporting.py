import json, sqlite3, html, xml.etree.ElementTree as ET


def publish(report, folder, database):
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'report.json').write_text(json.dumps(report,indent=2))
    runs=report['results']; database.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, mode TEXT, payload TEXT)')
        db.execute('INSERT INTO runs VALUES (?, ?, ?)',(report['run_id'],report['mode'],json.dumps(report)))
    suite=ET.Element('testsuite',name='mobile-agent',tests=str(len(runs)),failures=str(sum(r['status']=='failed' for r in runs)),errors=str(sum(r['status']=='error' for r in runs)))
    for r in runs:
        case=ET.SubElement(suite,'testcase',name=r['id'],classname=report['mode'])
        if r['status']!='passed': ET.SubElement(case,'failure' if r['status']=='failed' else 'error',message=r['category']).text=r['message']
    ET.ElementTree(suite).write(folder/'junit.xml',encoding='utf-8',xml_declaration=True)
    esc=lambda x:html.escape(str(x))
    rows=''.join('<tr>'+''.join(f'<td>{esc(r[k])}</td>' for k in ('id','status','category','attempt_count','recoveries','recommendation'))+'</tr>' for r in runs)
    detail=esc(json.dumps(report,indent=2))
    (folder/'report.html').write_text(f'''<!doctype html><html><meta charset="utf-8"><title>Mobile quality report</title><style>body{{font:16px system-ui;margin:40px;color:#172638}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccd;padding:10px;text-align:left}}pre{{white-space:pre-wrap;background:#eef2f6;padding:18px}}</style><h1>Agentic mobile quality report</h1><p>Mode: {esc(report['mode'])} | Run: {esc(report['run_id'])}</p><p>{esc(report['metrics'])}</p><table><tr><th>Scenario</th><th>Status</th><th>Category</th><th>Attempts</th><th>Locator recoveries</th><th>Recommendation</th></tr>{rows}</table><details><summary>Execution evidence and decisions</summary><pre>{detail}</pre></details></html>''')
