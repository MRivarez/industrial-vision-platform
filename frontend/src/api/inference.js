import request from './request.js'

/**
 * 触发YOLO11 + SAHI预标注大图
 * @param {number} imageId - 数据库中的图像资产ID
 */
// export function triggerYoloSahi(imageId) {
//   return request({
//     url: `/inference/yolo-sahi/${imageId}`,
//     method: 'post'
//   })
// }
export function triggerYoloSahi(imageId) {
  return request({ url: `/inference/yolo/${imageId}`, method: 'post' })
}

export function triggerUnet(imageId) {
  return request({ url: `/inference/unet/${imageId}`, method: 'post' })
}

/**
 * （预留）触发SAM 2交互式点选分割
 */
export function triggerSamPoint(imageId, x, y) {
  return request({
    url: `/inference/sam-point/${imageId}`,
    method: 'post',
    data: { x, y }
  })
}

/**
 * 触发L3引擎，并携带基准图的二进制表单数据  基于DINOv2的无监督特征流形投影 (返回Base64热力图)
 */
export function triggerSubspaceAD(imageId, formData) {
  return request({
    url: `/inference/subspace-ad-upload/${imageId}`,
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data' // 强制声明我们在传文件
    }
  })
}

/**
 * 获取可作为异常检测参考图的已封存资产列表
 */
export function getSubspaceADReferences() {
  return request({ url: '/inference/subspace-ad/references', method: 'get' })
}

/**
 * 从数据库选择参考图执行异常检测
 * @param {number} imageId - 目标图像ID
 * @param {object} payload - { ref_image_id?, ref_image_ids?, threshold, save_result }
 */
export function runSubspaceADInfer(imageId, payload) {
  return request({ url: `/inference/subspace-ad/${imageId}`, method: 'post', data: payload })
}

export function saveSubspaceADResult(imageId, payload) {
  return request({ url: `/inference/subspace-ad/${imageId}/save-result`, method: 'post', data: payload })
}