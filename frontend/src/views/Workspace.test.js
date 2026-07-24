import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('./Workspace.vue', import.meta.url), 'utf8')

assert.match(source, /命名规则：工件名称-产线\/工位-采集日期-序号/, 'Import must explain the naming rule before a sample enters the workflow')
assert.match(source, /formData\.append\('display_name', displayName\)/, 'Import must persist the readable sample name')
assert.match(source, /renameImage\(renameTarget\.value\.id, displayName\)/, 'Sample names must be editable after import')
assert.doesNotMatch(source, /formData\.append\('batch_number', `B-/, 'The UI must not generate opaque B-prefixed names')

console.log('workspace naming tests OK')
