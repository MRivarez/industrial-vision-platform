<template>
  <div class="workspace-container">
    <!-- 只读状态提示横幅 -->
    <div v-if="readonly" class="readonly-banner">
      <el-icon><Lock /></el-icon>
      <span>{{ readonlyTip }}</span>
    </div>

    <!-- 操作工具栏（只读时隐藏） -->
    <div v-if="!readonly" class="toolbar">
      <el-button type="primary" :loading="isInferencing" @click="runYOLO" size="small">
        🚀 YOLO + SAHI智能检测
      </el-button>

      <el-button type="warning" :loading="isL3Inferencing" @click="runSubspaceAD" size="small" style="color:#fff">
        🌌 流形残差分析
      </el-button>

      <!-- SubspaceAD 结果控件 -->
      <template v-if="subspaceResult">
        <div class="anomaly-score-badge" :class="scoreLevel">
          {{ subspaceResult.anomaly_score.toFixed(3) }}
        </div>
        <el-slider v-model="heatmapOpacity" :min="0.1" :max="0.8" :step="0.05"
          style="width: 100px;" size="small" />
        <el-button size="small" type="success" plain @click="saveSubspaceResult" :loading="isSavingSubspace">
          💾 保存结果
        </el-button>
      </template>

      <el-switch
        v-model="isSamMode"
        active-text="🎯 SAM 点选"
        inactive-text="✋ 浏览"
        active-color="#13ce66"
        inactive-color="#3a5068"
        style="margin-left: 12px;"
      />

      <el-radio-group v-model="currentDefectType" size="small" style="margin-left: 16px; margin-right: auto;">
        <el-radio-button value="pore">🟠 气孔</el-radio-button>
        <el-radio-button value="crack">🔵 裂缝</el-radio-button>
      </el-radio-group>

      <el-button type="info" plain @click="startManualPolygon" :disabled="isDrawingPolygon">
        ✏️ 手工标注
      </el-button>
      <el-button type="success" plain v-if="isDrawingPolygon" @click="finishPolygon">
        ✅ 闭合图形
      </el-button>

      <el-button
        size="small"
        :disabled="historyStack.length === 0"
        @click="undoLastPolygon"
        title="撤回上一个标注 (Ctrl+Z)"
        style="margin-right: 4px;"
      >
        ↩ 撤回
      </el-button>

      <el-button type="success" size="small" icon="Check" @click="submitToDatabase" :loading="isSaving">
        💾 提交标注
      </el-button>
      <el-button type="success" size="small" plain @click="handleSubmitGood" :loading="isSavingGood">
        ✅ 提交良品
      </el-button>
    </div>

    <div
      class="canvas-wrapper"
      ref="wrapperRef"
      v-loading="isInferencing || isSamInferencing || isL3Inferencing"
      :element-loading-text="loadingText"
      :class="{ 'sam-cursor': isSamMode && !readonly }"
    >
      <canvas ref="canvasRef"></canvas>
      <!-- 只读水印 -->
      <div v-if="readonly" class="readonly-watermark">{{ readonlyTip }}</div>
      <!-- 异常评分悬浮徽章 -->
      <div v-if="subspaceResult" class="anomaly-overlay" :class="scoreLevel">
        <span class="anomaly-label">异常评分</span>
        <span class="anomaly-value">{{ subspaceResult.anomaly_score.toFixed(4) }}</span>
        <span class="anomaly-mean">均值 {{ subspaceResult.anomaly_mean.toFixed(4) }}</span>
        <span class="anomaly-count">检出 {{ subspaceResult.defect_contours.length }} 个异常区域</span>
      </div>
    </div>

    <!-- SubspaceAD 参考图选择弹窗 -->
    <el-dialog v-model="subspaceDialogVisible" title="🌌 异常检测 - 选择参考图" width="500px" :close-on-click-modal="false">
      <div style="display: flex; flex-direction: column; gap: 16px;">
        <div>
          <label style="font-size: 13px; color: #aaa; margin-bottom: 6px; display: block;">参考图（已封存资产）</label>
          <el-select v-model="selectedRefId" placeholder="选择一张已封存的良品图作为基准" style="width: 100%;" filterable>
            <el-option v-for="ref in refCandidates" :key="ref.id"
              :label="`#${ref.id} ${ref.batch_number} - ${ref.part_model}`" :value="ref.id" />
          </el-select>
        </div>
        <div>
          <label style="font-size: 13px; color: #aaa; margin-bottom: 6px; display: block;">
            异常阈值: {{ subspaceThreshold.toFixed(2) }}
          </label>
          <el-slider v-model="subspaceThreshold" :min="0.1" :max="0.95" :step="0.05" />
        </div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <el-checkbox v-model="subspaceSaveResult">持久化结果到数据库</el-checkbox>
        </div>
        <el-divider />
        <div style="text-align: right;">
          <el-button @click="subspaceDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="executeSubspaceAD" :loading="isL3Inferencing"
            :disabled="!selectedRefId">
            开始分析
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, markRaw } from 'vue'
import { fabric } from 'fabric'
import { ElMessage, ElMessageBox } from 'element-plus'
import { triggerYoloSahi, triggerSamPoint, getSubspaceADReferences, runSubspaceADInfer } from '../api/inference.js'
import { saveAnnotations, getMaskData, submitGoodSample } from '../api/dataset.js'

