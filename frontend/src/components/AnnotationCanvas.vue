<template>
  <div class="workspace-container">
    <!-- 只读状态提示横幅 -->
    <div v-if="readonly" class="readonly-banner">
      <el-icon><Lock /></el-icon>
      <span>{{ readonlyTip }}</span>
    </div>

    <!-- 操作工具栏（只读时隐藏） -->
    <div v-if="!readonly" class="toolbar">
      <div class="mode-toolbar">
        <div class="mode-group">
          <span class="toolbar-label">AI检测</span>
          <el-button size="small" :type="activeMode === 'ai-yolo' ? 'primary' : 'default'"
            :loading="isInferencing" :disabled="isAnyEngineRunning" @click="runYOLO">
            🚀 YOLO+SAHI
          </el-button>
          <el-button size="small" :type="activeMode === 'ai-unet' ? 'primary' : 'default'"
            :loading="isUnetInferencing" :disabled="isAnyEngineRunning" @click="runUNet">
            🧬 U-Net分割
          </el-button>
          <el-button size="small" :type="activeMode === 'ai-subspace' ? 'warning' : 'default'"
            :loading="isL3Inferencing" :disabled="isAnyEngineRunning" @click="runSubspaceAD">
            🌌 流形残差
          </el-button>
        </div>

        <div class="mode-group">
          <span class="toolbar-label">SAM辅助</span>
          <el-button size="small" :type="activeMode === 'sam' ? 'success' : 'default'"
            :disabled="isAnyEngineRunning" @click="toggleMode('sam')">
            🎯 点选分割
          </el-button>
        </div>

        <div class="mode-group manual-group">
          <span class="toolbar-label">手工标注</span>
          <el-radio-group v-model="currentDefectType" size="small">
            <el-radio-button value="pore">🟠 气孔</el-radio-button>
            <el-radio-button value="crack">🔵 裂缝</el-radio-button>
          </el-radio-group>
          <el-button size="small" :type="activeMode === 'manual-polygon' ? 'primary' : 'default'"
            :disabled="isAnyEngineRunning" @click="startManualPolygon">
            ✏️ 区域
          </el-button>
          <el-button size="small" :type="activeMode === 'manual-centerline' ? 'primary' : 'default'"
            :disabled="isAnyEngineRunning || currentDefectType !== 'crack'" @click="startCrackCenterline">
            〰️ 中心线
          </el-button>
          <template v-if="currentDefectType === 'crack'">
            <el-input-number v-model="crackWidthPx" :min="1" :max="200" :step="1" size="small"
              controls-position="right" style="width: 86px;" title="中心线膨胀宽度（真实图像像素）" />
            <span class="width-label">px宽</span>
          </template>
          <el-button type="success" plain size="small" v-if="isDrawingAnnotation" @click="finishCurrentAnnotation">
            ✅ {{ drawingMode === 'polyline' ? '完成中心线' : '闭合图形' }}
          </el-button>
        </div>

        <div class="toolbar-spacer"></div>
        <div class="active-mode-badge" :class="{ active: !!activeMode }">当前：{{ activeModeLabel }}</div>
        <el-button size="small" :disabled="historyStack.length === 0" @click="undoLastPolygon" title="撤回 (Ctrl+Z)">
          ↩ 撤回
        </el-button>
        <el-button type="success" size="small" @click="submitToDatabase" :loading="isSaving">
          💾 提交标注
        </el-button>
        <el-button type="success" size="small" plain @click="handleSubmitGood" :loading="isSavingGood">
          ✅ 提交良品
        </el-button>
      </div>

      <div class="subspace-inline-tools" v-if="subspaceResult">
        <span class="toolbar-label">残差结果</span>
        <div class="anomaly-score-badge" :class="scoreLevel">{{ subspaceResult.anomaly_score.toFixed(3) }}</div>
        <el-slider v-model="heatmapOpacity" :min="0.1" :max="0.8" :step="0.05" style="width: 90px;" size="small" />
        <el-button size="small" type="success" plain @click="saveSubspaceResult" :loading="isSavingSubspace">💾 保存热力图</el-button>
        <el-button size="small" type="danger" plain @click="clearResidualResults">清除残差结果</el-button>
      </div>
    </div>

    <div class="canvas-layout">
      <div
        class="canvas-wrapper"
        ref="wrapperRef"
        v-loading="isInferencing || isUnetInferencing || isSamInferencing || isL3Inferencing"
        :element-loading-text="loadingText"
        :class="{ 'sam-cursor': activeMode === 'sam' && !readonly }"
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

      <aside v-if="!readonly" class="annotation-panel">
        <div class="annotation-panel-head">
          <span>标注列表</span>
          <el-tag size="small" type="info">{{ annotationList.length }}</el-tag>
        </div>
        <div v-if="annotationList.length === 0" class="annotation-empty">暂无标注</div>
        <div v-else class="annotation-list">
          <div
            v-for="item in annotationList"
            :key="item.id"
            class="annotation-item"
            :class="{ selected: selectedAnnotationId === item.id }"
            @click="selectAnnotation(item.id)"
          >
            <div class="annotation-main">
              <span class="annotation-icon">{{ item.label === 'crack' ? '🔵' : '🟠' }}</span>
              <div class="annotation-info">
                <div class="annotation-title">{{ annotationDisplayName(item) }}</div>
                <div class="annotation-meta">{{ sourceLabel(item.source) }} · #{{ item.index }}</div>
              </div>
            </div>
            <div class="annotation-actions" @click.stop>
              <el-select
                v-if="item.geometry === 'polygon'"
                :model-value="item.label"
                size="small"
                class="annotation-label-select"
                @change="value => updateAnnotationLabel(item.id, value)"
              >
                <el-option label="气孔" value="pore" />
                <el-option label="裂缝" value="crack" />
              </el-select>
              <el-button
                v-if="canEditResidualPolygon(item)"
                size="small"
                type="primary"
                link
                @click="toggleResidualEditing(item.id)"
              >
                {{ editingAnnotationId === item.id ? '完成编辑' : '编辑轮廓' }}
              </el-button>
              <el-button size="small" type="danger" link @click="deleteAnnotation(item.id)">删除</el-button>
            </div>
          </div>
        </div>
      </aside>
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
          <label style="font-size: 13px; color: #aaa; margin-bottom: 6px; display: block;">导入为缺陷类型</label>
          <el-radio-group v-model="subspaceImportDefectType" size="small">
            <el-radio-button value="pore">🟠 气孔</el-radio-button>
            <el-radio-button value="crack">🔵 裂缝</el-radio-button>
          </el-radio-group>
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
import { triggerYoloSahi, triggerUnet, triggerSamPoint, getSubspaceADReferences, runSubspaceADInfer } from '../api/inference.js'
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
const isUnetInferencing = ref(false)
const isSamInferencing = ref(false)
const isL3Inferencing  = ref(false)
const activeMode       = ref(null)
const loadingText      = ref('AI 引擎推理中...')
let   globalImageScale = 1.0

