"""
小目标检测对比实验 — 评估脚本
计算 mAP/Precision/Recall/F1/FPS 并生成可视化对比
"""

import os
import time
import json
import numpy as np

# 关闭 ultralytics 在线同步，避免 SSL 问题
from ultralytics.utils import SETTINGS
SETTINGS.update({"sync": False, "hub": False})

# Monkey-patch: 禁止 attempt_download_asset 联网，仅使用本地文件
import ultralytics.utils.downloads as _downloads
_original_attempt = _downloads.attempt_download_asset

def _local_only_attempt(file, repo='ultralytics/assets', release='v8.4.0', **kwargs):
    """只检查本地文件，不尝试联网下载"""
    import os as _os
    if _os.path.exists(file):
        return file
    # 检查默认下载目录
    for _d in ['', 'weights', '../weights']:
        _p = _os.path.join(_d, file)
        if _os.path.exists(_p):
            return _p
    # 实在找不到才尝试原始函数（但捕获网络异常）
    try:
        return _original_attempt(file, repo, release, **kwargs)
    except Exception:
        raise FileNotFoundError(f"权重文件不存在且无法下载: {file}")

_downloads.attempt_download_asset = _local_only_attempt

from ultralytics import YOLO

DATA_YAML = os.path.join(os.path.dirname(__file__), "data.yaml")
RUNS_DIR = os.path.join(os.path.dirname(__file__), "runs", "detect")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# 三个模型配置（注意：实际路径中有嵌套的 runs/detect）
MODELS = [
    {"name": "YOLOv8n", "weight": "runs/detect/runs/detect/yolov8n_tinyperson/weights/best.pt"},
    {"name": "YOLOv8s", "weight": "runs/detect/runs/detect/yolov8s_tinyperson/weights/best.pt"},
    {"name": "YOLOv8m", "weight": "runs/detect/runs/detect/yolov8m_tinyperson/weights/best.pt"},
]

def evaluate_model(info):
    name = info["name"]
    weight_path = os.path.join(os.path.dirname(__file__), info["weight"])

    if not os.path.exists(weight_path):
        print(f"[WARN] {name} 权重不存在: {weight_path}，跳过")
        return None

    print(f"\n{'='*60}")
    print(f"  评估: {name}")
    print(f"{'='*60}")

    model = YOLO(weight_path)

    # 1. 验证集评估 (用 test 集)
    metrics = model.val(data=DATA_YAML, split="test", batch=16, imgsz=960, device=0)

    # 2. 提取指标
    results = {
        "name": name,
        "mAP50": float(metrics.box.map50),
        "mAP50_95": float(metrics.box.map),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
    }
    results["f1_score"] = (
        2 * results["precision"] * results["recall"] / (results["precision"] + results["recall"])
        if (results["precision"] + results["recall"]) > 0 else 0
    )

    # 3. FPS 测量 — 在测试集上测推理速度
    print("\n  测量推理速度 (FPS)...")
    test_img_dir = os.path.join(
        os.path.dirname(__file__),
        r"小目标检测数据集\小目标检测数据集\images\test"
    )
    test_imgs = [os.path.join(test_img_dir, f) for f in os.listdir(test_img_dir)
                 if f.endswith(('.jpg', '.png', '.jpeg'))]

    if test_imgs:
        # 预热
        for _ in range(3):
            model.predict(test_imgs[:4], imgsz=960, device=0, verbose=False)

        # 计时 — 批量推理
        batch = test_imgs[:50]  # 用前50张测速
        start = time.time()
        model.predict(batch, imgsz=960, device=0, verbose=False, stream=False)
        elapsed = time.time() - start
        fps = len(batch) / elapsed
        results["fps"] = round(fps, 2)
        results["inference_time_ms"] = round(elapsed / len(batch) * 1000, 2)
    else:
        results["fps"] = 0
        results["inference_time_ms"] = 0

    # 4. 保存几张可视化结果
    vis_dir = os.path.join(RESULTS_DIR, name)
    os.makedirs(vis_dir, exist_ok=True)
    sample_imgs = test_imgs[:6]  # 取前6张
    model.predict(
        sample_imgs,
        imgsz=960,
        device=0,
        save=True,
        project=vis_dir,
        name="",
        exist_ok=True,
        conf=0.25,
        verbose=False,
    )
    print(f"  可视化结果保存至: {vis_dir}")

    return results

def print_summary(all_results):
    """打印汇总表格"""
    print(f"\n{'='*80}")
    print(f"  实验结果汇总")
    print(f"{'='*80}")
    header = f"{'模型':<12}{'mAP@0.5':<12}{'mAP@0.5:0.95':<16}{'Precision':<12}{'Recall':<12}{'F1-score':<12}{'FPS':<10}{'推理时间(ms)':<14}"
    print(header)
    print("-" * len(header))
    for r in all_results:
        print(
            f"{r['name']:<12}"
            f"{r['mAP50']:<12.4f}"
            f"{r['mAP50_95']:<16.4f}"
            f"{r['precision']:<12.4f}"
            f"{r['recall']:<12.4f}"
            f"{r['f1_score']:<12.4f}"
            f"{r['fps']:<10.1f}"
            f"{r['inference_time_ms']:<14.1f}"
        )
    print("-" * len(header))
    print()

    # 保存为 JSON 供报告使用
    json_path = os.path.join(RESULTS_DIR, "metrics.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"[OK] 指标已保存至: {json_path}")

if __name__ == "__main__":
    all_results = []
    for cfg in MODELS:
        r = evaluate_model(cfg)
        if r:
            all_results.append(r)

    if all_results:
        print_summary(all_results)
    else:
        print("[ERROR] 未找到任何训练完成的模型")
