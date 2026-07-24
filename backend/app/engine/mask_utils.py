import cv2
import numpy as np

from app.core.config import settings


CLASS_TO_MASK_VALUE = {label: class_id + 1 for label, class_id in settings.CLASS_MAPPING.items()}
MASK_VALUE_TO_CLASS = {value: label for label, value in CLASS_TO_MASK_VALUE.items()}
DEFAULT_CRACK_WIDTH_PX = 5.0


def _clip_points(points, width, height):
    pts = np.array([[int(round(p[0])), int(round(p[1]))] for p in points], dtype=np.int32)
    if len(pts) == 0:
        return pts
    pts[:, 0] = np.clip(pts[:, 0], 0, width - 1)
    pts[:, 1] = np.clip(pts[:, 1], 0, height - 1)
    return pts


def _scale_points(points, scale_x, scale_y):
    return [[float(p[0]) * scale_x, float(p[1]) * scale_y] for p in points]


def normalize_annotation_item(item):
    label = item.get("label")
    geometry = item.get("geometry") or "polygon"
    points = item.get("points", [])
    width_px = item.get("width_px", DEFAULT_CRACK_WIDTH_PX)
    try:
        width_px = float(width_px)
    except (TypeError, ValueError):
        width_px = DEFAULT_CRACK_WIDTH_PX
    width_px = max(1.0, min(200.0, width_px))
    return {
        "label": label,
        "geometry": geometry,
        "points": points,
        "width_px": width_px,
        "source": item.get("source"),
    }


def draw_annotation_on_mask(mask, annotation, width, height, *, scale_x=1.0, scale_y=1.0, value=None, centerline=False):
    ann = normalize_annotation_item(annotation)
    label = ann["label"]
    if value is None:
        value = CLASS_TO_MASK_VALUE.get(label)
    if value is None:
        return False

    points = ann["points"]
    geometry = ann["geometry"]
    if not points:
        return False

    scaled_points = _scale_points(points, scale_x, scale_y)
    pts = _clip_points(scaled_points, width, height)

    if geometry == "polyline":
        if label != "crack" or len(pts) < 2:
            return False
        thickness = 1 if centerline else max(1, int(round(ann["width_px"] * (scale_x + scale_y) / 2)))
        cv2.polylines(mask, [pts], isClosed=False, color=int(value), thickness=thickness, lineType=cv2.LINE_8)
        if not centerline:
            radius = max(1, thickness // 2)
            for x, y in pts:
                cv2.circle(mask, (int(x), int(y)), radius, int(value), thickness=-1, lineType=cv2.LINE_8)
        return True

    if len(pts) < settings.QUALITY_MIN_POLYGON_POINTS:
        return False
    cv2.fillPoly(mask, [pts], int(value))
    return True


def annotations_to_semantic_mask(annotations, width, height, output_size=None):
    if output_size:
        out_w, out_h = output_size
        scale_x = out_w / width
        scale_y = out_h / height
    else:
        out_w, out_h = width, height
        scale_x = scale_y = 1.0

    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    for annotation in annotations:
        draw_annotation_on_mask(mask, annotation, out_w, out_h, scale_x=scale_x, scale_y=scale_y)
    return mask


def annotations_to_centerline_mask(annotations, width, height, output_size=None):
    if output_size:
        out_w, out_h = output_size
        scale_x = out_w / width
        scale_y = out_h / height
    else:
        out_w, out_h = width, height
        scale_x = scale_y = 1.0

    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    for annotation in annotations:
        ann = normalize_annotation_item(annotation)
        if ann["geometry"] != "polyline" or ann["label"] != "crack":
            continue
        draw_annotation_on_mask(
            mask,
            ann,
            out_w,
            out_h,
            scale_x=scale_x,
            scale_y=scale_y,
            value=255,
            centerline=True,
        )
    return mask


def annotation_to_yolo_polygons(annotation, width, height):
    ann = normalize_annotation_item(annotation)
    label = ann["label"]
    points = ann["points"]
    geometry = ann["geometry"]
    if label not in CLASS_TO_MASK_VALUE or not points:
        return []

    if geometry == "polygon":
        if len(points) < settings.QUALITY_MIN_POLYGON_POINTS:
            return []
        return [points]

    if geometry != "polyline" or label != "crack" or len(points) < 2:
        return []

    binary = np.zeros((height, width), dtype=np.uint8)
    draw_annotation_on_mask(binary, ann, width, height, value=255)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polygons = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 1:
            continue
        epsilon = max(1.0, 0.002 * cv2.arcLength(contour, True))
        approx = cv2.approxPolyDP(contour, epsilon, True)
        if len(approx) < settings.QUALITY_MIN_POLYGON_POINTS:
            continue
        polygons.append([[float(p[0][0]), float(p[0][1])] for p in approx])
    return polygons


def count_annotation_geometries(annotations):
    counts = {"polygon": 0, "polyline": 0}
    for annotation in annotations:
        geometry = normalize_annotation_item(annotation)["geometry"]
        if geometry in counts:
            counts[geometry] += 1
    return counts


def polygons_to_semantic_mask(polygons, width, height):
    return annotations_to_semantic_mask(polygons, width, height)


def semantic_mask_to_polygons(mask, min_area=20):
    annotations = []
    for value, label in MASK_VALUE_TO_CLASS.items():
        binary = (mask == value).astype(np.uint8) * 255
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area:
                continue
            epsilon = max(1.0, 0.002 * cv2.arcLength(contour, True))
            approx = cv2.approxPolyDP(contour, epsilon, True)
            if len(approx) < settings.QUALITY_MIN_POLYGON_POINTS:
                continue
            points = [{"x": float(p[0][0]), "y": float(p[0][1])} for p in approx]
            annotations.append({
                "label": label,
                "geometry": "polygon",
                "score": 1.0,
                "source": "unet",
                "points": points,
                "area": float(area),
            })
    return annotations