const props = defineProps({
  imageId:    { type: Number,  required: true },
  imageUrl:   { type: String,  required: true },
  readonly:   { type: Boolean, default: false },  // true → 完全只读（不能标注）
  readonlyTip:{ type: String,  default: '当前资产已锁定，不可修改标注' }
})

const wrapperRef = ref(null)
const canvasRef  = ref(null)
let fCanvas      = null

const isInferencing    = ref(false)
const isSamInferencing = ref(false)
const isSamMode        = ref(false)
const isL3Inferencing  = ref(false)
const loadingText      = ref('AI 引擎推理中...')
let   globalImageScale = 1.0

const currentDefectType  = ref('pore')
const isSaving           = ref(false)
const isSavingGood       = ref(false)

// SubspaceAD 独立异常检测状态
const subspaceDialogVisible = ref(false)
const refCandidates         = ref([])
const selectedRefId         = ref(null)
const subspaceThreshold     = ref(0.6)
const subspaceSaveResult    = ref(false)
const subspaceResult        = ref(null)
const heatmapOpacity        = ref(0.35)
const isSavingSubspace      = ref(false)

const scoreLevel = computed(() => {
  if (!subspaceResult.value) return ''
  const s = subspaceResult.value.anomaly_score
  if (s < 0.3) return 'score-low'
  if (s < 0.6) return 'score-mid'
  return 'score-high'
})

const isDrawingPolygon = ref(false)
let currentPolygonPoints = []
let activeLines = []
let activeShape = null

// 启动手工绘制模式
const startManualPolygon = () => {
  if (!props.imageId) return ElMessage.warning('请先选择图像')
  isDrawingPolygon.value = true
  currentPolygonPoints = []
  fCanvas.defaultCursor = 'crosshair'
  ElMessage.info('开启手工打点：左键点击描边，双击或右键闭合图形。')
}

// 监听画布点击事件
const handleCanvasClick = (options) => {
  if (!isDrawingPolygon.value) return

  // 如果是右键 (button === 3)，闭合
  if (options.e.button === 2) {
    finishPolygon()
    return
  }

  const pointer = fCanvas.getPointer(options.e)
  currentPolygonPoints.push({ x: pointer.x, y: pointer.y })

  // 画特征点 (小圆圈)
  const circle = new fabric.Circle({
    radius: 3, fill: 'red', left: pointer.x, top: pointer.y,
    originX: 'center', originY: 'center', selectable: false, evented: false
  })
  fCanvas.add(circle)

  // 如果有两个点以上，画连线
  if (currentPolygonPoints.length > 1) {
    const prev = currentPolygonPoints[currentPolygonPoints.length - 2]
    const line = new fabric.Line([prev.x, prev.y, pointer.x, pointer.y], {
      stroke: 'red', strokeWidth: 2, selectable: false, evented: false
    })
    activeLines.push(line)
    fCanvas.add(line)
  }
}

