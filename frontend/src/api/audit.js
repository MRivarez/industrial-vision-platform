import request from './request.js'

export function getPendingAuditList() {
  return request({ url: '/audit/pending-list', method: 'get' })
}

export function getMaskData(imageId) {
  return request({ url: `/audit/mask-data/${imageId}`, method: 'get' })
}

export function reviewAnnotation(imageId, action, remarks = '') {
  return request({
    url: `/audit/review/${imageId}?action=${action}&remarks=${remarks}`,
    method: 'post'
  })
}

export function getAllAssets() {
  return request({ url: '/audit/all-assets', method: 'get' })
}

export function deleteAsset(imageId) {
  return request({ url: `/audit/asset/${imageId}`, method: 'delete' })
}