const currentDefectType      = ref('pore')
const subspaceImportDefectType = ref('pore')
const isSaving               = ref(false)
const isSavingGood           = ref(false)
const annotationList         = ref([])
const selectedAnnotationId   = ref(null)
const editingAnnotationId    = ref(null)
let annotationSeq            = 0

const isAnyEngineRunning = computed(() => isInferencing.value || isUnetInferencing.value || isSamInferencing.value || isL3Inferencing.value)
const activeModeLabel = computed(() => ({
  'ai-yolo': 'AI检测 / YOLO+SAHI',
  'ai-unet': 'AI检测 / U-Net分割',
  'ai-subspace': 'AI检测 / 流形残差',
  sam: 'SAM辅助 / 点选分割',
  'manual-polygon': `手工标注 / ${currentDefectType.value === 'crack' ? '裂缝区域' : '气孔区域'}`,
  'manual-centerline': '手工标注 / 裂纹中心线',
}[activeMode.value] || '未选择'))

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

const toggleMode = (mode) => {
  if (activeMode.value === mode) {
    activeMode.value = null
    if (mode === 'sam') fCanvas && (fCanvas.defaultCursor = 'default')
    return
  }
  cancelActiveDrawing()
  activeMode.value = mode
  if (fCanvas) fCanvas.defaultCursor = mode === 'sam' ? 'crosshair' : 'default'
}

const setMode = (mode) => {
  cancelActiveDrawing()
  activeMode.value = mode
  if (fCanvas) fCanvas.defaultCursor = mode === 'sam' ? 'crosshair' : 'default'
}

const isDrawingAnnotation = ref(false)
const drawingMode = ref('polygon')
const crackWidthPx = ref(5)
let currentPolygonPoints = []
let activeLines = []
let activeShape = null

const cancelActiveDrawing = () => {
  cleanupDrawingHelpers()
  resetDrawingState()
}


// 启动手工绘制模式
const startManualPolygon = () => {
  if (!props.imageId) return ElMessage.warning('请先选择图像')
  startDrawing('polygon')
}

const startCrackCenterline = () => {
  if (!props.imageId) return ElMessage.warning('请先选择图像')
  if (currentDefectType.value !== 'crack') return ElMessage.warning('中心线工具仅用于裂纹标注')
  startDrawing('polyline')
}

const startDrawing = (mode) => {
  const targetMode = mode === 'polyline' ? 'manual-centerline' : 'manual-polygon'
  setMode(targetMode)
  isDrawingAnnotation.value = true
  drawingMode.value = mode
  currentPolygonPoints = []
  fCanvas.defaultCursor = 'crosshair'
  if (mode === 'polyline') {
    ElMessage.info('开启裂纹中心线标注：左键沿裂纹骨架打点，双击或右键完成。')
  } else {
    ElMessage.info('开启区域标注：左键点击描边，双击或右键闭合图形。')
  }
}

// 监听画布点击事件
const handleCanvasClick = (options) => {
  if (!isDrawingAnnotation.value) return

  // 如果是右键 (button === 3)，闭合
  if (options.e.button === 2) {
    finishCurrentAnnotation()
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
      stroke: 'red', strokeWidth: drawingMode.value === 'polyline' ? Math.max(2, crackWidthPx.value * globalImageScale) : 2, selectable: false, evented: false
    })
    activeLines.push(line)
    fCanvas.add(line)
  }
}

const handleCanvasMouseMove = (options) => {
  if (!isDrawingAnnotation.value || currentPolygonPoints.length === 0) return
  
  const pointer = fCanvas.getPointer(options.e)
  if (activeShape) fCanvas.remove(activeShape)
  
  const lastPoint = currentPolygonPoints[currentPolygonPoints.length - 1]
  activeShape = new fabric.Line([lastPoint.x, lastPoint.y, pointer.x, pointer.y], {
    stroke: 'red', strokeWidth: 1, strokeDashArray: [5, 5], selectable: false, evented: false
  })
  fCanvas.add(activeShape)
  fCanvas.renderAll()
}

const finishCurrentAnnotation = () => {
  if (drawingMode.value === 'polyline') return finishPolyline()
  return finishPolygon()
}

