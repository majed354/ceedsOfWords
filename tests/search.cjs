const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const template = fs.readFileSync(path.join(root, 'src/template.html'), 'utf8');
const code = template.slice(template.indexOf('const searchNorm ='), template.indexOf('let searchQuery ='));
const families = ['families', 'additions'].flatMap(name => JSON.parse(fs.readFileSync(path.join(root, 'src', name + '.json'), 'utf8')));
const context = vm.createContext({ FAMILIES: families });
vm.runInContext(code, context);
const ids = q => Array.from(context.findFamilies(q), f => f.id);
assert.equal(ids('TAIN')[0], 'tain');
assert.equal(ids('  CoNtAiN  ')[0], 'tain');
assert.ok(ids('المَسْك').includes('tain'));
assert.deepEqual(ids('GET UP'), ['get']);
assert.ok(context.findFamilies('DEFEAT').some(f => f.root.includes('FAC')));
assert.ok(ids('PORTABLE').includes('port'));
assert.ok(!ids('PORTAL').includes('port')); // An outsider must not count as a member.
assert.deepEqual(ids('zzzzabsentfamily'), []);
assert.deepEqual(ids(' !!! '), []);
assert.deepEqual(ids('<img src=x onerror=alert(1)>'), []);
assert.equal(ids('Furniture')[0], 'furnish');
assert.equal(ids('Retailer')[0], 'taill');
assert.equal(context.findFamilies('Furniture')[0].section, 'additions');
assert.ok(ids('PERFORM').includes('furnish'));
assert.ok(!ids('PERFORM').includes('form')); // An outsider reference is not membership.
assert.ok(ids('PERFORMANCE').includes('furnish'));
console.log('Search: 16 checks passed');
