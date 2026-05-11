import os
import cv2
import numpy as np
from ultralytics import YOLO
import torch
from sahi import AutoDetectionModel
from sahi.predict import get_sliced_prediction
from app.core.config import settings


class YoloSahiEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(YoloSahiEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"

        self.custom_weight_path = settings.DEPLOYED_WEIGHT
        self.base_weight_path = settings.YOLO_BASE_WEIGHT
        self.fallback_weight_path = settings.YOLO_FALLBACK_WEIGHT

        # 初次加载模型
        self.active_weight = None
        self.load_model()
        self._initialized = True

    @property
    def model_path(self):
        return self.active_weight

    def load_model(self):
        """智能权重选择与SAHI引擎装填"""
        if os.path.exists(self.custom_weight_path):
            active_weight = self.custom_weight_path
            print(f"🔥 L2 Engine: 检测到工业专属微调权重！正在加载 {active_weight}")
        elif os.path.exists(self.base_weight_path):
            active_weight = self.base_weight_path
            print(f"⚠️ L2 Engine: 未检测到专属权重，使用基础模型 {active_weight} 兜底。")
        else:
            # 如果都不存在，尝试回退权重
            if os.path.exists(self.fallback_weight_path):
                active_weight = self.fallback_weight_path
            else:
                raise FileNotFoundError(
                    f"找不到任何可用权重文件！\n"
                    f"  专属权重: {self.custom_weight_path}\n"
                    f"  基础权重: {self.base_weight_path}\n"
                    f"请确保 yolo11s-seg.pt 已放置在 backend/models/ 目录下。"
                )

        self.active_weight = active_weight
        # 挂载SAHI模型
        self.detection_model = AutoDetectionModel.from_pretrained(
            model_type='yolov8',
            model_path=self.active_weight,  # 使用上面智能选择好的权重路径
            confidence_threshold=settings.SAHI_CONFIDENCE,
            device=self.device
        )

    def reload_model(self):
        """暴露给训练脚本的热更新接口"""
        print("🔄 L2 Engine 接收到热更新指令，正在重新装填神经网络...")
        self.load_model()
        print(f"✅ L2 Engine 神经网络热重载完成，运行在{self.device}")

    def predict_4k_image(self, image_path: str):
        """执行4K大图的切片推理，彻底规避显存溢出"""
        result = get_sliced_prediction(
            image_path,
            self.detection_model,
            slice_height=settings.SAHI_SLICE_SIZE,
            slice_width=settings.SAHI_SLICE_SIZE,
            overlap_height_ratio=settings.SAHI_OVERLAP_RATIO,
            overlap_width_ratio=settings.SAHI_OVERLAP_RATIO,
            postprocess_type="NMS",
            postprocess_match_metric="IOU"
        )
        return result.to_coco_annotations()

    def predict(self, image_path: str):
        """执行SAHI切片推理，并解析为前端点阵格式"""
        print(f"🎯 启动 SAHI 战术扫描: {image_path}")

        result = get_sliced_prediction(
            image_path,
            self.detection_model,
            slice_height=settings.SAHI_SLICE_SIZE,
            slice_width=settings.SAHI_SLICE_SIZE,
            overlap_height_ratio=settings.SAHI_OVERLAP_RATIO,
            overlap_width_ratio=settings.SAHI_OVERLAP_RATIO
        )

        formatted_results = []

        # 遍历所有切片合并后的预测结果
        for pred in result.object_prediction_list:
            if pred.mask is not None:
                # SAHI的mask是布尔矩阵，需要将其转为多边形轮廓
                mask_array = pred.mask.bool_mask.astype(np.uint8) * 255
                # 寻找外轮廓
                contours, _ = cv2.findContours(mask_array, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

                for contour in contours:
                    # 过滤掉太小的噪点（少于3个点无法构成多边形）
                    if len(contour) >= 3:
                        # 降维并格式化为前端坐标对
                        points = [{"x": float(pt[0][0]), "y": float(pt[0][1])} for pt in contour]

                        formatted_results.append({
                            "label": pred.category.name,  # "pore" 或 "crack"
                            "score": float(pred.score.value),
                            "points": points
                        })

        print(f"✅ 扫描完毕，捕获缺陷数量: {len(formatted_results)}")
        return formatted_results