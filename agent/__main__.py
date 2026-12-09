import argparse, json, os, uuid
from pathlib import Path
from .planner import select, build_plan
from .executor import simulated, cloud, ROOT
from .reporting import publish

RECOMMENDATIONS={'NONE':'No action required','ASSERTION_FAILURE':'Investigate expected behavior and actual app state; do not weaken the assertion','ACTION_FAILURE':'Inspect locator and preceding screen state','INFRASTRUCTURE':'Review device capacity and cloud session setup','RUNNER_ERROR':'Inspect runner logs and integration configuration'}


def run(args):
    catalog=json.loads((ROOT/'scenarios/catalog.json').read_text())
    ids=select(args.goal,catalog,args.provider)
    plans=build_plan(ids,catalog)
    if args.mode=='cloud' and not args.allow_cloud:
        raise ValueError('Cloud runs require --allow-cloud (may incur charges)')
    if args.mode=='cloud' and args.fault!='none': raise ValueError('Fault injection is simulation only')
    rid=uuid.uuid4().hex[:12]; folder=Path(args.output).resolve()/rid; folder.mkdir(parents=True)
    results=[]
    for plan in plans:
        attempts=[]; decisions=[]
        for number in (1,2):
            attempt_dir=folder/plan['id']/f'attempt-{number}'
            attempt_dir.mkdir(parents=True)
            result=simulated(plan,args.fault,number) if args.mode=='sim' else cloud(plan,args.platform,attempt_dir)
            attempts.append(result)
            (attempt_dir/'result.json').write_text(json.dumps(result,indent=2))
            if number==1 and result['category']=='INFRASTRUCTURE' and not result['events']:
                decisions.append('Retry once: pre-action infrastructure failure'); continue
            decisions.append('Stop: terminal result or retry budget exhausted'); break
        final=attempts[-1]; recovery=sum(bool(e.get('recovered')) for a in attempts for e in a['events'])
        results.append({'id':plan['id'],'status':final['status'],'category':final['category'],'message':final['message'],'attempt_count':len(attempts),'recoveries':recovery,'recommendation':RECOMMENDATIONS.get(final['category'],'Investigate runner evidence'),'decisions':decisions,'attempts':attempts})
    count=len(results); passed=sum(r['status']=='passed' for r in results)
    report={'run_id':rid,'mode':args.mode,'platform':args.platform,'provider':args.provider,'selected_scenarios':ids,'metrics':{'total':count,'passed':passed,'failed':sum(r['status']=='failed' for r in results),'errors':sum(r['status']=='error' for r in results),'pass_rate':round(100*passed/count,2),'retried_scenarios':sum(r['attempt_count']>1 for r in results),'locator_recoveries':sum(r['recoveries'] for r in results)},'results':results}
    publish(report,folder,Path(args.output).resolve()/'history.sqlite')
    print(json.dumps(report['metrics'])); print('Report:',folder/'report.html')
    return 0 if passed==count else 1


def main():
    p=argparse.ArgumentParser(description='Agentic Mobilewright test orchestration')
    p.add_argument('--goal',default='all'); p.add_argument('--provider',choices=['rules','llm'],default='rules'); p.add_argument('--mode',choices=['sim','cloud'],default='sim'); p.add_argument('--platform',choices=['android','ios'],default='android'); p.add_argument('--allow-cloud',action='store_true'); p.add_argument('--fault',choices=['none','infra','locator','assertion'],default='none'); p.add_argument('--output',default='runs')
    try: return run(p.parse_args())
    except (ValueError,KeyError,OSError) as exc:
        from .executor import redact
        print('Configuration/execution error:',redact(str(exc))); return 2

if __name__=='__main__': raise SystemExit(main())
