import json, subprocess, sys, sqlite3
from pathlib import Path
import pytest
from agent.planner import select, validate_selection, build_plan
from agent.executor import simulated, ROOT

CAT=json.loads((ROOT/'scenarios/catalog.json').read_text())

@pytest.mark.parametrize('scenario',list(CAT['scenarios']))
def test_scenarios(scenario):
    plan=build_plan([scenario],CAT)[0]
    assert simulated(plan,'none',1)['status']=='passed'

@pytest.mark.parametrize('bad',[{}, {'scenarios':[]},{'scenarios':['evil']},{'scenarios':['valid_login','valid_login']},{'scenarios':['valid_login'],'command':'exec'},{'scenarios':[{}]}])
def test_model_guard(bad):
    with pytest.raises(ValueError): validate_selection(bad,CAT)

@pytest.mark.parametrize('goal,expected',[('invalid login',['invalid_login']),('empty login',['empty_login']),('add to cart',['add_to_cart']),('valid login',['valid_login'])])
def test_rules(goal,expected): assert select(goal,CAT,'rules')==expected

def test_unknown_goal():
    with pytest.raises(ValueError): select('unsupported camera task',CAT,'rules')

def test_missing_oracle():
    broken=json.loads(json.dumps(CAT)); broken['scenarios']['valid_login']['steps'].pop()
    with pytest.raises(ValueError): build_plan(['valid_login'],broken)

@pytest.mark.parametrize('fault,code,retries,recoveries',[('none',0,0,0),('infra',0,1,0),('locator',0,0,1),('assertion',1,0,0)])
def test_cli(tmp_path,fault,code,retries,recoveries):
    proc=subprocess.run([sys.executable,'-m','agent','--goal','valid_login','--fault',fault,'--output',str(tmp_path)],cwd=ROOT,capture_output=True,text=True)
    assert proc.returncode==code,proc.stdout+proc.stderr
    report=json.loads(next(tmp_path.glob('*/report.json')).read_text())
    assert report['metrics']['retried_scenarios']==retries
    assert report['metrics']['locator_recoveries']==recoveries
    assert next(tmp_path.glob('*/junit.xml')).exists()
    assert next(tmp_path.glob('*/report.html')).exists()
    with sqlite3.connect(tmp_path/'history.sqlite') as db: assert db.execute('select count(*) from runs').fetchone()[0]==1

def test_cloud_requires_approval(tmp_path):
    p=subprocess.run([sys.executable,'-m','agent','--mode','cloud','--output',str(tmp_path)],cwd=ROOT,capture_output=True,text=True)
    assert p.returncode==2 and 'allow-cloud' in p.stdout
