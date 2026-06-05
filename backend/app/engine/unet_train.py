import csv
import os
from datetime import datetime

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader

from app.core.config import settings
from app.db.database import DATA_DIR
from app.engine.unet_dataset import export_unet_training_dataset, UNET_DATASET_DIR
from app.engine.unet_models import build_unet_model

UNET_RUNS_DIR = os.path.join(DATA_DIR, "unet_runs")
UNET_DEPLOYED_WEIGHT = os.path.join(settings.MODELS_DIR, "best_unet.pth")
UNET_STATUS = {
    "is_training": False,
    "progress": "idle",
    "cancel": False,
    "candidate_path": "",
    "run_dir": "",
    "current_epoch": 0,
    "total_epochs": settings.UNET_EPOCHS,
    "metrics": None,
    "log": [],
}


class UNetSegmentationDataset(Dataset):
    def __init__(self, dataset_dir, split):
        self.image_dir = os.path.join(dataset_dir, "images", split)
        self.mask_dir = os.path.join(dataset_dir, "masks", split)
        self.items = []
        if not os.path.exists(self.image_dir):
            return
        for filename in sorted(os.listdir(self.image_dir)):
            stem = os.path.splitext(filename)[0]
            mask_path = os.path.join(self.mask_dir, f"{stem}_mask.png")
            image_path = os.path.join(self.image_dir, filename)
            if os.path.exists(mask_path):
                self.items.append((image_path, mask_path))

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        image_path, mask_path = self.items[index]
        image_data = np.fromfile(image_path, dtype=np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_GRAYSCALE)
        mask = cv2.imread(mask_path, cv2.IMREAD_UNCHANGED)
        if image is None or mask is None:
            raise ValueError(f"无法读取 U-Net 样本: {image_path}")
        if image.ndim == 3:
            image = image[..., 0]
        if mask.ndim == 3:
            mask = mask[..., 0]
        image = np.ascontiguousarray(image.astype(np.float32) / 255.0)
        mask = np.ascontiguousarray(mask.astype(np.int64))
        return torch.from_numpy(image).unsqueeze(0), torch.from_numpy(mask)


def dice_loss(logits, target, num_classes):
    probs = F.softmax(logits, dim=1)
    target_onehot = F.one_hot(target, num_classes=num_classes).permute(0, 3, 1, 2).float()
    dims = (0, 2, 3)
    intersection = torch.sum(probs * target_onehot, dims)
    cardinality = torch.sum(probs + target_onehot, dims)
    dice = (2.0 * intersection + 1e-6) / (cardinality + 1e-6)
    return 1.0 - dice.mean()


def _evaluate(model, loader, device, num_classes):
    model.eval()
    intersections = torch.zeros(num_classes, device=device)
    unions = torch.zeros(num_classes, device=device)
    with torch.no_grad():
        for images, masks in loader:
            images = images.to(device)
            masks = masks.to(device)
            preds = torch.argmax(model(images), dim=1)
            for cls in range(num_classes):
                pred_cls = preds == cls
                mask_cls = masks == cls
                intersections[cls] += torch.logical_and(pred_cls, mask_cls).sum()
                unions[cls] += torch.logical_or(pred_cls, mask_cls).sum()
    iou = (intersections + 1e-6) / (unions + 1e-6)
    return {
        "mIoU": float(iou.mean().item()),
        "background_IoU": float(iou[0].item()),
        "pore_IoU": float(iou[1].item()) if num_classes > 1 else 0.0,
        "crack_IoU": float(iou[2].item()) if num_classes > 2 else 0.0,
    }


def _log(message):
    UNET_STATUS["log"].append(message)
    UNET_STATUS["log"] = UNET_STATUS["log"][-300:]
    print(message)