const cleanupDrawingHelpers = () => {
  if (!fCanvas) {
    activeLines = []
    activeShape = null
    return
  }
  fCanvas.getObjects('circle').forEach(c => fCanvas.remove(c))
  activeLines.forEach(l => fCanvas.remove(l))
  activeLines = []
  if (activeShape) {
    fCanvas.remove(activeShape)
    activeShape = null
  }
}

const resetDrawingState = () => {
  isDrawingAnnotation.value = false
  drawingMode.value = 'polygon'
  currentPolygonPoints = []
  activeLines = []
  activeShape = null
  if (fCanvas) fCanvas.defaultCursor = 'default'
}

// 闭合多边形
const finishPolygon = () => {
  if (currentPolygonPoints.length < 3) {
    ElMessage.warning('多边形至少需要 3 个点')
    return
  }

  cleanupDrawingHelpers()

  // 生成真正的Polygon对象
  const strokeColor = currentDefectType.value === 'crack' ? '#409EFF' : '#E6A23C'
  const fillColor = currentDefectType.value === 'crack' ? 'rgba(64, 158, 255, 0.4)' : 'rgba(230, 162, 60, 0.4)'

  const poly = new fabric.Polygon(currentPolygonPoints, {
    fill: fillColor, stroke: strokeColor, strokeWidth: 2,
    objectCaching: false, transparentCorners: false, cornerColor: '#F56C6C'
  })
  poly.annotationRole = 'main'
  poly.defectLabel = currentDefectType.value
  poly.annotationGeometry = 'polygon'
  poly.modelSource = 'manual'

  fCanvas.add(poly)
  const label = addDefectLabel(currentPolygonPoints, currentDefectType.value)
  fCanvas.renderAll()
  registerAnnotation({
    objects: [poly, label],
    label: currentDefectType.value,
    geometry: 'polygon',
    source: 'manual',
  })

  resetDrawingState()
  ElMessage.success('区域标注完成，可点击右侧保存')
}

const finishPolyline = () => {
  if (currentPolygonPoints.length < 2) {
    ElMessage.warning('裂纹中心线至少需要 2 个点')
    return
  }

  cleanupDrawingHelpers()

  const lineWidth = Math.max(1, crackWidthPx.value * globalImageScale)
  const polyline = new fabric.Polyline(currentPolygonPoints, {
    fill: '',
    stroke: '#00BFFF',
    strokeWidth: lineWidth,
    strokeLineCap: 'round',
    strokeLineJoin: 'round',
    objectCaching: false,
    transparentCorners: false,
    cornerColor: '#F56C6C'
  })
  polyline.annotationRole = 'main'
  polyline.defectLabel = 'crack'
  polyline.annotationGeometry = 'polyline'
  polyline.widthPx = crackWidthPx.value
  polyline.modelSource = 'manual'

  const centerline = new fabric.Polyline(currentPolygonPoints, {
    fill: '',
    stroke: '#003A8C',
    strokeWidth: 1,
    strokeDashArray: [4, 4],
    selectable: false,
    evented: false,
    objectCaching: false
  })
  centerline.isCenterlineGuide = true

  fCanvas.add(polyline)
  fCanvas.add(centerline)
  const label = addDefectLabel(currentPolygonPoints, 'crack', '裂纹中心线')
  fCanvas.renderAll()
  registerAnnotation({
    objects: [polyline, centerline, label],
    label: 'crack',
    geometry: 'polyline',
    source: 'manual',
    widthPx: crackWidthPx.value,
  })

  resetDrawingState()
  ElMessage.success('裂纹中心线标注完成，可点击右侧保存')
}

// ── Undo 历史栈：每次画上一个标注就 push，Ctrl+Z / 按钮 pop ──
const historyStack = ref([])

const isResidualSource = (source) => source === 'subspace' || source === 'subspace_edited'

const annotationDisplayName = (item) => {
  if (item.geometry === 'polyline') return '裂纹中心线'
  if (isResidualSource(item.source)) return item.label === 'crack' ? '残差裂缝区域' : '残差气孔区域'
  return item.label === 'crack' ? '裂缝区域' : '气孔区域'
}

const sourceLabel = (source) => ({
  manual: '手工', sam: 'SAM', yolo: 'YOLO', unet: 'U-Net', subspace: '残差', subspace_edited: '残差修订', model: '模型'
}[source] || '标注')

const getAnnotationEntry = (id) => annotationList.value.find(item => item.id === id)
const getAnnotationMainObject = (entry) => entry?.mainObject || entry?.objects?.find(obj => obj?.annotationRole === 'main' || obj?.annotationGeometry)
const getAnnotationLabelObject = (entry) => entry?.labelObject || entry?.objects?.find(obj => obj?.annotationRole === 'label' || obj?.isAnnotationLabel)
const getAnnotationCenterlineObject = (entry) => entry?.centerlineObject || entry?.objects?.find(obj => obj?.isCenterlineGuide)
const canEditResidualPolygon = (item) => item?.geometry === 'polygon' && isResidualSource(item.source)

const syncAnnotationIndices = () => {
  annotationList.value.forEach((item, idx) => { item.index = idx + 1 })
}

const isEditableFieldTarget = (target) => {
  const element = target instanceof HTMLElement ? target : null
  if (!element) return false
  const tag = element.tagName?.toLowerCase()
  return tag === 'input' || tag === 'textarea' || tag === 'select' || element.isContentEditable || !!element.closest('[contenteditable="true"], .el-input, .el-input-number, .el-textarea, .el-select, .el-select-dropdown')
}

