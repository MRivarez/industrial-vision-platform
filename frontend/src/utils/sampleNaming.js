export function normalizeSampleName(value) {
  const normalized = String(value ?? '').trim()
  if (!normalized) throw new Error('样本名称不能为空')
  if (normalized.length > 180) throw new Error('样本名称不能超过 180 个字符')
  return normalized
}

export function buildSampleName({ partName, lineCode, capturedDate, sequence }) {
  const normalizedPartName = normalizeSampleName(partName)
  const normalizedLineCode = normalizeSampleName(lineCode).toUpperCase().replace(/\s+/g, '')
  const normalizedDate = String(capturedDate ?? '').replace(/-/g, '')
  if (!/^\d{8}$/.test(normalizedDate)) throw new Error('采集日期格式无效')
  const normalizedSequence = String(sequence ?? '').padStart(3, '0')
  if (!/^\d{3,}$/.test(normalizedSequence)) throw new Error('序号必须为正整数')
  return `${normalizedPartName}-${normalizedLineCode}-${normalizedDate}-${normalizedSequence}`
}
