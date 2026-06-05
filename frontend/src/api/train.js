import request from './request.js'

export function triggerAugment(data = { selected_ids: [] }) {
  return request({ url: '/train/augment', method: 'post', data })
}

export function getAugmentStatus() {
  return request({ url: '/train/augment/status', method: 'get' })
}

export function cancelAugment() {
  return request({ url: '/train/augment/cancel', method: 'post' })
}

export function startTraining() {
  return request({ url: '/train/start', method: 'post' })
}

export function stopTraining() {
  return request({ url: '/train/stop', method: 'post' })
}

export function getDatasetQuality() {
  return request({ url: '/train/dataset-quality', method: 'get' })
}

export function exportYoloDataset(data = { selected_ids: [] }) {
  return request({ url: '/train/yolo/export', method: 'post', data })
}

export function exportUnetTrainingDataset(data = { selected_ids: [] }) {
  return request({ url: '/train/unet/export', method: 'post', data })
}

export function exportUnetDataset(data = { selected_ids: [] }) {
  return exportUnetTrainingDataset(data)
}

export function getSplitManifest() {
  return request({ url: '/train/split-manifest', method: 'get' })
}

export function startUnetTraining(data = { selected_ids: [] }) {
  return request({ url: '/train/unet/start', method: 'post', data })
}

export function stopUnetTraining() {
  return request({ url: '/train/unet/stop', method: 'post' })
}

export function getUnetTrainStatus() {
  return request({ url: '/train/unet/status', method: 'get' })
}

export function getUnetTrainLogs() {
  return request({ url: '/train/unet/logs', method: 'get' })
}

export function deployUnetModel() {
  return request({ url: '/train/unet/deploy', method: 'post' })
}

export function getTrainStatus() {
  return request({ url: '/train/status', method: 'get' })
}

export function getAugPreview() {
  return request({ url: '/train/aug-preview', method: 'get' })
}

export function getTrainMetrics() {
  return request({ url: '/train/metrics', method: 'get' })
}

export function getTrainLogs() {
  return request({ url: '/train/logs', method: 'get' })
}

export function rollbackModel() {
  return request({ url: '/train/rollback', method: 'post' })
}

export function testInfer(imageId) {
  return request({ url: `/train/test-infer/${imageId}`, method: 'get' })
}

export function deployModel() {
  return request({ url: '/train/deploy', method: 'post' })
}

export function discardModel() {
  return request({ url: '/train/discard', method: 'post' })
}