const getObjectRenderPoints = (obj) => {
  if (!obj?.points) return []
  const matrix = obj.calcTransformMatrix()
  return obj.points.map(p => {
    const localPoint = new fabric.Point(p.x - obj.pathOffset.x, p.y - obj.pathOffset.y)
    const absPoint = fabric.util.transformPoint(localPoint, matrix)
    return { x: absPoint.x, y: absPoint.y }
  })
}

const refreshAnnotationLabelPosition = (entry) => {
  const mainObject = getAnnotationMainObject(entry)
  const labelObject = getAnnotationLabelObject(entry)
  if (!mainObject || !labelObject) return
  const renderedPoints = getObjectRenderPoints(mainObject)
  if (renderedPoints.length === 0) return
  const firstPt = renderedPoints[0]
  labelObject.set({ left: firstPt.x + 4, top: firstPt.y - 16 })
  labelObject.setCoords()
}

const refreshAnnotationCenterlinePosition = (entry) => {
  const mainObject = getAnnotationMainObject(entry)
  const centerlineObject = getAnnotationCenterlineObject(entry)
  if (!mainObject || !centerlineObject || entry?.geometry !== 'polyline') return
  const renderedPoints = getObjectRenderPoints(mainObject)
  if (renderedPoints.length === 0) return
  centerlineObject.set({
    points: renderedPoints.map(point => ({ x: point.x, y: point.y }))
  })
  centerlineObject.setCoords()
}

const syncAnnotationCompanionObjects = (entry, { markResidualEdited = false } = {}) => {
  if (!entry) return
  refreshAnnotationLabelPosition(entry)
  refreshAnnotationCenterlinePosition(entry)
  if (markResidualEdited) markResidualAnnotationEdited(entry)
  fCanvas?.renderAll()
}

const bindAnnotationObjectEvents = (entry) => {
  const mainObject = getAnnotationMainObject(entry)
  if (!mainObject) return
  if (mainObject.__annotationSyncHandler) {
    mainObject.off('moving', mainObject.__annotationSyncHandler)
    mainObject.off('scaling', mainObject.__annotationSyncHandler)
    mainObject.off('rotating', mainObject.__annotationSyncHandler)
    mainObject.off('modified', mainObject.__annotationSyncHandler)
  }
  mainObject.__annotationSyncHandler = () => {
    syncAnnotationCompanionObjects(entry, { markResidualEdited: isResidualSource(entry.source) })
  }
  mainObject.on('moving', mainObject.__annotationSyncHandler)
  mainObject.on('scaling', mainObject.__annotationSyncHandler)
  mainObject.on('rotating', mainObject.__annotationSyncHandler)
  mainObject.on('modified', mainObject.__annotationSyncHandler)
}

const unbindAnnotationObjectEvents = (entry) => {
  const mainObject = getAnnotationMainObject(entry)
  if (!mainObject?.__annotationSyncHandler) return
  mainObject.off('moving', mainObject.__annotationSyncHandler)
  mainObject.off('scaling', mainObject.__annotationSyncHandler)
  mainObject.off('rotating', mainObject.__annotationSyncHandler)
  mainObject.off('modified', mainObject.__annotationSyncHandler)
  delete mainObject.__annotationSyncHandler
}

const updateAnnotationAppearance = (entry) => {
  const mainObject = getAnnotationMainObject(entry)
  const labelObject = getAnnotationLabelObject(entry)
  if (!mainObject) return
  const style = defectStyles[entry.label] || defectStyles.pore
  if (entry.geometry === 'polygon') {
    mainObject.set({ fill: style.fill, stroke: style.stroke })
  }
  mainObject.defectLabel = entry.label
  if (labelObject) {
    labelObject.annotationLabelText = entry.geometry === 'polyline' ? '裂纹中心线' : style.label
    labelObject.set({
      text: labelObject.annotationLabelText,
      fill: entry.geometry === 'polyline' ? defectStyles.crack.textColor : style.textColor,
    })
    refreshAnnotationLabelPosition(entry)
  }
  mainObject.setCoords()
}

const markResidualAnnotationEdited = (entry) => {
  if (!entry || !isResidualSource(entry.source)) return
  entry.source = 'subspace_edited'
  const mainObject = getAnnotationMainObject(entry)
  if (mainObject) mainObject.modelSource = 'subspace_edited'
}

const updateAnnotationLabel = (id, value) => {
  const entry = getAnnotationEntry(id)
  if (!entry || entry.geometry !== 'polygon' || props.readonly || !['pore', 'crack'].includes(value)) return
  entry.label = value
  updateAnnotationAppearance(entry)
  if (entry.source === 'subspace') markResidualAnnotationEdited(entry)
  fCanvas?.renderAll()
}

const selectAnnotation = (id) => {
  const entry = getAnnotationEntry(id)
  if (!entry || !fCanvas) return
  const mainObject = getAnnotationMainObject(entry)
  selectedAnnotationId.value = entry.id
  if (mainObject) {
    fCanvas.setActiveObject(mainObject)
    mainObject.setCoords()
    fCanvas.requestRenderAll()
  }
}

const clearSelectedAnnotation = () => {
  selectedAnnotationId.value = null
  if (fCanvas) {
    fCanvas.discardActiveObject()
    fCanvas.requestRenderAll()
  }
}

const syncSelectedAnnotationFromCanvas = (event) => {
  const activeObject = event?.selected?.[0] || fCanvas?.getActiveObject()
  selectedAnnotationId.value = activeObject?.annotationEntryId || null
}

