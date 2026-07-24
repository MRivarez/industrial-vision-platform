import assert from 'node:assert/strict'

import { defectLabel, defectTagType, defectColor, annotationAreaName, editableDefectLabels, subspaceDefectLabel } from './defectLabel.js'

assert.equal(defectLabel('pore'), '气孔')
assert.equal(defectLabel('crack'), '裂缝')
assert.equal(defectLabel('anomaly'), '异常')
assert.equal(defectLabel('scratch'), 'scratch')

assert.deepEqual(
  editableDefectLabels('subspace', ['夹杂', 'pore', '夹杂']),
  [
    { value: 'anomaly', label: '异常' },
    { value: 'pore', label: '气孔' },
    { value: 'crack', label: '裂缝' },
    { value: '夹杂', label: '夹杂' },
  ],
  'Residual candidates must be reclassifiable to an existing or newly created defect category.',
)
assert.equal(defectTagType('pore'), 'warning')
assert.equal(defectTagType('crack'), 'primary')
assert.equal(defectTagType('anomaly'), 'info')
assert.equal(defectColor('crack'), '#00BFFF')
assert.equal(defectColor('scratch'), '#909399')
assert.equal(annotationAreaName({ label: 'pore', source: 'subspace' }), '残差气孔区域')
assert.equal(annotationAreaName({ label: 'anomaly', source: 'subspace' }), '残差异常区域')
assert.equal(annotationAreaName({ label: 'scratch' }), 'scratch区域')
assert.equal(annotationAreaName({ label: 'crack', geometry: 'polyline' }), '裂纹中心线')
assert.equal(subspaceDefectLabel({ label: 'anomaly' }), 'anomaly')
assert.equal(subspaceDefectLabel({}), 'anomaly')
assert.deepEqual(editableDefectLabels('subspace').map(item => item.value), ['anomaly', 'pore', 'crack'])
assert.deepEqual(editableDefectLabels('manual').map(item => item.value), ['pore', 'crack'])

console.log('defect label tests OK')
