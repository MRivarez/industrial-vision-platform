import base64
import os
from typing import Any

import cv2
import numpy as np


def _decode_heatmap_data_url(heatmap_base64: str) -> bytes:
    encoded = heatmap_base64.split(',', 1)[1] if ',' in heatmap_base64 else heatmap_base64
    return base64.b64decode(encoded, validate=True)


def _decode_heatmap_image(heatmap_base64: str) -> np.ndarray:
    heatmap_bytes = np.frombuffer(_decode_heatmap_data_url(heatmap_base64), dtype=np.uint8)
    heatmap = cv2.imdecode(heatmap_bytes, cv2.IMREAD_COLOR)
    if heatmap is None:
        raise ValueError('热力图无法解码')
    return heatmap


def _read_target_image(target_image_path: str) -> np.ndarray:
    image = cv2.imread(target_image_path, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError('目标图像无法读取')
    return image


def _overlay_heatmap_on_target(target_image_path: str, heatmap_base64: str, alpha: float = 0.45) -> np.ndarray:
    target = _read_target_image(target_image_path)
    heatmap = _decode_heatmap_image(heatmap_base64)
    if heatmap.shape[:2] != target.shape[:2]:
        heatmap = cv2.resize(heatmap, (target.shape[1], target.shape[0]), interpolation=cv2.INTER_CUBIC)
    return cv2.addWeighted(target, 1 - alpha, heatmap, alpha, 0)


def _format_anomaly_label(contour: dict[str, Any]) -> str:
    score = contour.get('score')
    return f'Anomaly {score:.3f}' if isinstance(score, (int, float)) else 'Anomaly'


def _draw_contour_result(target_image_path: str, defect_contours: list[dict[str, Any]]) -> np.ndarray:
    image = _read_target_image(target_image_path)

    overlay = image.copy()
    for contour in defect_contours:
        points = contour.get('points') or []
        if len(points) < 3:
            continue
        pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
        cv2.fillPoly(overlay, [pts], (0, 0, 255))
        cv2.polylines(image, [pts], True, (0, 255, 255), 2, cv2.LINE_AA)
        x, y, _, _ = cv2.boundingRect(pts)
        text = _format_anomaly_label(contour)
        cv2.putText(image, text, (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)

    return cv2.addWeighted(overlay, 0.25, image, 0.75, 0)


def _add_panel_title(panel: np.ndarray, title: str) -> np.ndarray:
    title_h = 36
    titled = np.full((panel.shape[0] + title_h, panel.shape[1], 3), 255, dtype=np.uint8)
    titled[title_h:, :] = panel
    cv2.putText(titled, title, (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (15, 23, 42), 2, cv2.LINE_AA)
    return titled


def _build_side_by_side_figure(original: np.ndarray, heatmap_overlay: np.ndarray, result_image: np.ndarray) -> np.ndarray:
    panels = []
    target_h, target_w = original.shape[:2]
    for title, image in [('Original', original), ('Heatmap', heatmap_overlay), ('Result', result_image)]:
        if image.shape[:2] != (target_h, target_w):
            image = cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
        panels.append(_add_panel_title(image, title))
    spacer = np.full((panels[0].shape[0], 16, 3), 255, dtype=np.uint8)
    return np.hstack([panels[0], spacer, panels[1], spacer.copy(), panels[2]])


def save_subspace_result_images(
    image_id: int,
    target_image_path: str,
    heatmap_base64: str,
    defect_contours: list[dict[str, Any]],
    output_root: str,
) -> dict[str, str]:
    heatmap_dir = os.path.join(output_root, 'heatmaps')
    result_dir = os.path.join(output_root, 'subspace_results')
    figure_dir = os.path.join(output_root, 'subspace_figures')
    os.makedirs(heatmap_dir, exist_ok=True)
    os.makedirs(result_dir, exist_ok=True)
    os.makedirs(figure_dir, exist_ok=True)

    heatmap_path = os.path.join(heatmap_dir, f'heatmap_{image_id}.png')
    result_image_path = os.path.join(result_dir, f'subspace_result_{image_id}.png')
    figure_path = os.path.join(figure_dir, f'subspace_figure_{image_id}.png')

    heatmap_overlay = _overlay_heatmap_on_target(target_image_path, heatmap_base64)
    if not cv2.imwrite(heatmap_path, heatmap_overlay):
        raise ValueError('热力图保存失败')

    result_image = _draw_contour_result(target_image_path, defect_contours)
    if not cv2.imwrite(result_image_path, result_image):
        raise ValueError('标定结果图保存失败')

    figure_image = _build_side_by_side_figure(_read_target_image(target_image_path), heatmap_overlay, result_image)
    if not cv2.imwrite(figure_path, figure_image):
        raise ValueError('三联结果图保存失败')

    return {
        'heatmap_path': heatmap_path,
        'result_image_path': result_image_path,
        'figure_path': figure_path,
    }
