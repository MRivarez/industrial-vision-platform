import request from './request.js'

export function uploadImage(formData) {
  return request({
    url: '/dataset/upload',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

export function getImageList() {
  return request({
    url: '/dataset/list',
    method: 'get'
  })
}

export function saveAnnotations(imageId, polygonsData) {
  return request({
    url: `/dataset/save-annotations/${imageId}`,
    method: 'post',
    data: { polygons: polygonsData }
  })
}

/**
 * 获取被驳回图像的驳回意见（审计员备注）
 */
export function getRejectionReason(imageId) {
  return request({ url: `/dataset/rejection-reason/${imageId}`, method: 'get' })
}

/**
 * 获取已保存的标注数据
 */
export function getMaskData(imageId) {
  return request({ url: `/dataset/mask-data/${imageId}`, method: 'get' })
}

/**
 * 业务员确认图片无缺陷，跳过标注直接提交审核
 */
export function submitGoodSample(imageId) {
  return request({ url: `/dataset/submit-good/${imageId}`, method: 'post' })
}

export function renameImage(imageId, displayName) {
  return request({
    url: `/dataset/rename/${imageId}`,
    method: 'patch',
    data: { display_name: displayName },
  })
}

