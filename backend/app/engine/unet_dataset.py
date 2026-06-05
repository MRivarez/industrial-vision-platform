import json
import os
import random

import cv2
import numpy as np

from app.core.config import settings
from app.db.database import SessionLocal, DATA_DIR
from app.db.models import ImageRecord, ImageStatus
from app.engine.data_pipeline import safe_rmtree
from app.engine.mask_utils import (
    CLASS_TO_MASK_VALUE,
    annotations_to_centerline_mask,
    annotations_to_semantic_mask,
    count_annotation_geometries,
    normalize_annotation_item,
)
from sqlalchemy import select

UNET_DATASET_DIR = os.path.join(DATA_DIR, "unet_dataset")


def _read_image_unicode(path, flags=cv2.IMREAD_UNCHANGED):
    img_data = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(img_data, flags)


def _write_image_unicode(path, image):
    ext = os.path.splitext(path)[1] or ".png"
    ok, buffer = cv2.imencode(ext, image)
    if not ok:
        return False
    buffer.tofile(path)
    return True


def _split_records(records):
    records = list(records)
    rng = random.Random(settings.SPLIT_RANDOM_SEED)
    rng.shuffle(records)
    total = len(records)
    if total == 0:
        return {"train": [], "val": [], "test": []}
    if total == 1:
        return {"train": records, "val": [], "test": []}

    test_count = int(total * settings.TEST_SPLIT_RATIO)
    val_count = int(total * settings.VAL_SPLIT_RATIO)
    if total >= 3:
        test_count = max(1, test_count)
        val_count = max(1, val_count)
    if test_count + val_count >= total:
        val_count = max(0, val_count - (test_count + val_count - total + 1))

    return {
        "test": records[:test_count],
        "val": records[test_count:test_count + val_count],
        "train": records[test_count + val_count:],
    }


def export_unet_training_dataset(selected_ids=None, output_dir=None, image_size=None):
    if output_dir is None:
        output_dir = UNET_DATASET_DIR
    if image_size is None:
        image_size = settings.UNET_IMAGE_SIZE

    db = SessionLocal()
    safe_rmtree(output_dir)
    for split_name in ["train", "val", "test"]:
        os.makedirs(os.path.join(output_dir, "images", split_name), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "masks", split_name), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "centerlines", split_name), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "centerline_vectors", split_name), exist_ok=True)

    try:
        query = select(ImageRecord).where(ImageRecord.status == ImageStatus.TRAINING_READY)
        if selected_ids:
            query = query.where(ImageRecord.id.in_(selected_ids))
        records = db.execute(query).scalars().all()
        if not records:
            raise ValueError("没有可导出的 TRAINING_READY 数据")

        split_records = _split_records(records)
        exported = {"train": 0, "val": 0, "test": 0}
        annotation_counts = {"polygon": 0, "polyline": 0}
        centerline_images = 0
        skipped = []

        for split_name, split_items in split_records.items():
            for record in split_items:
                if not record.file_path or not os.path.exists(record.file_path):
                    skipped.append({"id": record.id, "reason": "image_missing"})
                    continue
                if not record.mask_path or not os.path.exists(record.mask_path):
                    skipped.append({"id": record.id, "reason": "mask_missing"})
                    continue

                image = _read_image_unicode(record.file_path)
                if image is None:
                    skipped.append({"id": record.id, "reason": "image_decode_failed"})
                    continue
                orig_h, orig_w = image.shape[:2]

                try:
                    with open(record.mask_path, "r", encoding="utf-8") as f:
                        polygons = json.load(f)
                except Exception as e:
                    skipped.append({"id": record.id, "reason": "mask_parse_failed", "detail": str(e)})
                    continue

                output_size = (image_size, image_size) if image_size else None
                mask_out = annotations_to_semantic_mask(polygons, orig_w, orig_h, output_size=output_size)
                centerline_out = annotations_to_centerline_mask(polygons, orig_w, orig_h, output_size=output_size)
                if image_size:
                    image_out = cv2.resize(image, (image_size, image_size), interpolation=cv2.INTER_AREA)
                else:
                    image_out = image

                geometry_counts = count_annotation_geometries(polygons)
                annotation_counts["polygon"] += geometry_counts["polygon"]
                annotation_counts["polyline"] += geometry_counts["polyline"]
                has_centerline = geometry_counts["polyline"] > 0
                if has_centerline:
                    centerline_images += 1

                base_name = f"ct_base_{record.id}"
                image_ext = os.path.splitext(record.file_path)[1] or ".png"
                image_path = os.path.join(output_dir, "images", split_name, f"{base_name}{image_ext}")
                mask_path = os.path.join(output_dir, "masks", split_name, f"{base_name}_mask.png")
                centerline_path = os.path.join(output_dir, "centerlines", split_name, f"{base_name}_centerline.png")
                centerline_json_path = os.path.join(output_dir, "centerline_vectors", split_name, f"{base_name}_centerline.json")
                _write_image_unicode(image_path, image_out)
                cv2.imwrite(mask_path, mask_out)
                cv2.imwrite(centerline_path, centerline_out)

                scale_x = (image_size / orig_w) if image_size else 1.0
                scale_y = (image_size / orig_h) if image_size else 1.0
                centerline_vectors = []
                for annotation in polygons:
                    ann = normalize_annotation_item(annotation)
                    if ann["geometry"] != "polyline" or ann["label"] != "crack":
                        continue
                    centerline_vectors.append({
                        "label": "crack",
                        "geometry": "polyline",
                        "width_px": ann["width_px"] * (scale_x + scale_y) / 2,
                        "points": [[p[0] * scale_x, p[1] * scale_y] for p in ann["points"]],
                        "source": ann.get("source") or "manual",
                    })
                with open(centerline_json_path, "w", encoding="utf-8") as f:
                    json.dump(centerline_vectors, f, ensure_ascii=False, indent=2)
                exported[split_name] += 1

        classes = {"background": 0, **CLASS_TO_MASK_VALUE}
        summary = {
            "output_dir": output_dir,
            "image_size": image_size,
            "exported": exported,
            "classes": classes,
            "annotations": annotation_counts,
            "centerline_images": centerline_images,
            "skipped": skipped,
        }
        with open(os.path.join(output_dir, "classes.json"), "w", encoding="utf-8") as f:
            json.dump(classes, f, ensure_ascii=False, indent=2)
        with open(os.path.join(output_dir, "export_summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        manifest = {
            "seed": settings.SPLIT_RANDOM_SEED,
            "ratios": {
                "train": round(1 - settings.VAL_SPLIT_RATIO - settings.TEST_SPLIT_RATIO, 4),
                "val": settings.VAL_SPLIT_RATIO,
                "test": settings.TEST_SPLIT_RATIO,
            },
            "splits": {split: [record.id for record in split_items] for split, split_items in split_records.items()},
            "counts": exported,
            "annotations": annotation_counts,
            "centerline_images": centerline_images,
            "skipped": skipped,
        }
        with open(os.path.join(output_dir, "split_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        summary["manifest"] = manifest
        return summary
    finally:
        db.close()
