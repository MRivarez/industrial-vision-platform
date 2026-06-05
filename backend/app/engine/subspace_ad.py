import torch
import cv2
import numpy as np
from PIL import Image
import torchvision.transforms as T
import base64
from app.core.config import settings


class SubspaceADEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SubspaceADEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"

        print("📥 正在从 TorchHub 拉取 DINOv2 视觉基础大模型...")
        self.model = torch.hub.load('facebookresearch/dinov2', settings.SUBSPACE_DINOV2_MODEL)
        self.model.to(self.device)
        self.model.eval()

        sz = settings.SUBSPACE_INPUT_SIZE
        self.transform = T.Compose([
            T.Resize((sz, sz)),
            T.ToTensor(),
            T.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        ])
        self._initialized = True
        print(f"✅ L3 Engine (SubspaceAD/DINOv2) Standby on {self.device}")

    @torch.no_grad()
    def generate_anomaly_heatmap(self, target_image_path: str, ref_image_path: str, threshold: float = None):
        """双图流形比对：从基准图提取纯净子空间，投影目标图计算残差"""
        if threshold is None:
            threshold = settings.SUBSPACE_DEFAULT_THRESHOLD

        # 1. 构建纯净背景子空间
        img_ref = Image.open(ref_image_path).convert('RGB')
        tensor_ref = self.transform(img_ref).unsqueeze(0).to(self.device)
        feat_ref = self.model.forward_features(tensor_ref)['x_norm_patchtokens'].squeeze(0)

        U_ref, S_ref, Vh_ref = torch.linalg.svd(feat_ref, full_matrices=False)
        pca_rank = int(feat_ref.shape[1] * settings.SUBSPACE_PCA_RATIO)
        Vk = Vh_ref[:pca_rank, :].T
        P = Vk @ Vk.T

        # 2. 目标图特征提取与残差计算
        img_tgt = Image.open(target_image_path).convert('RGB')
        orig_w, orig_h = img_tgt.size
        tensor_tgt = self.transform(img_tgt).unsqueeze(0).to(self.device)
        feat_tgt = self.model.forward_features(tensor_tgt)['x_norm_patchtokens'].squeeze(0)

        feat_recon = feat_tgt @ P
        residual = torch.norm(feat_tgt - feat_recon, dim=1)

        # 3. 热力图生成与渲染
        h_feat = w_feat = settings.SUBSPACE_INPUT_SIZE // 14
        anomaly_map = residual.reshape(h_feat, w_feat).cpu().numpy()
        anomaly_map = (anomaly_map - anomaly_map.min()) / (anomaly_map.max() - anomaly_map.min() + 1e-8)

        anomaly_score = float(np.percentile(anomaly_map, settings.SUBSPACE_ANOMALY_PERCENTILE))
        anomaly_mean = float(np.mean(anomaly_map))

        heatmap_resized = cv2.resize(anomaly_map, (orig_w, orig_h), interpolation=cv2.INTER_CUBIC)
        heatmap_uint8 = np.uint8(255 * heatmap_resized)
        heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)

        # 缺陷轮廓提取（平滑 → 二值 → 形态学 → 轮廓 → 过滤 → 简化）
        blur_size = settings.SUBSPACE_CONTOUR_BLUR_SIZE
        blur_size = blur_size if (blur_size > 1 and blur_size % 2 == 1) else max(3, blur_size | 1)
        smoothed = cv2.GaussianBlur(heatmap_resized, (blur_size, blur_size), 0) if blur_size > 1 else heatmap_resized
        binary_mask = (smoothed > threshold).astype(np.uint8) * 255
        morph_k = settings.SUBSPACE_MORPH_KERNEL_SIZE
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (morph_k, morph_k))
        binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel)
        binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        defect_contours = []
        eps_ratio = settings.SUBSPACE_CONTOUR_APPROX_EPS_RATIO
        for contour in contours:
            area_px = cv2.contourArea(contour)
            if area_px < settings.SUBSPACE_MIN_CONTOUR_AREA:
                continue
            approx = cv2.approxPolyDP(contour, eps_ratio * cv2.arcLength(contour, True), True)
            if len(approx) < 3:
                continue
            mask_single = np.zeros_like(heatmap_resized, dtype=np.uint8)
            cv2.drawContours(mask_single, [contour], -1, 1, -1)
            region_score = float(np.mean(heatmap_resized[mask_single == 1]))
            x, y, w, h = cv2.boundingRect(contour)
            defect_contours.append({
                "label": "anomaly",
                "geometry": "polygon",
                "source": "subspace",
                "score": round(region_score, 4),
                "area_px": int(area_px),
                "bbox": [x, y, w, h],
                "points": [[int(p[0][0]), int(p[0][1])] for p in approx],
            })
        defect_contours.sort(key=lambda c: (-c["score"], -c["area_px"]))
        defect_contours = defect_contours[:settings.SUBSPACE_MAX_CONTOURS]

        _, buffer = cv2.imencode('.png', heatmap_color)
        base64_heatmap = base64.b64encode(buffer).decode('utf-8')
        png_bytes = buffer.tobytes()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return {
            "heatmap_base64": f"data:image/png;base64,{base64_heatmap}",
            "anomaly_score": round(anomaly_score, 4),
            "anomaly_mean": round(anomaly_mean, 4),
            "defect_contours": defect_contours,
            "heatmap_png_bytes": png_bytes,
        }