const STATUS_MAP = {
  uploaded:       { label: '已上传', type: 'info' },
  auto_annotated: { label: 'AI已标注', type: 'success' },
  require_manual: { label: '需人工', type: 'warning' },
  pending_audit:  { label: '待审核', type: 'warning' },
  training_ready: { label: '已封存', type: 'success' },
  rejected:       { label: '已驳回', type: 'danger' },
  good_sample:    { label: '良品', type: 'success' },
}

export function statusLabel(status) {
  return STATUS_MAP[status]?.label || status
}

export function getStatusType(status) {
  return STATUS_MAP[status]?.type || 'info'
}

const ACTION_MAP = {
  upload_image:      { label: '上传图像', type: 'info' },
  submit_annotation: { label: '提交标注', type: 'primary' },
  audit_pass:        { label: '审核通过', type: 'success' },
  audit_reject:      { label: '审核驳回', type: 'danger' },
  ai_infer:          { label: 'AI 推理', type: 'warning' },
  ai_auto_annotate:  { label: '智能预标注', type: 'warning' },
  subspace_ad_infer: { label: '异常检测', type: 'warning' },
  model_deploy:      { label: '模型部署', type: 'success' },
  model_discard:     { label: '模型丢弃', type: 'danger' },
}

export function actionLabel(action) {
  return ACTION_MAP[action]?.label || action
}

export function getActionType(action) {
  return ACTION_MAP[action]?.type || ''
}