const handleCanvasMouseMove = (options) => {
  if (!isDrawingPolygon.value || currentPolygonPoints.length === 0) return
  
  const pointer = fCanvas.getPointer(options.e)
  if (activeShape) fCanvas.remove(activeShape)
  
  const lastPoint = currentPolygonPoints[currentPolygonPoints.length - 1]
  activeShape = new fabric.Line([lastPoint.x, lastPoint.y, pointer.x, pointer.y], {
    stroke: 'red', strokeWidth: 1, strokeDashArray: [5, 5], selectable: false, evented: false
  })
  fCanvas.add(activeShape)
  fCanvas.renderAll()
}

// 闭合多边形
const finishPolygon = () => {
  if (currentPolygonPoints.length < 3) {
    ElMessage.warning('多边形至少需要 3 个点')
    return
  }

  // 清理临时点和线
  fCanvas.getObjects('circle').forEach(c => fCanvas.remove(c))
  activeLines.forEach(l => fCanvas.remove(l))
  activeLines = []
  if (activeShape) {
    fCanvas.remove(activeShape)
    activeShape = null
  }

  // 生成真正的Polygon对象
  const strokeColor = currentDefectType.value === 'crack' ? '#409EFF' : '#E6A23C'
  const fillColor = currentDefectType.value === 'crack' ? 'rgba(64, 158, 255, 0.4)' : 'rgba(230, 162, 60, 0.4)'

  const poly = new fabric.Polygon(currentPolygonPoints, {
    fill: fillColor, stroke: strokeColor, strokeWidth: 2,
    objectCaching: false, transparentCorners: false, cornerColor: '#F56C6C'
  })
  poly.defectLabel = currentDefectType.value

  fCanvas.add(poly)
  fCanvas.renderAll()
  historyStack.value.push(markRaw(poly))

  // 重置状态
  isDrawingPolygon.value = false
  currentPolygonPoints = []
  fCanvas.defaultCursor = 'default'
  ElMessage.success('手工标注完成，可点击右侧保存')
}

// ── Undo 历史栈：每次画上一个多边形就 push，Ctrl+Z / 按钮 pop ──
const historyStack = ref([])

const undoLastPolygon = () => {
  if (!fCanvas || historyStack.value.length === 0) return
  const lastPoly = historyStack.value.pop()
  fCanvas.remove(lastPoly)
  fCanvas.renderAll()
  ElMessage.info('已撤回上一个标注')
}

// Ctrl+Z 全局键盘监听
const handleKeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !props.readonly) {
    e.preventDefault()
    undoLastPolygon()
  }
}

const initCanvas = () => {
  const w = wrapperRef.value.clientWidth || 800
  const h = wrapperRef.value.clientHeight || 800
  fCanvas = new fabric.Canvas(canvasRef.value, {
    width: w,
    height: h,
    selection: false,
    preserveObjectStacking: true
  })

  // 滚轮无损缩放
  fCanvas.on('mouse:wheel', function (opt) {
    let delta = opt.e.deltaY
    let zoom  = fCanvas.getZoom()
    zoom *= 0.999 ** delta
    if (zoom > 20) zoom = 20
    if (zoom < 0.1) zoom = 0.1
    fCanvas.zoomToPoint({ x: opt.e.offsetX, y: opt.e.offsetY }, zoom)
    opt.e.preventDefault()
    opt.e.stopPropagation()
  })

  fCanvas.on('mouse:down', async function (opt) {
    const evt = opt.e
    if (evt.altKey) {
      this.isDragging = true
      this.lastPosX   = evt.clientX
      this.lastPosY   = evt.clientY
      return
    }

    // 只读模式：禁止任何操作
    if (props.readonly) return

    // 手工绘制模式
    if (isDrawingPolygon.value) {
      handleCanvasClick(opt)
      return
    }

    // SAM 点选模式
    if (isSamMode.value && !isSamInferencing.value) {
      const pointer = fCanvas.getPointer(opt.e)
      const realX   = Math.round(pointer.x / globalImageScale)
      const realY   = Math.round(pointer.y / globalImageScale)
      await executeSamSeg(realX, realY)
    }
  })

  fCanvas.on('mouse:move', function (opt) {
    if (this.isDragging) {
      const e   = opt.e
      const vpt = this.viewportTransform
      vpt[4] += e.clientX - this.lastPosX
      vpt[5] += e.clientY - this.lastPosY
      this.requestRenderAll()
      this.lastPosX = e.clientX
      this.lastPosY = e.clientY
    } else if (isDrawingPolygon.value) {
      handleCanvasMouseMove(opt)
    }
  })

  fCanvas.on('mouse:up', function () {
    this.setViewportTransform(this.viewportTransform)
    this.isDragging = false
  })
}

