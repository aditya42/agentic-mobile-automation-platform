import { test, expect } from '@mobilewright/test';
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import catalogJson from '../../scenarios/catalog.json';

type Selector = {kind:'testId'|'text'|'label'; value:string};
type Target = Selector & {ios?:Selector; fallback?:Selector};
type Step = {action:'fill'|'tap'|'assert_visible';target:string;data?:string};
type Plan = {id:string;steps:Step[]};
type Event = {index:number;action:string;target:string;status:string;recovered:boolean};
const catalog = catalogJson as unknown as {targets:Record<string,Target>;data:Record<string,string>;scenarios:Record<string,{steps:Step[]}>};
const plan = JSON.parse(readFileSync(process.env.MOBILE_PLAN!, 'utf8')) as Plan;
// Defense in depth: the bridge rejects steps that differ from the reviewed catalog.
if (!Object.hasOwn(catalog.scenarios,plan.id) || JSON.stringify(plan.steps)!==JSON.stringify(catalog.scenarios[plan.id].steps)) throw new Error('Unapproved plan');
const resultPath=process.env.MOBILE_RESULT!;
function save(status:string,category:string,events:Event[],message='') {
  writeFileSync(resultPath+'.tmp',JSON.stringify({status,category,events,message},null,2));
  renameSync(resultPath+'.tmp',resultPath);
}
test(plan.id, async ({screen}) => {
  const events:Event[]=[];
  save('error','RUNNER_ERROR',events,'Execution started but did not finish');
  const locate=(selector:Selector) => selector.kind==='testId' ? screen.getByTestId(selector.value) : selector.kind==='label' ? screen.getByLabel(selector.value) : screen.getByText(selector.value);
  for (const [index,step] of plan.steps.entries()) {
    const target=catalog.targets[step.target];
    const primary=process.env.MOBILE_PLATFORM==='ios' && target.ios ? target.ios : target;
    let locator=locate(primary); let recovered=false;
    try {
      if (step.action==='assert_visible') {
        // No fallback or altered oracle for assertions.
        await expect(locator).toBeVisible({timeout:10_000});
      } else {
        try { await expect(locator).toBeVisible({timeout:4_000}); }
        catch (err) {
          // Only a known alternate selector may be tried, before any mutation.
          if (!target.fallback) throw err;
          locator=locate(target.fallback);
          await expect(locator).toBeVisible({timeout:4_000});
          recovered=true;
        }
        if (step.action==='tap') await locator.tap();
        else if (step.action==='fill') await locator.fill(catalog.data[step.data!]);
        else throw new Error('Unknown action');
      }
      events.push({index,action:step.action,target:step.target,status:'passed',recovered});
      save('error','RUNNER_ERROR',events,'Execution incomplete');
    } catch (err) {
      events.push({index,action:step.action,target:step.target,status:'failed',recovered});
      save('failed',step.action==='assert_visible'?'ASSERTION_FAILURE':'ACTION_FAILURE',events,'Mobilewright step failed: '+step.target);
      throw err;
    }
  }
  save('passed','NONE',events);
});
