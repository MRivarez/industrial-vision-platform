import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const componentSource = readFileSync(new URL('./AnnotationCanvas.vue', import.meta.url), 'utf8')

function cssBlock(selector) {
  const escapedSelector = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = componentSource.match(new RegExp(`${escapedSelector}\\s*\\{([\\s\\S]*?)\\n\\}`))
  assert.ok(match, `Missing CSS block for ${selector}`)
  return match[1]
}

assert.match(componentSource, /<DefectResultPanel/, 'The canvas must delegate the right-side list to the defect-result module')
assert.match(componentSource, /<AnnotationParameterPanel/, 'The canvas must render an explicit right-side parameter panel')
assert.match(componentSource, /:show-subspace-controls="activeMode === 'ai-subspace'"/, 'Residual controls must be shown only while residual detection is active')
assert.match(componentSource, /@click="selectAiMode\('ai-yolo'\)"/, 'YOLO toolbar button must only select a model')
assert.match(componentSource, /@click="selectAiMode\('ai-unet'\)"/, 'U-Net toolbar button must only select a model')
assert.match(componentSource, /@click="selectAiMode\('ai-subspace'\)"/, 'Residual toolbar button must only select a model')
assert.match(componentSource, /@click="runSelectedDetection"/, 'Detection execution must be owned by the standalone action panel')
assert.match(componentSource, /class="detection-action-panel"/, 'Start detection must live in a standalone action panel')
assert.doesNotMatch(componentSource, /<el-dialog\s+v-model="subspaceDialogVisible"/, 'Residual settings must not be duplicated in a modal dialog')
assert.doesNotMatch(componentSource, /subspaceDialogVisible/, 'Residual configuration state must live in the right-side panel')
assert.match(componentSource, /'ai-subspace': executeSubspaceAD/, 'The residual engine must remain available through the unified right-panel execution action')
assert.match(componentSource, /@select="selectAnnotation"/, 'Canvas selection must stay synchronized with the defect-result panel')
assert.match(componentSource, /@label-change="updateAnnotationLabel"/, 'Category changes must update the existing canvas annotation state')
assert.match(componentSource, /@shape-edit="toggleResidualEditing"/, 'Residual shape editing must stay connected to canvas objects')
assert.match(componentSource, /@delete="deleteAnnotation"/, 'Delete actions must stay connected to canvas objects')
assert.match(componentSource, /historyStack\.value\.push\(entry\)/, 'Annotation entries should stay reactive after registration')
assert.doesNotMatch(componentSource, /historyStack\.value\.push\(safeMarkRaw\(entry\)\)/, 'Undo history must not mark annotation entries raw')

console.log('annotation canvas tests OK')