const loadRealImage = (url) => {
  if (fCanvas) {
    fCanvas.clear()
    historyStack.value = []  // 切换图片时清空历史
  }
  fabric.Image.fromURL(url, (img) => {
    globalImageScale = fCanvas.width / img.width
    img.set({ left: 0, top: 0, scaleX: globalImageScale, scaleY: globalImageScale, selectable: false, evented: false })
    fCanvas.add(img)
    fCanvas.sendToBack(img)
    fCanvas.renderAll()
    
    // 如果有掩码数据，加载它
    loadSavedMask()
  }, { crossOrigin: 'anonymous' })
}

const loadSavedMask = async () => {
  try {
    const res = await getMaskData(props.imageId)
    const polygons = res.data || []
    if (polygons.length > 0) {
      polygons.forEach(p => {
        const oldType = currentDefectType.value
        currentDefectType.value = p.label
        drawPolygon(p.points)
        currentDefectType.value = oldType
      })
      // 如果只读，清空撤回栈以免产生误解
      if (props.readonly) {
        historyStack.value = []
      }
    }
  } catch (e) {
    console.error("加载标注数据失败", e)
  }
}

const formatPointsToFabric = (arrayData) => {
  const points = []
  if (!arrayData || arrayData.length === 0) return points
  if (typeof arrayData[0] === 'number') {
    for (let i = 0; i < arrayData.length; i += 2)
      points.push({ x: arrayData[i] * globalImageScale, y: arrayData[i + 1] * globalImageScale })
  } else {
    for (let i = 0; i < arrayData.length; i++)
      points.push({ x: arrayData[i][0] * globalImageScale, y: arrayData[i][1] * globalImageScale })
  }
  return points
}

const defectStyles = {
  pore:  { fill: 'rgba(255, 165, 0, 0.4)',   stroke: '#FFA500', label: '气孔', textColor: '#FFA500' },
  crack: { fill: 'rgba(0, 191, 255, 0.4)',   stroke: '#00BFFF', label: '裂缝', textColor: '#00BFFF' }
}

const addDefectLabel = (points, defectType) => {
  if (!points || points.length === 0) return
  const style = defectStyles[defectType] || defectStyles.pore
  const firstPt = points[0]
  const text = new fabric.Text(style.label, {
    left: firstPt.x + 4,
    top: firstPt.y - 16,
    fontSize: 13,
    fontWeight: 'bold',
    fill: style.textColor,
    backgroundColor: 'rgba(0,0,0,0.5)',
    padding: 2,
    selectable: false,
    evented: false,
    originX: 'left',
    originY: 'top'
  })
  fCanvas.add(text)
}

const drawPolygon = (flatPoints) => {
  const polygonPoints  = formatPointsToFabric(flatPoints)
  const cType          = currentDefectType.value
  const style          = defectStyles[cType]
  const defectPolygon  = new fabric.Polygon(polygonPoints, {
    fill: style.fill, stroke: style.stroke, strokeWidth: 2,
    selectable: !props.readonly, objectCaching: false
  })
  defectPolygon.defectLabel = cType
  fCanvas.add(defectPolygon)
  addDefectLabel(polygonPoints, cType)
  fCanvas.renderAll()
  // ── 入栈：此多边形可被撤回，需用 markRaw 防止 proxy 代理导致 fabric 删除失败 ──
  historyStack.value.push(markRaw(defectPolygon))
}

