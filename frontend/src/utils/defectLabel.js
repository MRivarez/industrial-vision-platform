const DEFECT_MAP = {
  pore: { label: '气孔', tagType: 'warning', color: '#FFA500' },
  crack: { label: '裂缝', tagType: 'primary', color: '#00BFFF' },
  anomaly: { label: '异常', tagType: 'info', color: '#909399' },
}

const residualSources = new Set(['subspace', 'subspace_edited'])

export function defectLabel(label) {
  return DEFECT_MAP[label]?.label || label || '未知'
}

export function defectTagType(label) {
  return DEFECT_MAP[label]?.tagType || 'info'
}

export function defectColor(label) {
  return DEFECT_MAP[label]?.color || '#909399'
}

export function annotationAreaName(item) {
  if (item?.geometry === 'polyline') return '裂纹中心线'
  const prefix = residualSources.has(item?.source) ? '残差' : ''
  return `${prefix}${defectLabel(item?.label)}区域`
}

export function editableDefectLabels(source, customLabels = []) {
  const baseOptions = [
    { value: 'pore', label: defectLabel('pore') },
    { value: 'crack', label: defectLabel('crack') },
  ]
  const builtinValues = new Set(['anomaly', ...baseOptions.map(option => option.value)])
  const customOptions = [...new Set(customLabels.map(label => String(label || '').trim()).filter(Boolean))]
    .filter(label => !builtinValues.has(label))
    .map(label => ({ value: label, label }))
  const options = [...baseOptions, ...customOptions]
  if (!residualSources.has(source)) return options
  return [{ value: 'anomaly', label: defectLabel('anomaly') }, ...options]
}

export function subspaceDefectLabel(contour = {}) {
  return contour.label || 'anomaly'
}
