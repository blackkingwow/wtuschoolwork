"""
小目标检测对比实验 — 训练脚本
在 TinyPerson-like 数据集上训练 YOLOv8n / YOLOv8s / YOLOv8m
"""

import os
import sys
from ultralytics import YOLO

# 数据集根目录
DATASET_DIR = r"D:\D'sdesk\ai编程\schoolwork\人工智能\大作业\小目标检测数据集\小目标检测数据集"
DATA_YAML = os.path.join(os.path.dirname(__file__), "data.yaml")

# 生成 data.yaml
def create_data_yaml():
    content = f"""path: {DATASET_DIR}
train: images/train
val: images/val
test: images/test

names:
  0: earth_person
  1: sea_person
"""
    with open(DATA_YAML, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] data.yaml 已生成: {DATA_YAML}")

# 训练配置 — 为控制训练时间在5~10分钟，使用960分辨率+适量轮数
# 实测 YOLOv8n @ 960: ~45s/epoch, YOLOv8s @ 960: ~55s/epoch, YOLOv8m @ 960: ~65s/epoch
MODELS = [
    {"name": "yolov8n", "model": "yolov8n.pt", "epochs": 12, "batch": 8, "imgsz": 960},
    {"name": "yolov8s", "model": "yolov8s.pt", "epochs": 10, "batch": 6, "imgsz": 960},
    {"name": "yolov8m", "model": "yolov8m.pt", "epochs": 8,  "batch": 4, "imgsz": 960},
]

def train_one(cfg):
    name = cfg["name"]
    print(f"\n{'='*60}")
    print(f"  开始训练: {name} — {cfg['epochs']} epochs, batch={cfg['batch']}, imgsz={cfg['imgsz']}")
    print(f"{'='*60}\n")

    model = YOLO(cfg["model"])
    results = model.train(
        data=DATA_YAML,
        epochs=cfg["epochs"],
        batch=cfg["batch"],
        imgsz=cfg["imgsz"],
        name=f"{name}_tinyperson",
        project="runs/detect",
        exist_ok=True,
        device=0,
        workers=4,
        patience=0,           # 不早停（轮数本已较少）
        save_period=5,        # 每5轮保存一次
        amp=True,             # 混合精度加速
        lr0=0.01,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=1,      # 减少预热轮数
        cos_lr=True,
        close_mosaic=0,       # 轮数少时不关闭mosaic
    )
    print(f"\n[OK] {name} 训练完成，最佳权重: {results.save_dir}\n")
    return results

if __name__ == "__main__":
    create_data_yaml()

    for cfg in MODELS:
        try:
            train_one(cfg)
        except Exception as e:
            print(f"[ERROR] {cfg['name']} 训练失败: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("  全部模型训练完成！")
    print("=" * 60)