const executeSamSeg = async (x, y) => {
  isSamInferencing.value = true
  loadingText.value = 'SAM VFM 零样本边缘提取中...'
  try {
    const response = await triggerSamPoint(props.imageId, x, y)
    const polygons  = response.data.polygons
    if (polygons && polygons.length > 0) {
      ElMessage.success('边缘提取成功！')
      drawPolygon(polygons[0])
    } else {
      ElMessage.warning('该区域未提取到明显边缘')
    }
  } catch (error) {
    console.error('SAM 推理失败', error)
  } finally {
    isSamInferencing.value = false
  }
}

const runYOLO = async () => {
  if (isInferencing.value || props.readonly) return
  isInferencing.value = true
  loadingText.value   = 'YOLO+SAHI 切片扫描中...'
  try {
    const response    = await triggerYoloSahi(props.imageId)
    const detections  = response.data
    if (detections.length === 0) {
      ElMessage.success('该零件为良品，未发现表面缺陷。')
      return
    }
    // 遍历后端的检测结果，自动生成Fabric多边形
    detections.forEach(defect => {
      // 坐标映射：将后端的绝对坐标根据当前的缩放比例进行换算
      const scaledPoints = defect.points.map(p => ({
        x: p.x * globalImageScale,
        y: p.y * globalImageScale
      }))

      // 视觉区分：气孔用橙色，裂缝用蓝色
      const strokeColor = defect.label === 'crack' ? '#409EFF' : '#E6A23C'
      const fillColor = defect.label === 'crack' ? 'rgba(64, 158, 255, 0.4)' : 'rgba(230, 162, 60, 0.4)'

      const polygon = new fabric.Polygon(scaledPoints, {
        fill: fillColor,
        stroke: strokeColor,
        strokeWidth: 2 / fCanvas.getZoom(),
        objectCaching: false,
        transparentCorners: false,
        cornerColor: '#F56C6C',
        label: defect.label // 绑定业务标签
      })

      fCanvas.add(polygon)
      addDefectLabel(scaledPoints, defect.label)
    })

    fCanvas.renderAll()
    ElMessage.success(`🚨 拦截成功：发现 ${detections.length} 处缺陷！`)

  } catch (error) {
    console.error('推理引擎调用失败', error)
  } finally {
    isInferencing.value = false
  }
}

const submitToDatabase = async () => {
  if (!fCanvas || props.readonly) return
  isSaving.value = true
  try {
    const objects = fCanvas.getObjects('polygon')
    if (objects.length === 0) {
      ElMessage.warning('画板上没有掩码数据，无法提交')
      return
    }
    const payloadPolygons = objects.map(poly => {
      const matrix = poly.calcTransformMatrix()
      const realPoints = poly.points.map(p => {
        const p_new  = new fabric.Point(p.x - poly.pathOffset.x, p.y - poly.pathOffset.y)
        const absPoint = fabric.util.transformPoint(p_new, matrix)
        return [Math.round(absPoint.x / globalImageScale), Math.round(absPoint.y / globalImageScale)]
      })
      return { label: poly.defectLabel || 'pore', points: realPoints }
    })
    await saveAnnotations(props.imageId, payloadPolygons)
    ElMessage.success('🎉 标注数据已成功入库，进入待审计状态！')
    historyStack.value = []  // 提交后清空撤回历史
  } catch (error) {
    console.error('提交保存失败', error)
  } finally {
    isSaving.value = false
  }
}

const handleSubmitGood = async () => {
  if (props.readonly) return
  try {
    await ElMessageBox.confirm('确认该图片无缺陷，直接提交审核？', '提交良品', {
      confirmButtonText: '确认提交',
      cancelButtonText: '取消',
      type: 'info',
    })
  } catch {
    return // 用户取消
  }
  isSavingGood.value = true
  try {
    await submitGoodSample(props.imageId)
    ElMessage.success('良品已提交审核')
  } catch (error) {
    console.error('良品提交失败', error)
  } finally {
    isSavingGood.value = false
  }
}