const registerAnnotation = ({ objects, label, geometry, source, widthPx }) => {
  const rawObjects = objects.filter(Boolean)
  const id = ++annotationSeq
  const entry = {
    id,
    index: annotationList.value.length + 1,
    label,
    geometry,
    source: source || 'manual',
    widthPx,
    objects: markRaw(rawObjects),
    mainObject: markRaw(rawObjects.find(obj => obj?.annotationRole === 'main' || obj?.annotationGeometry) || null),
    labelObject: markRaw(rawObjects.find(obj => obj?.annotationRole === 'label' || obj?.isAnnotationLabel) || null),
    centerlineObject: markRaw(rawObjects.find(obj => obj?.isCenterlineGuide) || null),
  }
  entry.objects.forEach(obj => { obj.annotationEntryId = id })
  annotationList.value.push(entry)
  historyStack.value.push(markRaw(entry))
  updateAnnotationAppearance(entry)
  bindAnnotationObjectEvents(entry)
  syncAnnotationCompanionObjects(entry)
  return entry
}

const stopResidualEditingIfNeeded = (entry) => {
  if (editingAnnotationId.value === entry?.id) toggleResidualEditing(entry.id, false)
}

const removeAnnotationEntry = (entry, message = '已删除标注') => {
  if (!entry || !fCanvas) return
  stopResidualEditingIfNeeded(entry)
  unbindAnnotationObjectEvents(entry)
  entry.objects.forEach(obj => { if (obj) fCanvas.remove(obj) })
  annotationList.value = annotationList.value.filter(item => item.id !== entry.id)
  syncAnnotationIndices()
  historyStack.value = historyStack.value.filter(item => item.id !== entry.id)
  if (selectedAnnotationId.value === entry.id) selectedAnnotationId.value = null
  fCanvas.discardActiveObject()
  fCanvas.renderAll()
  if (message) ElMessage.info(message)
}

const deleteAnnotation = (id) => {
  if (props.readonly) return
  const entry = getAnnotationEntry(id)
  removeAnnotationEntry(entry, '已删除该条标注')
}

const removeAnnotationsBySources = (sources, { silent = false } = {}) => {
  const sourceSet = new Set(Array.isArray(sources) ? sources : [sources])
  const entries = annotationList.value.filter(item => sourceSet.has(item.source))
  entries.forEach(entry => {
    stopResidualEditingIfNeeded(entry)
    unbindAnnotationObjectEvents(entry)
    entry.objects.forEach(obj => { if (obj) fCanvas.remove(obj) })
    historyStack.value = historyStack.value.filter(item => item.id !== entry.id)
  })
  annotationList.value = annotationList.value.filter(item => !sourceSet.has(item.source))
  syncAnnotationIndices()
  if (selectedAnnotationId.value && !getAnnotationEntry(selectedAnnotationId.value)) selectedAnnotationId.value = null
  fCanvas?.discardActiveObject()
  fCanvas?.renderAll()
  if (!silent && entries.length > 0) ElMessage.success('已清除残差结果')
}

const undoLastPolygon = () => {
  if (!fCanvas || historyStack.value.length === 0) return
  const lastEntry = historyStack.value.pop()
  removeAnnotationEntry(lastEntry, '已撤回上一个标注')
}

// Ctrl+Z / Delete / Backspace 全局键盘监听
const handleKeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !props.readonly) {
    e.preventDefault()
    undoLastPolygon()
    return
  }
  if (props.readonly) return
  if ((e.key === 'Delete' || e.key === 'Backspace') && selectedAnnotationId.value && !isEditableFieldTarget(e.target)) {
    e.preventDefault()
    deleteAnnotation(selectedAnnotationId.value)
  }
}

const initCanvas = () => {
  const w = wrapperRef.value.clientWidth || 800
  const h = wrapperRef.value.clientHeight || 800
  fCanvas = new fabric.Canvas(canvasRef.value, {
    width: w,
    height: h,
    selection: !props.readonly,
    preserveObjectStacking: true
  })

  fCanvas.on('selection:created', syncSelectedAnnotationFromCanvas)
  fCanvas.on('selection:updated', syncSelectedAnnotationFromCanvas)
  fCanvas.on('selection:cleared', () => { selectedAnnotationId.value = null })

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
    if (isDrawingAnnotation.value) {
      handleCanvasClick(opt)
      return
    }

    // SAM 点选模式
    if (activeMode.value === 'sam' && !isSamInferencing.value) {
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
    } else if (isDrawingAnnotation.value) {
      handleCanvasMouseMove(opt)
    }
  })

  fCanvas.on('mouse:up', function () {
    this.setViewportTransform(this.viewportTransform)
    this.isDragging = false
  })
}

