import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import vm from 'node:vm';

const html = readFileSync(new URL('../docs/index.html', import.meta.url), 'utf8');
const elements = new Map();
let active;

function element(id) {
  const handlers = {};
  return {
    children: [],
    addEventListener(event, callback) { handlers[event] = callback; },
    click() { if (!this.disabled) handlers.click?.(); },
    focus() { active = id; },
    replaceChildren(...children) { this.children = children; },
    append(...children) { this.children.push(...children); },
    setAttribute(name, value) { this[name] = value; },
  };
}

for (const match of html.matchAll(/<[^>]+ id="([^"]+)"[^>]*>/g)) {
  const node = element(match[1]);
  node.hidden = /\bhidden\b/.test(match[0]);
  elements.set(match[1], node);
}
const get = id => elements.get(id);
const runner = Object.assign(element('runner'), { dataset: { source: 'runner' } });
const report = Object.assign(element('report'), { dataset: { source: 'report' } });
const grader = Object.assign(element('grader'), { dataset: { source: 'grader' } });
get('source-buttons').querySelectorAll = () => [runner, report, grader];
const document = { getElementById: get, createElement: element };
for (const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
  vm.runInNewContext(match[1], { document });
}

assert.equal(get('case-counter').textContent, 'Case 1 of 3');
assert.equal(get('observation').hidden, true);
assert.equal(get('recorded-runs')?.hidden ?? true, true);
grader.click();
assert.equal(active, 'decision-heading');
assert.equal(get('budget-status').textContent, '0 sources left');
assert.match(get('source-log').textContent, /Independent calibration record/);
runner.click();
assert.equal(get('source-name').textContent, 'Grader trace');
get('reveal').click();
assert.equal(get('all-sources').hidden, false);
assert.equal(get('raw-sources').children.length, 6);
assert.equal(get('budget-status').textContent, '0 sources left');
get('retry').click();
assert.equal(active, 'runner');
assert.equal(get('all-sources').hidden, true);
assert.equal(get('budget-status').textContent, '1 source left');
report.click();
assert.equal(get('diagnosis').textContent, 'Unresolved from this source');
get('next').click();
grader.click();
assert.match(get('diagnosis').textContent, /wrong value/);
get('next').click();
grader.click();
assert.equal(get('diagnosis').textContent, 'Unresolved from this source');
get('retry').click();
runner.click();
assert.match(get('diagnosis').textContent, /did not run/);
console.log('PASS: walkthrough, budget, reset, postmortem, and empty recorded runs.');

const exportPath = new URL('../docs/recorded-run.js', import.meta.url);
if (existsSync(exportPath)) {
  const script = readFileSync(exportPath, 'utf8');
  const scope = vm.createContext({document});
  vm.runInContext(script, scope);
  for (const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
    vm.runInContext(match[1], scope);
  }
  assert.equal(get('recorded-runs').hidden, false);
  assert.equal(get('recorded-pair').children.length, 2);
  const source = JSON.parse(readFileSync(new URL('../docs/' + get('recorded-json').href, import.meta.url)));
  assert.equal(scope.recordedRun.run_id, source.id);
  for (const [index, raw] of [source.cases.s01[1], source.cases.s01[2]].entries()) {
    const rendered = scope.recordedRun.pair[index];
    assert.equal(rendered.source_id, raw.source_id);
    assert.equal(JSON.stringify(rendered.input), JSON.stringify(raw.diagnosis_input));
    assert.equal(JSON.stringify(rendered.answer), JSON.stringify(raw.diagnosis.answer));
    assert.equal(rendered.diagnosis_usage.total_tokens, raw.diagnosis.usage.total_tokens);
  }
  console.log('PASS: recorded comparison matches the source JSON.');
}