const runSubspaceAD = async () => {
  if (isL3Inferencing.value || props.readonly) return
  // 加载参考图候选列表
  try {
    const res = await getSubspaceADReferences()
    refCandidates.value = res.data || []
    if (refCandidates.value.length === 0) {
      ElMessage.warning('没有已封存(TRAINING_READY)的资产可作为参考图，请先完成数据审核流程')
      return
    }
    selectedRefId.value = null
    subspaceThreshold.value = 0.6
    subspaceSaveResult.value = false
    subspaceDialogVisible.value = true
  } catch (error) {
    console.error('获取参考图列表失败', error)
  }
}

const executeSubspaceAD = async () => {
  if (!selectedRefId.value) return
  isL3Inferencing.value = true
  loadingText.value = 'DINOv2 正在提取流形子空间与目标残差...'
  subspaceDialogVisible.value = false
  try {
    const response = await runSubspaceADInfer(props.imageId, {
      ref_image_id: selectedRefId.value,
      threshold: subspaceThreshold.value,
      save_result: subspaceSaveResult.value,
    })
    const data = response.data
    subspaceResult.value = data

    // 清除旧的热力图和异常轮廓
    const existingObjects = fCanvas.getObjects()
    existingObjects.forEach(obj => {
      if (obj.isHeatmap || obj.isAnomalyContour) fCanvas.remove(obj)
    })

    // 渲染热力图叠加
    fabric.Image.fromURL(data.heatmap_base64, (img) => {
      img.set({ left: 0, top: 0, scaleX: globalImageScale, scaleY: globalImageScale,
        opacity: heatmapOpacity.value, selectable: false, evented: false, isHeatmap: true })
      fCanvas.add(img)
      img.sendToBack()
      const bgImage = fCanvas.getObjects().find(o => !o.isHeatmap && !o.points && !o.isAnomalyContour)
      if (bgImage) bgImage.sendToBack()
      fCanvas.renderAll()
    })

    // 渲染缺陷轮廓多边形
    if (data.defect_contours && data.defect_contours.length > 0) {
      data.defect_contours.forEach(contour => {
        const scaledPoints = contour.points.map(p => ({
          x: p[0] * globalImageScale,
          y: p[1] * globalImageScale
        }))
        const polygon = new fabric.Polygon(scaledPoints, {
          fill: 'rgba(255, 60, 60, 0.3)',
          stroke: '#ff3c3c',
          strokeWidth: 2,
          objectCaching: false,
          transparentCorners: false,
          selectable: false,
          evented: false,
          isAnomalyContour: true
        })
        fCanvas.add(polygon)

        // 添加异常标签
        const firstPt = scaledPoints[0]
        const text = new fabric.Text(`异常 (${contour.score.toFixed(2)})`, {
          left: firstPt.x + 4,
          top: firstPt.y - 16,
          fontSize: 13,
          fontWeight: 'bold',
          fill: '#ff3c3c',
          backgroundColor: 'rgba(0,0,0,0.5)',
          padding: 2,
          selectable: false,
          evented: false,
          isAnomalyContour: true
        })
        fCanvas.add(text)
      })
      fCanvas.renderAll()
    }

    const count = data.defect_contours.length
    if (count > 0) {
      ElMessage.warning(`检出 ${count} 个异常区域，评分=${data.anomaly_score.toFixed(4)}`)
    } else {
      ElMessage.success(`未检出异常区域，评分=${data.anomaly_score.toFixed(4)}`)
    }
  } catch (error) {
    console.error('L3 引擎崩溃', error)
    subspaceResult.value = null
  } finally {
    isL3Inferencing.value = false
  }
}

const saveSubspaceResult = async () => {
  if (!subspaceResult.value) return
  isSavingSubspace.value = true
  try {
    await runSubspaceADInfer(props.imageId, {
      ref_image_id: selectedRefId.value,
      threshold: subspaceThreshold.value,
      save_result: true,
    })
    ElMessage.success('异常检测结果已持久化到数据库')
  } catch (error) {
    console.error('保存失败', error)
  } finally {
    isSavingSubspace.value = false
  }
}

