import os

import cv2
import numpy as np
import torch
import torch.nn.functional as F

from app.core.config import settings
from app.engine.mask_utils import semantic_mask_to_polygons
from app.engine.unet_models import build_unet_model
from app.engine.unet_train import UNET_DEPLOYED_WEIGHT, UNET_STATUS


class UNetInferenceEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(UNetInferenceEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.active_weight = None
        self._initialized = True

    def _resolve_weight(self, weight_path=None):
        if weight_path and os.path.exists(weight_path):
            return weight_path
        candidate_path = UNET_STATUS.get("candidate_path", "")
        if candidate_path and os.path.exists(candidate_path):
            return candidate_path
        if os.path.exists(UNET_DEPLOYED_WEIGHT):
            return UNET_DEPLOYED_WEIGHT
        raise FileNotFoundError("没有可用的 U-Net 权重，请先完成 U-Net 训练")

    def load_model(self, weight_path=None):
        active_weight = self._resolve_weight(weight_path)
        if self.model is not None and self.active_weight == active_weight:
            return
        checkpoint = torch.load(active_weight, map_location=self.device)
        num_classes = checkpoint.get("num_classes", len(settings.CLASS_MAPPING) + 1)
        base_channels = checkpoint.get("base_channels", settings.UNET_BASE_CHANNELS)
        model = build_unet_model("unet", in_channels=1, num_classes=num_classes, base_channels=base_channels)
        model.load_state_dict(checkpoint["model_state"])
        model.to(self.device)
        model.eval()
        self.model = model
        self.active_weight = active_weight

    def reload_model(self):
        self.model = None
        self.active_weight = None
        self.load_model()

    @torch.no_grad()
    def predict(self, image_path, weight_path=None):
        self.load_model(weight_path)
        image_data = np.fromfile(image_path, dtype=np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError("无法读取图像")
        orig_h, orig_w = image.shape[:2]
        image_size = settings.UNET_IMAGE_SIZE
        resized = cv2.resize(image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        tensor = torch.from_numpy(resized.astype(np.float32) / 255.0).unsqueeze(0).unsqueeze(0).to(self.device)
        logits = self.model(tensor)
        probs = F.softmax(logits, dim=1)
        conf, pred = torch.max(probs, dim=1)
        pred_mask = pred.squeeze(0).cpu().numpy().astype(np.uint8)
        conf_map = conf.squeeze(0).cpu().numpy()
        pred_mask = cv2.resize(pred_mask, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)
        conf_map = cv2.resize(conf_map, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)

        annotations = semantic_mask_to_polygons(pred_mask, min_area=settings.UNET_MIN_AREA)
        for annotation in annotations:
            contour_mask = np.zeros((orig_h, orig_w), dtype=np.uint8)
            pts = np.array([[int(p["x"]), int(p["y"])] for p in annotation["points"]], dtype=np.int32)
            cv2.fillPoly(contour_mask, [pts], 1)
            region_conf = conf_map[contour_mask == 1]
            annotation["score"] = round(float(region_conf.mean()), 3) if region_conf.size else 0.0
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return annotations
