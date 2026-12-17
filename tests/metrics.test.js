const assert = require('node:assert/strict');
const test = require('node:test');
const estimate = require('../docs/js/metrics.js');
test('cost per verified answer', () => assert.deepEqual(estimate(.5, 4, 20, 8), { spend:2, cost:.25 }));
test('no verified answers', () => assert.equal(estimate(.7, 1, 4, 0).cost,null));
test('impossible inputs', () => {
  for (const args of [[1,2,1,2],[1,2,1,-1],[1,2,2,1.1],[NaN,1,2,1]]) assert.equal(estimate(...args),null);
});
const summarizeLedger = require('../docs/js/ledger.js');
const fixture = require('node:fs').readFileSync('examples/mock.jsonl', 'utf8');
test('results viewer agrees with SQL', () => assert.deepEqual(summarizeLedger(fixture), [['fixture',3,1,1,'50.0%',1,'3.00']]));
test('duplicate and malformed trials fail closed', () => {
  for (const value of [fixture+fixture, '', '{}','oops','null']) assert.throws(() => summarizeLedger(value));
});
