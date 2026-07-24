import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('./SampleStatusSidebar.vue', import.meta.url), 'utf8')

for (const label of ['待标注', '已标注待审核', '审核通过', '零缺陷样本']) {
  assert.match(source, new RegExp(label), `Missing workflow group: ${label}`)
}
assert.match(source, /rejected: '需返修'/, 'Rejected samples must remain visible as rework items')
assert.match(source, /emit\('select', item\)/, 'Selecting a sample must remain owned by the workspace')
assert.doesNotMatch(source, /已驳回/, 'Rejected items must not create a fifth workflow group')
assert.doesNotMatch(source, /Sample workflow/, 'Workflow labels must use Chinese in the operator UI')
assert.match(source, /样本 \$\{item\.id\}/, 'Legacy B-prefixed records must receive a readable fallback label')

console.log('sample status sidebar tests OK')
