const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const src = path.join(__dirname, '../src');
const families = ['families', 'additions'].flatMap(n => JSON.parse(fs.readFileSync(path.join(src, n + '.json'), 'utf8')));
const links = JSON.parse(fs.readFileSync(path.join(src, 'addition_links.json'), 'utf8'));
const template = fs.readFileSync(path.join(src, 'template.html'), 'utf8');
const context = vm.createContext({sec: 'additions', ADDITION_LINKS: links, FAMILIES: families,
  SECTIONS: {b1: {name: 'B1.1'}, b2_2: {name: 'B2.2'}}, esc: s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;')});
vm.runInContext(template.slice(template.indexOf('function additionLinksHTML()'), template.indexOf('function vToday()')), context);
const html = context.additionLinksHTML();
for (const link of links) {
  const family = families.find(f => f.id === link.family_id);
  assert.ok(family && family.section !== 'additions');
  assert.ok(html.includes(`href="#${family.id}"`));
  assert.ok(html.includes(link.word));
  assert.equal(families.filter(f => f.words.some(w => w.w === link.word) || f.branches.some(b => b[0] === link.word)).length, 1);
}
context.sec = 'b1';
assert.equal(context.additionLinksHTML(), '');
console.log(`Addition links: ${links.length} canonical links, no duplicate membership, section visibility passed`);
