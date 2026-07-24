import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('./DefectResultPanel.vue', import.meta.url), 'utf8')

assert.match(source, /缺陷结果/, 'The right panel must use the defect-result domain label')
assert.match(source, /defectLabel\(item\.label\)/, 'Each result must show the business defect label')
assert.match(source, /item\.index - 1/, 'Each defect must expose a zero-based stable instance number')
assert.match(source, /emit\('select', item\.id\)/, 'Selecting a defect must notify the canvas')
assert.match(source, /emit\('delete', item\.id\)/, 'Deleting a defect must notify the canvas')
assert.match(source, /气孔 0/, 'The empty-state example must explain the intended instance naming')
assert.doesNotMatch(source, /Defect instances/, 'Defect-result labels must use Chinese in the operator UI')

console.log('defect result panel tests OK')
