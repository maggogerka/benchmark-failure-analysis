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
    change(value) { this.value = value; handlers.change?.(); },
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
  const select = get('recorded-case');
  assert.deepEqual(select.children.map(option => option.value), ['s01', 's03']);
  assert.equal(select.value, 's01');
  const sources = {runner: 'Runner log', report: 'Output file', grader: 'Grader trace'};
  const expected = {
    s01: {file: 'smoke-s01.json', verdicts: [/wrong cause/, /wrong cause/]},
    s03: {file: 'smoke-s02-s04.json', verdicts: [/cites sufficient evidence/, /source left the reference cause unresolved/]},
  };
  for (const caseId of ['s01', 's03', 's01']) {
    select.change(caseId);
    const panels = get('recorded-pair').children;
    assert.equal(panels.length, 2);
    assert.equal(get('recorded-json').href, expected[caseId].file);
    const source = JSON.parse(readFileSync(new URL('../docs/' + get('recorded-json').href, import.meta.url)));
    assert.equal(scope.recordedRuns[caseId].run_id, source.id);
    assert.ok(get('recorded-model').textContent.includes(source.id));
    const rows = source.cases[caseId].filter(row => row.method !== 'No extra evidence');
    for (const [index, raw] of rows.entries()) {
      const exported = scope.recordedRuns[caseId].pair[index];
      assert.equal(exported.source_id, raw.source_id);
      assert.equal(JSON.stringify(exported.input), JSON.stringify(raw.diagnosis_input));
      assert.equal(JSON.stringify(exported.answer), JSON.stringify(raw.diagnosis.answer));
      assert.equal(exported.diagnosis_usage.total_tokens, raw.diagnosis.usage.total_tokens);
      const [heading, choice, , input, , answer, , why] = panels[index].children;
      assert.equal(heading.textContent, raw.method);
      assert.ok(choice.textContent.endsWith(sources[raw.source_id]));
      assert.deepEqual(JSON.parse(answer.textContent), raw.diagnosis.answer);
      const { visible, opened_source } = raw.diagnosis_input;
      const formatFacts = facts => Object.entries(facts).map(([id, value]) => id + '  ' + value).join('\n');
      assert.equal(input.textContent,
        visible.task + '\n\n' + formatFacts(visible.facts) + '\n\n' + formatFacts(opened_source.facts));
      assert.match(why.textContent, expected[caseId].verdicts[index]);
    }
  }
  console.log('PASS: both recorded pairs match their source JSON after switching cases.');
}
