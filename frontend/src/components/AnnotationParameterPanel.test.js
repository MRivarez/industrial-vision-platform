import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('./AnnotationParameterPanel.vue', import.meta.url), 'utf8')

for (const label of ['参数控制', '缺陷类别', '裂纹宽度', '流形残差参数', '参考样本', '异常阈值', '结果显示']) {
  assert.match(source, new RegExp(label), `Missing parameter control: ${label}`)
}
assert.match(source, /emit\('update:crackWidthPx'/, 'Crack-width changes must remain bound to the canvas state')
assert.match(source, /update:selectedRefIds/, 'Reference-sample selection must remain in the right-side panel')
assert.match(source, /update:subspaceThreshold/, 'Residual threshold must remain in the right-side panel')
assert.match(source, /v-if="showSubspaceControls"/, 'Residual-only settings must be hidden outside the residual detection mode')
assert.match(source, /reference-thumbnail-strip/, 'Selected residual references must show thumbnail previews')
assert.match(source, /\/api\/v1\/dataset\/view\/\$\{ref\.id\}/, 'Reference thumbnails must use the existing image view endpoint')
assert.doesNotMatch(source, /开始检测/, 'Parameter control must not contain the detection action')
assert.doesNotMatch(source, /run-detection/, 'Parameter control must not emit the detection action')

console.log('annotation parameter panel tests OK')
