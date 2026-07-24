import torch
import cv2
import numpy as np
import torchvision.transforms as T
import base64
from app.core.config import settings
from app.engine.image_io import load_image_rgb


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

    def _normalize_ref_paths(self, ref_image_paths):
        if isinstance(ref_image_paths, str):
            return [ref_image_paths]
        return list(ref_image_paths)

    @staticmethod
    def _compute_local_min_residual(feat_tgt, ref_patch_tokens, pca_ratio=None):
        if not ref_patch_tokens:
            raise ValueError("至少需要一张参考图构建正常流形")
        if pca_ratio is None:
            pca_ratio = settings.SUBSPACE_PCA_RATIO
        residual_candidates = []
        for feat_ref in ref_patch_tokens:
            _, _, Vh_ref = torch.linalg.svd(feat_ref, full_matrices=False)
            max_rank = min(feat_ref.shape[0], feat_ref.shape[1])
            pca_rank = max(1, min(int(feat_ref.shape[1] * pca_ratio), max_rank))
            Vk = Vh_ref[:pca_rank, :].T
            P = Vk @ Vk.T
            feat_recon = feat_tgt @ P
            residual_candidates.append(torch.norm(feat_tgt - feat_recon, dim=1))
        return torch.stack(residual_candidates, dim=0).min(dim=0).values

    @torch.no_grad()
    def generate_anomaly_heatmap(self, target_image_path: str, ref_image_paths, threshold: float = None):
        """多参考正常流形比对：从多张正常图提取纯净子空间，投影目标图计算残差"""
        if threshold is None:
            threshold = settings.SUBSPACE_DEFAULT_THRESHOLD

        # 1. 收集多参考正常图 patch tokens
        normalized_ref_paths = self._normalize_ref_paths(ref_image_paths)
        if not normalized_ref_paths:
            raise ValueError("至少需要一张参考图构建正常流形")

        try:
            ref_patch_tokens = []
            for path in normalized_ref_paths:
                img_ref = load_image_rgb(path)
                tensor_ref = self.transform(img_ref).unsqueeze(0).to(self.device)
                feat_ref = self.model.forward_features(tensor_ref)['x_norm_patchtokens'].squeeze(0)
                ref_patch_tokens.append(feat_ref)

            # 2. 目标图特征提取与局部子空间最小残差融合
            img_tgt = load_image_rgb(target_image_path)
            orig_w, orig_h = img_tgt.size
            tensor_tgt = self.transform(img_tgt).unsqueeze(0).to(self.device)
            feat_tgt = self.model.forward_features(tensor_tgt)['x_norm_patchtokens'].squeeze(0)
            residual = self._compute_local_min_residual(feat_tgt, ref_patch_tokens)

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
            if blur_size > 1:
                if blur_size % 2 == 0:
                    blur_size += 1
                smoothed = cv2.GaussianBlur(heatmap_resized, (blur_size, blur_size), 0)
            else:
                smoothed = heatmap_resized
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
                    if len(contour) >= 3:
                        approx = contour
                    else:
                        continue
                mask_single = np.zeros_like(heatmap_resized, dtype=np.uint8)
                cv2.drawContours(mask_single, [contour], -1, 1, -1)
                selected_pixels = heatmap_resized[mask_single == 1]
                if selected_pixels.size == 0:
                    continue
                region_score = float(np.mean(selected_pixels))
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
        finally:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        return {
            "heatmap_base64": f"data:image/png;base64,{base64_heatmap}",
            "anomaly_score": round(anomaly_score, 4),
            "anomaly_mean": round(anomaly_mean, 4),
            "defect_contours": defect_contours,
            "heatmap_png_bytes": png_bytes,
        }