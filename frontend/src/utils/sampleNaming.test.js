import assert from 'node:assert/strict'
import { buildSampleName, normalizeSampleName } from './sampleNaming.js'

assert.equal(buildSampleName({ partName: '齿轮壳体', lineCode: 'l02', capturedDate: '2026-07-24', sequence: 1 }), '齿轮壳体-L02-20260724-001')
assert.equal(normalizeSampleName('  齿轮壳体-L02-20260724-001  '), '齿轮壳体-L02-20260724-001')
assert.throws(() => normalizeSampleName(''), /样本名称/)
assert.throws(() => normalizeSampleName('A'.repeat(181)), /180/)

console.log('sample naming tests OK')
