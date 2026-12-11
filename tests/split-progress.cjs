const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const template = fs.readFileSync(path.join(__dirname, '../src/template.html'), 'utf8');
const context = vm.createContext({});
vm.runInContext(template.slice(template.indexOf('function migrateFamilySplit('), template.indexOf('const LS =')), context);
const old = {fav: ['tain', 'sum'], cards: {SAMPLE: {b: 4, r: 9}, PROMPT: {b: 3}, ASSUME: {b: 5}}, exams: [{sec: 'b2_2', s: 10}], updatedAt: 123};
const cards = JSON.stringify(old.cards), exams = JSON.stringify(old.exams);
context.migrateFamilySplit(old);
assert.deepEqual(old.fav, ['tain', 'sum', 'empt']);
assert.equal(JSON.stringify(old.cards), cards);
assert.equal(JSON.stringify(old.exams), exams);
assert.equal(old.updatedAt, 123); // A local migration must not defeat a newer cloud timestamp.
context.migrateFamilySplit(old);
assert.equal(old.fav.filter(x => x === 'empt').length, 1);
old.fav = old.fav.filter(x => x !== 'empt');
context.migrateFamilySplit(old);
assert.ok(!old.fav.includes('empt')); // Respect a later explicit removal.
const fresh = {fav: []};
context.migrateFamilySplit(fresh);
fresh.fav.push('sum');
context.migrateFamilySplit(fresh);
assert.deepEqual(fresh.fav, ['sum']); // A new SUME choice does not select EMPT.
const remote = JSON.parse(JSON.stringify({fav: ['sum'], cards: {SAMPLE: {b: 5}}}));
context.migrateFamilySplit(remote);
assert.deepEqual(remote.fav, ['sum', 'empt']);
assert.equal(remote.cards.SAMPLE.b, 5);
assert.ok(template.includes('migrateFamilySplit(P); saveLocal(); setSec(sec); rerender();'));
console.log('Family split: progress, timestamps, local/cloud favorites and later choices preserved');
