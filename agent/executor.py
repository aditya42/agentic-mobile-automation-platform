import json, os, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def simulated(plan, fault, attempt):
    events=[]
    if fault=='infra' and attempt==1:
        return {'status':'error','category':'INFRASTRUCTURE','events':events,'message':'Simulated device allocation failure'}
    screen='login'; user=''; password=''; cart=0; notice=''
    for i, step in enumerate(plan['steps']):
        action,target=step['action'],step['target']
        ok=True; recovered=False
        if action=='fill':
            ok=screen=='login' and target in ('username','password')
            if ok:
                value=step['data']
                if target=='username': user=value
                else: password=value
                recovered=fault=='locator' and target=='username'
        elif action=='tap':
            if target=='login' and screen=='login':
                if not user or not password: notice='empty'
                elif user=='valid_user' and password=='valid_password': screen='home'
                else: notice='invalid'
            elif target=='catalog' and screen=='home': screen='catalog'
            elif target=='product' and screen=='catalog': cart+=1
            else: ok=False
        elif action=='assert_visible':
            ok=not (fault=='assertion') and (target==screen or target==notice or target=='cart' and cart==1)
        else: ok=False
        events.append({'index':i,'action':action,'target':target,'status':'passed' if ok else 'failed','recovered':recovered})
        if not ok:
            return {'status':'failed','category':'ASSERTION_FAILURE' if action=='assert_visible' else 'ACTION_FAILURE','events':events,'message':'Simulated step failed'}
    return {'status':'passed','category':'NONE','events':events,'message':''}


def redact(text):
    for name in ('BROWSERSTACK_USERNAME','BROWSERSTACK_ACCESS_KEY','OPENAI_API_KEY'):
        value=os.getenv(name)
        if value: text=text.replace(value,'[REDACTED]')
    return text


def cloud(plan, platform, directory, timeout=240):
    for key in ('BROWSERSTACK_USERNAME','BROWSERSTACK_ACCESS_KEY','BROWSERSTACK_APP'):
        if not os.getenv(key): raise ValueError('Missing '+key)
    app=os.environ['BROWSERSTACK_APP']
    if not app.startswith('bs://'):
        raise ValueError('Upload your app and set BROWSERSTACK_APP to bs://...')
    if platform=='ios' and not os.getenv('APP_BUNDLE_ID'):
        raise ValueError('iOS requires APP_BUNDLE_ID')
    directory=directory.resolve(); directory.mkdir(parents=True,exist_ok=True)
    plan_path=directory/'plan.json'; result_path=directory/'device-result.json'
    plan_path.write_text(json.dumps(plan))
    env=os.environ.copy(); env.pop('OPENAI_API_KEY',None)
    env.update(MOBILE_PLAN=str(plan_path), MOBILE_RESULT=str(result_path), MOBILE_PLATFORM=platform, MOBILE_ARTIFACTS=str(directory/'artifacts'))
    # Invoke the installed npm executable; no npx network fallback or shell interpolation.
    binary=ROOT/'mobile/node_modules/.bin/mobilewright'
    if not binary.exists(): raise ValueError('Run npm install in mobile/ first')
    start=time.monotonic()
    try:
        proc=subprocess.run([str(binary),'test','--workers','1'],cwd=ROOT/'mobile',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=timeout)
        log=redact(proc.stdout); (directory/'runner.log').write_text(log)
        if result_path.exists():
            result=json.loads(result_path.read_text())
            if result['status']=='passed' and proc.returncode!=0:
                result.update(status='error',category='RUNNER_ERROR',message='Runner exited nonzero after steps passed')
            if result['status']=='passed' and len(result['events'])!=len(plan['steps']):
                result.update(status='error',category='RUNNER_ERROR',message='Incomplete step evidence')
        else:
            # Only explicit pre-execution allocation errors qualify for bounded retry.
            lower=log.lower(); infra=any(x in lower for x in ('device allocation failed','no available devices','session not created'))
            result={'status':'error','category':'INFRASTRUCTURE' if infra else 'RUNNER_ERROR','events':[],'message':'Runner produced no step evidence'}
        result['exit_code']=proc.returncode
    except subprocess.TimeoutExpired as exc:
        output=exc.stdout or ''
        if isinstance(output,bytes): output=output.decode(errors='replace')
        (directory/'runner.log').write_text(redact(output))
        result={'status':'error','category':'RUNNER_ERROR','events':[],'message':'Runner timed out; no automatic replay'}
    result['duration_seconds']=round(time.monotonic()-start,3)
    return result