// 热力图透明度实时调整
watch(heatmapOpacity, (newVal) => {
  if (!fCanvas) return
  const heatmapImg = fCanvas.getObjects().find(o => o.isHeatmap)
  if (heatmapImg) {
    heatmapImg.set('opacity', newVal)
    fCanvas.renderAll()
  }
})

let resizeObserver = null
let initialized = false

onMounted(() => {
  window.addEventListener('keydown', handleKeydown)

  // Use ResizeObserver so canvas initializes after container has real dimensions
  // (critical when component is inside a dialog that animates open)
  resizeObserver = new ResizeObserver(() => {
    if (!wrapperRef.value || !canvasRef.value) return
    const w = wrapperRef.value.clientWidth
    const h = wrapperRef.value.clientHeight
    if (w > 0 && h > 0 && !initialized) {
      initialized = true
      initCanvas()
      loadRealImage(props.imageUrl)
    }
  })
  resizeObserver.observe(wrapperRef.value)
})

watch(() => props.imageUrl, (newUrl) => {
  if (newUrl) loadRealImage(newUrl)
})

onBeforeUnmount(() => {
  if (fCanvas) fCanvas.dispose()
  if (resizeObserver) resizeObserver.disconnect()
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
.workspace-container {
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
}

/* 只读横幅 */
.readonly-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: rgba(240, 160, 30, 0.12);
  border: 1px solid rgba(240, 160, 30, 0.3);
  border-radius: 6px;
  color: #f0a01e;
  font-size: 13px;
  font-weight: 500;
  flex-shrink: 0;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  flex-shrink: 0;
  flex-wrap: wrap;
}

.canvas-wrapper {
  position: relative;
  flex: 1;
  border: 1px solid #2e4055;
  border-radius: 8px;
  overflow: hidden;
  background-color: #16212e;
  min-height: 400px;
}

.sam-cursor canvas {
  cursor: crosshair !important;
}

/* 只读水印 */
.readonly-watermark {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%) rotate(-25deg);
  font-size: 48px;
  font-weight: 900;
  color: rgba(240, 160, 30, 0.08);
  pointer-events: none;
  white-space: nowrap;
  letter-spacing: 4px;
  user-select: none;
}

/* 异常评分悬浮徽章 */
.anomaly-overlay {
  position: absolute;
  top: 12px;
  right: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 14px;
  border-radius: 8px;
  backdrop-filter: blur(8px);
  pointer-events: none;
  z-index: 10;
}
.anomaly-overlay.score-low {
  background: rgba(103, 194, 58, 0.15);
  border: 1px solid rgba(103, 194, 58, 0.4);
}
.anomaly-overlay.score-mid {
  background: rgba(230, 162, 60, 0.15);
  border: 1px solid rgba(230, 162, 60, 0.4);
}
.anomaly-overlay.score-high {
  background: rgba(245, 108, 108, 0.15);
  border: 1px solid rgba(245, 108, 108, 0.4);
}
.anomaly-label {
  font-size: 11px;
  color: #aaa;
  text-transform: uppercase;
  letter-spacing: 1px;
}
.anomaly-value {
  font-size: 22px;
  font-weight: 700;
  font-family: 'Courier New', monospace;
}
.score-low .anomaly-value { color: #67c23a; }
.score-mid .anomaly-value { color: #e6a23c; }
.score-high .anomaly-value { color: #f56c6c; }
.anomaly-mean {
  font-size: 11px;
  color: #888;
}
.anomaly-count {
  font-size: 12px;
  color: #ccc;
}

/* 工具栏中的评分徽章 */
.anomaly-score-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
  font-family: 'Courier New', monospace;
}
.anomaly-score-badge.score-low {
  background: rgba(103, 194, 58, 0.2);
  color: #67c23a;
}
.anomaly-score-badge.score-mid {
  background: rgba(230, 162, 60, 0.2);
  color: #e6a23c;
}
.anomaly-score-badge.score-high {
  background: rgba(245, 108, 108, 0.2);
  color: #f56c6c;
}
</style>