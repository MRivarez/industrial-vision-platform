import assert from 'node:assert/strict'

import { safeMarkRaw } from './vueRaw.js'

assert.equal(safeMarkRaw(null), null)
assert.equal(safeMarkRaw(undefined), null)

const objectValue = { role: 'main' }
assert.equal(safeMarkRaw(objectValue), objectValue)

console.log('vue raw helper tests OK')