def train_unet(selected_ids=None):
    os.makedirs(settings.MODELS_DIR, exist_ok=True)
    os.makedirs(UNET_RUNS_DIR, exist_ok=True)
    run_dir = os.path.join(UNET_RUNS_DIR, datetime.now().strftime("unet_%Y%m%d_%H%M%S"))
    os.makedirs(run_dir, exist_ok=True)

    UNET_STATUS.update({
        "is_training": True,
        "progress": "exporting",
        "cancel": False,
        "candidate_path": "",
        "run_dir": run_dir,
        "current_epoch": 0,
        "total_epochs": settings.UNET_EPOCHS,
        "metrics": None,
        "log": [],
    })

    try:
        summary = export_unet_training_dataset(selected_ids=selected_ids, image_size=settings.UNET_IMAGE_SIZE)
        _log(f"[U-Net] 数据集导出完成: {summary['exported']}")

        train_dataset = UNetSegmentationDataset(UNET_DATASET_DIR, "train")
        val_dataset = UNetSegmentationDataset(UNET_DATASET_DIR, "val")
        if len(train_dataset) == 0:
            raise ValueError("U-Net 训练集为空，请先封存可训练资产")
        if len(val_dataset) == 0:
            val_dataset = train_dataset

        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        num_classes = len(settings.CLASS_MAPPING) + 1
        model = build_unet_model("unet", in_channels=1, num_classes=num_classes, base_channels=settings.UNET_BASE_CHANNELS).to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=settings.UNET_LR, weight_decay=1e-4)
        ce_loss = nn.CrossEntropyLoss()

        train_loader = DataLoader(train_dataset, batch_size=settings.UNET_BATCH_SIZE, shuffle=True, num_workers=0)
        val_loader = DataLoader(val_dataset, batch_size=settings.UNET_BATCH_SIZE, shuffle=False, num_workers=0)

        best_score = -1.0
        best_path = os.path.join(run_dir, "best_unet.pth")
        metrics_csv = os.path.join(run_dir, "metrics.csv")
        UNET_STATUS["progress"] = "training"
        with open(metrics_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["epoch", "loss", "mIoU", "pore_IoU", "crack_IoU"])
            writer.writeheader()

            for epoch in range(1, settings.UNET_EPOCHS + 1):
                if UNET_STATUS["cancel"]:
                    UNET_STATUS["progress"] = "cancelled"
                    break
                model.train()
                total_loss = 0.0
                for images, masks in train_loader:
                    images = images.to(device)
                    masks = masks.to(device)
                    optimizer.zero_grad()
                    logits = model(images)
                    loss = ce_loss(logits, masks) + dice_loss(logits, masks, num_classes)
                    loss.backward()
                    optimizer.step()
                    total_loss += float(loss.item())

                avg_loss = total_loss / max(1, len(train_loader))
                metrics = _evaluate(model, val_loader, device, num_classes)
                row = {
                    "epoch": epoch,
                    "loss": round(avg_loss, 6),
                    "mIoU": round(metrics["mIoU"], 6),
                    "pore_IoU": round(metrics["pore_IoU"], 6),
                    "crack_IoU": round(metrics["crack_IoU"], 6),
                }
                writer.writerow(row)
                f.flush()

                UNET_STATUS["current_epoch"] = epoch
                UNET_STATUS["metrics"] = row
                _log(f"[U-Net] epoch {epoch}/{settings.UNET_EPOCHS} loss={row['loss']} mIoU={row['mIoU']} pore={row['pore_IoU']} crack={row['crack_IoU']}")

                if metrics["mIoU"] > best_score:
                    best_score = metrics["mIoU"]
                    torch.save({
                        "model_state": model.state_dict(),
                        "num_classes": num_classes,
                        "image_size": settings.UNET_IMAGE_SIZE,
                        "base_channels": settings.UNET_BASE_CHANNELS,
                        "metrics": row,
                    }, best_path)

        if not os.path.exists(best_path):
            raise ValueError("U-Net 训练未产出权重")
        UNET_STATUS["candidate_path"] = best_path
        if UNET_STATUS["progress"] != "cancelled":
            UNET_STATUS["progress"] = "completed"
        _log(f"[U-Net] 候选权重已生成: {best_path}")
    except Exception as e:
        UNET_STATUS["progress"] = f"error: {str(e)}"
        _log(f"[U-Net] 训练失败: {e}")
    finally:
        UNET_STATUS["is_training"] = False
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