const loadRealImage = (url) => {
  cancelActiveDrawing()
  if (!fCanvas || !url) return

  fCanvas.clear()
  historyStack.value = []  // 切换图片时清空历史
  annotationList.value = []
  selectedAnnotationId.value = null
  editingAnnotationId.value = null
  subspaceResult.value = null
  annotationSeq = 0
  activeMode.value = null

  fabric.Image.fromURL(url, (img) => {
    if (!fCanvas || !img?.width) return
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
        const geometry = p.geometry || 'polygon'
        const source = p.source || 'manual'
        if (geometry === 'polyline') drawPolyline(p.points, p.width_px || 5, source)
        else drawPolygon(p.points, source, p.label || 'pore')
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

const addDefectLabel = (points, defectType, overrideText = null) => {
  if (!points || points.length === 0) return null
  const style = defectStyles[defectType] || defectStyles.pore
  const firstPt = points[0]
  const text = new fabric.Text(overrideText || style.label, {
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
    originY: 'top',
    textBaseline: 'alphabetic'
  })
  text.annotationRole = 'label'
  text.isAnnotationLabel = true
  text.annotationLabelText = overrideText || style.label
  fCanvas.add(text)
  return text
}

const createPolygonPositionHandler = (index) => {
  return function (_dim, _finalMatrix, fabricObject) {
    const x = fabricObject.points[index].x - fabricObject.pathOffset.x
    const y = fabricObject.points[index].y - fabricObject.pathOffset.y
    return fabric.util.transformPoint(
      { x, y },
      fabric.util.multiplyTransformMatrices(fabricObject.canvas.viewportTransform, fabricObject.calcTransformMatrix())
    )
  }
}

const createPolygonActionHandler = (index) => {
  return function (_eventData, transform, x, y) {
    const polygon = transform.target
    const mouseLocalPosition = polygon.toLocalPoint(new fabric.Point(x, y), 'center', 'center')
    const polygonBaseSize = polygon._getNonTransformedDimensions()
    const size = polygon._getTransformedDimensions(0, 0)
    polygon.points[index] = {
      x: mouseLocalPosition.x * polygonBaseSize.x / size.x + polygon.pathOffset.x,
      y: mouseLocalPosition.y * polygonBaseSize.y / size.y + polygon.pathOffset.y,
    }
    polygon.dirty = true
    return true
  }
}

const createAnchorWrapper = (anchorIndex, fn) => {
  return function (eventData, transform, x, y) {
    const fabricObject = transform.target
    const absolutePoint = fabric.util.transformPoint({
      x: fabricObject.points[anchorIndex].x - fabricObject.pathOffset.x,
      y: fabricObject.points[anchorIndex].y - fabricObject.pathOffset.y,
    }, fabricObject.calcTransformMatrix())
    const actionPerformed = fn(eventData, transform, x, y)
    const newDim = fabricObject._setPositionDimensions({})
    const polygonBaseSize = fabricObject._getNonTransformedDimensions()
    const newX = (fabricObject.points[anchorIndex].x - fabricObject.pathOffset.x) / polygonBaseSize.x
    const newY = (fabricObject.points[anchorIndex].y - fabricObject.pathOffset.y) / polygonBaseSize.y
    fabricObject.setPositionByOrigin(absolutePoint, newX + 0.5, newY + 0.5)
    fabricObject.setCoords()
    return actionPerformed && !!newDim
  }
}

const enablePolygonVertexEditing = (polygon, entry) => {
  if (!polygon || polygon.annotationGeometry !== 'polygon') return
  polygon.__originalControls = polygon.__originalControls || polygon.controls
  if (polygon.__modifiedHandler) polygon.off('modified', polygon.__modifiedHandler)
  if (polygon.__vertexModifiedHandler) {
    polygon.off('moving', polygon.__vertexModifiedHandler)
    polygon.off('scaling', polygon.__vertexModifiedHandler)
    polygon.off('rotating', polygon.__vertexModifiedHandler)
  }
  polygon.edit = true
  polygon.hasBorders = false
  polygon.cornerStyle = 'circle'
  polygon.cornerColor = '#F56C6C'
  polygon.objectCaching = false
  polygon.controls = polygon.points.reduce((acc, _point, index) => {
    acc[`p${index}`] = new fabric.Control({
      positionHandler: createPolygonPositionHandler(index),
      actionHandler: createAnchorWrapper(index > 0 ? index - 1 : polygon.points.length - 1, createPolygonActionHandler(index)),
      actionName: 'modifyPolygon',
      pointIndex: index,
    })
    return acc
  }, {})
  polygon.setCoords()
}

const disablePolygonVertexEditing = (polygon) => {
  if (!polygon) return
  polygon.edit = false
  polygon.hasBorders = true
  polygon.controls = polygon.__originalControls || fabric.Object.prototype.controls
  polygon.setCoords()
}

const toggleResidualEditing = (id, nextState = null) => {
  const entry = getAnnotationEntry(id)
  if (!entry || !canEditResidualPolygon(entry) || props.readonly) return
  const polygon = getAnnotationMainObject(entry)
  if (!polygon) return

  const shouldEnable = nextState ?? editingAnnotationId.value !== id
  if (editingAnnotationId.value && editingAnnotationId.value !== id) {
    const prev = getAnnotationEntry(editingAnnotationId.value)
    if (prev) {
      const prevPolygon = getAnnotationMainObject(prev)
      disablePolygonVertexEditing(prevPolygon)
    }
  }

  if (shouldEnable) {
    enablePolygonVertexEditing(polygon, entry)
    editingAnnotationId.value = id
    selectAnnotation(id)
    ElMessage.info('拖动顶点可编辑残差轮廓，完成后点击“完成编辑”')
  } else {
    disablePolygonVertexEditing(polygon)
    editingAnnotationId.value = null
    syncAnnotationCompanionObjects(entry, { markResidualEdited: true })
  }
}

const clearResidualResults = () => {
  if (!fCanvas) return
  if (editingAnnotationId.value) {
    const editingEntry = getAnnotationEntry(editingAnnotationId.value)
    if (editingEntry) toggleResidualEditing(editingEntry.id, false)
  }
  removeAnnotationsBySources(['subspace', 'subspace_edited'], { silent: true })
  fCanvas.getObjects().forEach(obj => {
    if (obj.isHeatmap || obj.isAnomalyContour) fCanvas.remove(obj)
  })
  subspaceResult.value = null
  selectedAnnotationId.value = selectedAnnotationId.value && getAnnotationEntry(selectedAnnotationId.value) ? selectedAnnotationId.value : null
  fCanvas.renderAll()
  ElMessage.success('已清除残差结果')
}


const drawPolygon = (flatPoints, source = 'manual', label = currentDefectType.value) => {
  const polygonPoints  = formatPointsToFabric(flatPoints)
  const cType          = label || currentDefectType.value
  const style          = defectStyles[cType] || defectStyles.pore
  const defectPolygon  = new fabric.Polygon(polygonPoints, {
    fill: style.fill, stroke: style.stroke, strokeWidth: 2,
    selectable: !props.readonly, objectCaching: false
  })
  defectPolygon.annotationRole = 'main'
  defectPolygon.defectLabel = cType
  defectPolygon.annotationGeometry = 'polygon'
  defectPolygon.modelSource = source
  fCanvas.add(defectPolygon)
  const labelObj = addDefectLabel(polygonPoints, cType)
  fCanvas.renderAll()
  registerAnnotation({ objects: [defectPolygon, labelObj], label: cType, geometry: 'polygon', source: defectPolygon.modelSource || 'manual' })
}

const drawPolyline = (flatPoints, widthPx = 5, source = 'manual') => {
  const linePoints = formatPointsToFabric(flatPoints)
  const lineWidth = Math.max(1, Number(widthPx || 5) * globalImageScale)
  const defectPolyline = new fabric.Polyline(linePoints, {
    fill: '',
    stroke: '#00BFFF',
    strokeWidth: lineWidth,
    strokeLineCap: 'round',
    strokeLineJoin: 'round',
    selectable: !props.readonly,
    objectCaching: false
  })
  defectPolyline.annotationRole = 'main'
  defectPolyline.defectLabel = 'crack'
  defectPolyline.annotationGeometry = 'polyline'
  defectPolyline.widthPx = Number(widthPx || 5)
  defectPolyline.modelSource = source

  const centerline = new fabric.Polyline(linePoints, {
    fill: '',
    stroke: '#003A8C',
    strokeWidth: 1,
    strokeDashArray: [4, 4],
    selectable: false,
    evented: false,
    objectCaching: false
  })
  centerline.isCenterlineGuide = true

  fCanvas.add(defectPolyline)
  fCanvas.add(centerline)
  const label = addDefectLabel(linePoints, 'crack', '裂纹中心线')
  fCanvas.renderAll()
  registerAnnotation({
    objects: [defectPolyline, centerline, label],
    label: 'crack',
    geometry: 'polyline',
    source: defectPolyline.modelSource || 'manual',
    widthPx: defectPolyline.widthPx,
  })
}

const executeSamSeg = async (x, y) => {
  isSamInferencing.value = true
  loadingText.value = 'SAM VFM 零样本边缘提取中...'
  try {
    const response = await triggerSamPoint(props.imageId, x, y)
    const polygons  = response.data.polygons
    if (polygons && polygons.length > 0) {
      ElMessage.success('边缘提取成功！')
      drawPolygon(polygons[0], 'sam')
    } else {
      ElMessage.warning('该区域未提取到明显边缘')
    }
  } catch (error) {
    console.error('SAM 推理失败', error)
  } finally {
    isSamInferencing.value = false
  }
}

const drawModelDetections = (detections, successPrefix) => {
  if (!detections || detections.length === 0) {
    ElMessage.success('该零件为良品，未发现表面缺陷。')
    return
  }

  detections.forEach(defect => {
    const scaledPoints = defect.points.map(p => ({
      x: (p.x ?? p[0]) * globalImageScale,
      y: (p.y ?? p[1]) * globalImageScale
    }))

    const style = defectStyles[defect.label] || defectStyles.pore
    const polygon = new fabric.Polygon(scaledPoints, {
      fill: style.fill,
      stroke: style.stroke,
      strokeWidth: 2 / fCanvas.getZoom(),
      objectCaching: false,
      transparentCorners: false,
      cornerColor: '#F56C6C',
      selectable: !props.readonly
    })
    polygon.annotationRole = 'main'
    polygon.defectLabel = defect.label
    polygon.annotationGeometry = 'polygon'
    polygon.modelScore = defect.score
    polygon.modelSource = defect.source || 'model'

    fCanvas.add(polygon)
    const labelObj = addDefectLabel(scaledPoints, defect.label)
    registerAnnotation({
      objects: [polygon, labelObj],
      label: defect.label,
      geometry: 'polygon',
      source: polygon.modelSource || 'model',
    })
  })

  fCanvas.renderAll()
  ElMessage.success(`${successPrefix}：发现 ${detections.length} 处缺陷！`)
}

const runYOLO = async () => {
  if (isInferencing.value || props.readonly) return
  setMode('ai-yolo')
  isInferencing.value = true
  loadingText.value   = 'YOLO+SAHI 切片扫描中...'
  try {
    const response    = await triggerYoloSahi(props.imageId)
    const detections  = response.data
    drawModelDetections(detections, 'YOLO+SAHI 拦截成功')
  } catch (error) {
    console.error('推理引擎调用失败', error)
  } finally {
    isInferencing.value = false
  }
}

const runUNet = async () => {
  if (isUnetInferencing.value || props.readonly) return
  setMode('ai-unet')
  isUnetInferencing.value = true
  loadingText.value = 'U-Net 语义分割推理中...'
  try {
    const response = await triggerUnet(props.imageId)
    const detections = response.data || []
    drawModelDetections(detections, 'U-Net 精细分割完成')
  } catch (error) {
    console.error('U-Net 推理失败', error)
  } finally {
    isUnetInferencing.value = false
  }
}

const submitToDatabase = async () => {
  if (!fCanvas || props.readonly) return
  isSaving.value = true
  try {
    const objects = fCanvas.getObjects().filter(obj => obj.annotationGeometry && obj.defectLabel && Array.isArray(obj.points))
    if (objects.length === 0) {
      ElMessage.warning('画板上没有标注数据，无法提交')
      return
    }
    const payloadPolygons = objects.map(obj => {
      const matrix = obj.calcTransformMatrix()
      const realPoints = obj.points.map(p => {
        const p_new  = new fabric.Point(p.x - obj.pathOffset.x, p.y - obj.pathOffset.y)
        const absPoint = fabric.util.transformPoint(p_new, matrix)
        return [Math.round(absPoint.x / globalImageScale), Math.round(absPoint.y / globalImageScale)]
      })
      const geometry = obj.annotationGeometry || 'polygon'
      const payload = {
        label: obj.defectLabel || 'pore',
        points: realPoints,
        geometry,
        source: obj.modelSource || 'manual'
      }
      if (geometry === 'polyline') payload.width_px = Number(obj.widthPx || crackWidthPx.value || 5)
      return payload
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
  setMode('ai-subspace')
  subspaceImportDefectType.value = currentDefectType.value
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
  if (annotationList.value.some(item => item.source === 'subspace_edited')) {
    try {
      await ElMessageBox.confirm('重新分析将替换已修订的残差标注，是否继续？', '覆盖残差修订', {
        confirmButtonText: '继续分析',
        cancelButtonText: '取消',
        type: 'warning',
      })
    } catch {
      return
    }
  }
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

    clearResidualResults()
    subspaceResult.value = data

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
        const defectType = subspaceImportDefectType.value
        const style = defectStyles[defectType] || defectStyles.pore
        const polygon = new fabric.Polygon(scaledPoints, {
          fill: style.fill,
          stroke: style.stroke,
          strokeWidth: 2,
          objectCaching: false,
          transparentCorners: false,
          selectable: !props.readonly,
          evented: true,
          isAnomalyContour: true
        })
        polygon.annotationRole = 'main'
        polygon.defectLabel = defectType
        polygon.annotationGeometry = 'polygon'
        polygon.modelScore = contour.score
        polygon.modelSource = 'subspace'
        fCanvas.add(polygon)

        const labelObj = addDefectLabel(scaledPoints, defectType)
        if (labelObj) labelObj.isAnomalyContour = true
        registerAnnotation({ objects: [polygon, labelObj], label: defectType, geometry: 'polygon', source: 'subspace' })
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
  if (!newUrl || !fCanvas) return
  loadRealImage(newUrl)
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
  min-height: 0;
}

/* 只读横幅 */
.readonly-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: var(--app-warning-soft);
  border: 1px solid color-mix(in srgb, var(--app-warning) 35%, transparent);
  border-radius: 6px;
  color: var(--app-warning);
  font-size: 13px;
  font-weight: 500;
  flex-shrink: 0;
}

.toolbar {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 6px 0;
  flex-shrink: 0;
}

.mode-toolbar,
.subspace-inline-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.mode-group {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  background: color-mix(in srgb, var(--app-surface-muted) 74%, transparent);
}

.manual-group {
  flex: 1 1 auto;
  min-width: 360px;
}

.toolbar-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.toolbar-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--app-text-faint);
  min-width: 52px;
  flex-shrink: 0;
}

.toolbar-spacer {
  flex: 1;
}

.active-mode-badge {
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid var(--app-border);
  color: var(--app-text-soft);
  font-size: 12px;
  background: var(--app-surface-muted);
}

.active-mode-badge.active {
  color: var(--app-primary);
  border-color: color-mix(in srgb, var(--app-primary) 45%, transparent);
  background: color-mix(in srgb, var(--app-primary) 10%, transparent);
}

.canvas-layout {
  display: flex;
  gap: 10px;
  flex: 1;
  min-height: 0;
}

.annotation-panel {
  width: 260px;
  flex: 0 0 260px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  background: var(--app-panel-surface);
  overflow: hidden;
}

.annotation-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid var(--app-border);
  font-weight: 600;
  color: var(--app-text);
}

.annotation-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 8px;
}

.annotation-empty {
  padding: 16px 12px;
  color: var(--app-text-muted);
  font-size: 13px;
}

.annotation-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  margin-bottom: 8px;
  background: color-mix(in srgb, var(--app-surface-muted) 70%, transparent);
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
}

.annotation-item:hover {
  border-color: color-mix(in srgb, var(--app-primary) 30%, var(--app-border));
}

.annotation-item.selected {
  border-color: color-mix(in srgb, var(--app-primary) 55%, transparent);
  background: color-mix(in srgb, var(--app-primary) 12%, var(--app-surface-muted));
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--app-primary) 18%, transparent);
}

.annotation-main {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.annotation-info {
  min-width: 0;
  flex: 1;
}

.annotation-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.annotation-label-select {
  width: 92px;
}

.annotation-title {
  font-size: 13px;
  color: var(--app-text);
  white-space: nowrap;
}

.annotation-meta {
  font-size: 11px;
  color: var(--app-text-faint);
}

.width-label {
  margin-left: -4px;
  color: var(--app-text-muted);
  font-size: 12px;
}

.canvas-wrapper {
  position: relative;
  flex: 1;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  overflow: hidden;
  background: linear-gradient(180deg, color-mix(in srgb, var(--app-canvas-surface) 96%, white 4%) 0%, var(--app-canvas-surface) 100%);
  min-height: min(72vh, 820px);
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
  color: color-mix(in srgb, var(--app-warning) 12%, transparent);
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
  color: var(--app-text-soft);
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