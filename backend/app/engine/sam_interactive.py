import os
import torch
from ultralytics import SAM
from app.core.config import settings


class SamInteractiveEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SamInteractiveEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"

        sam_weight_path = settings.SAM_WEIGHT

        if not os.path.exists(sam_weight_path):
            raise FileNotFoundError(
                f"找不到 SAM 权重文件！\n"
                f"  期望路径: {sam_weight_path}\n"
                f"请将 mobile_sam.pt 放置在 backend/models/ 目录下。"
            )

        self.model = SAM(sam_weight_path)
        self._initialized = True
        print(f"✅ L1 Engine (MobileSAM) Standby on {self.device}")

    def predict_by_point(self, image_path: str, x: int, y: int):
        """接收前端传来的缺陷中心点 (x, y)，返回高精度多边形边界"""

        # SAM引擎原生支持points和labels参数
        # points=[x, y] 指定坐标；labels=[1] 表示该点是我们需要抠出的“前景（缺陷）”
        # retina_masks=True 确保输出高分辨率掩码以贴合真实边缘
        results = self.model.predict(
            image_path,
            device=self.device,
            points=[x, y],
            labels=[1],
            retina_masks=True,
            verbose=False  # 关闭终端刷屏打印
        )

        polygons = []
        for result in results:
            if result.masks is not None:
                # 提取SAM沿着灰度梯度抠出的轮廓坐标
                for mask_xy in result.masks.xy:
                    polygons.append(mask_xy.tolist())

        # 释放该次推理的显存碎片
        torch.cuda.empty_cache()
        return {"polygons": polygons}