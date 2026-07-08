"""
core.py — ViT 注意力分析 + 4 个客观指标 + 热力图渲染

被 app.py（Web UI）和 server.py（Flask API）共用。
"""
import io
import base64
from typing import Tuple

import matplotlib
matplotlib.use("Agg")

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter
import matplotlib.pyplot as plt
from matplotlib import cm

from transformers import ViTImageProcessor, ViTModel


_MODEL = None
_PROCESSOR = None
_MODEL_NAME = "facebook/dino-vitb16"


def _load_model():
    global _MODEL, _PROCESSOR
    if _MODEL is None:
        print(f"[core] 加载模型 {_MODEL_NAME} ...")
        _PROCESSOR = ViTImageProcessor.from_pretrained(_MODEL_NAME)
        _MODEL = ViTModel.from_pretrained(_MODEL_NAME, output_attentions=True)
        _MODEL.eval()
        print("[core] 模型加载完成")
    return _MODEL, _PROCESSOR


def attention_rollout(attentions, discard_ratio: float = 0.9):
    """
    Attention Rollout（Abnar & Zuidema, 2020）：
    把 ViT 各层注意力矩阵累乘，得到 [CLS] 对各 patch 的全局注意力权重。

    attentions: tuple of (B, H, N, N) — 每层注意力
    返回: (B, N-1) — CLS 对每个图像 patch 的注意力分数
    """
    result = None
    for attn in attentions:
        attn_heads_mean = attn.mean(dim=1)
        flat = attn_heads_mean.view(attn_heads_mean.size(0), -1)
        n_drop = int(flat.size(1) * discard_ratio)
        idx = flat.topk(n_drop, dim=-1, largest=False).indices
        flat.scatter_(-1, idx, 0)
        attn_drop = flat.view_as(attn_heads_mean)

        N = attn_drop.size(-1)
        I = torch.eye(N, device=attn_drop.device).unsqueeze(0)
        a = (attn_drop + I) / (attn_drop + I).sum(dim=-1, keepdim=True)

        result = a if result is None else torch.matmul(a, result)

    cls_to_patches = result[:, 0, 1:]
    return cls_to_patches


def compute_saliency(image: Image.Image) -> Tuple[np.ndarray, np.ndarray]:
    """
    输入 PIL Image，返回 (saliency_2d, image_array)
    saliency_2d 已经 resize 到原图尺寸，归一化到 [0, 1]。
    """
    model, processor = _load_model()

    image = image.convert("RGB")
    img_array = np.array(image)
    H, W = img_array.shape[:2]

    inputs = processor(images=image, return_tensors="pt")

    with torch.no_grad():
        outputs = model(**inputs, output_attentions=True)

    rollout = attention_rollout(outputs.attentions)
    n_patches = rollout.shape[-1]
    grid_size = int(np.sqrt(n_patches))
    saliency_low = rollout.reshape(1, 1, grid_size, grid_size)

    saliency_full = F.interpolate(
        saliency_low, size=(H, W), mode="bilinear", align_corners=False
    )
    saliency = saliency_full.squeeze().numpy()

    saliency = gaussian_filter(saliency, sigma=min(H, W) * 0.015)
    saliency = (saliency - saliency.min()) / (saliency.max() - saliency.min() + 1e-8)
    saliency = saliency ** 0.5

    return saliency, img_array


def compute_metrics(saliency: np.ndarray) -> dict:
    """
    计算 4 个客观指标，所有数值控制在可解释范围。
    """
    h, w = saliency.shape

    grid = np.zeros((3, 3))
    third_h, third_w = h // 3, w // 3
    for i in range(3):
        for j in range(3):
            cell = saliency[i*third_h:(i+1)*third_h, j*third_w:(j+1)*third_w]
            grid[i, j] = cell.mean()
    grid_norm = grid / grid.sum()

    flat = grid_norm.flatten()
    sorted_idx = np.argsort(flat)[::-1]
    labels = ["左上","上中","右上","左中","中央","右中","左下","下中","右下"]
    top3 = []
    for k in range(3):
        idx = sorted_idx[k]
        top3.append({
            "rank": k + 1,
            "zone": labels[idx],
            "ratio": float(flat[idx]),
        })

    p = flat / flat.sum()
    p_nonzero = p[p > 0]
    entropy = float(-np.sum(p_nonzero * np.log(p_nonzero)) / np.log(len(flat)))

    center_density = float(grid_norm[1, 1] / (1/9))

    edge_band = saliency.copy()
    inner_h, inner_w = int(h * 0.1), int(w * 0.1)
    edge_band[inner_h:-inner_h, inner_w:-inner_w] = np.nan
    edge_mean = float(np.nanmean(edge_band))
    overall_mean = float(saliency.mean())
    edge_neglect = 1.0 - (edge_mean / (overall_mean + 1e-8))

    return {
        "top3": top3,
        "entropy": round(entropy, 3),
        "center_density": round(center_density, 3),
        "edge_neglect": round(max(0, edge_neglect), 3),
        "grid": grid_norm.round(4).tolist(),
    }


def render_heatmap(saliency: np.ndarray, img_array: np.ndarray) -> Image.Image:
    """
    生成三联图：原图 / 热力图 / 叠加。
    返回 PIL Image。
    """
    H, W = img_array.shape[:2]

    h, w = saliency.shape
    neighborhood = max(20, int(min(h, w) * 0.06))
    local_max = maximum_filter(saliency, size=neighborhood) == saliency
    threshold = np.percentile(saliency, 90)
    peaks_mask = local_max & (saliency > threshold)
    peak_coords = np.argwhere(peaks_mask)
    peak_values = saliency[peaks_mask]
    if len(peak_values) > 0:
        top_idx = np.argsort(peak_values)[::-1][:3]
        top_peaks = peak_coords[top_idx]
    else:
        top_peaks = []

    fig, axes = plt.subplots(1, 3, figsize=(21, 7))

    axes[0].imshow(img_array)
    axes[0].set_title("Original", fontsize=14, fontweight="bold")
    axes[0].axis("off")

    axes[1].imshow(saliency, cmap="turbo")
    axes[1].set_title("Attention Heatmap", fontsize=14, fontweight="bold")
    axes[1].axis("off")

    axes[2].imshow(img_array)
    axes[2].imshow(saliency, cmap="turbo", alpha=0.55)
    for rank, (py, px) in enumerate(top_peaks, 1):
        circle = plt.Circle(
            (px, py), min(H, W) * 0.025,
            fill=False, edgecolor="white", linewidth=2.5
        )
        axes[2].add_patch(circle)
        axes[2].annotate(
            f"{rank}", (px, py), color="white",
            fontsize=16, fontweight="bold",
            ha="center", va="center"
        )
    axes[2].set_title("Top Hotspots", fontsize=14, fontweight="bold")
    axes[2].axis("off")

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf)


def image_to_base64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def analyze(image: Image.Image) -> dict:
    """
    一站式：给一张 PIL Image，返回包含热力图 base64 + 4 指标的字典。
    这是给后端 / CLI 调用的统一入口。
    """
    saliency, img_array = compute_saliency(image)
    metrics = compute_metrics(saliency)
    heatmap_img = render_heatmap(saliency, img_array)
    return {
        "heatmap_base64": image_to_base64(heatmap_img),
        "metrics": metrics,
        "image_size": [img_array.shape[1], img_array.shape[0]],
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python core.py <图片路径>")
        sys.exit(1)

    image_path = sys.argv[1]
    img = Image.open(image_path)
    result = analyze(img)

    out_path = image_path.rsplit(".", 1)[0] + "_attention.png"
    base64.b64decode(result["heatmap_base64"])
    img_data = base64.b64decode(result["heatmap_base64"])
    with open(out_path, "wb") as f:
        f.write(img_data)

    print(f"\n已保存热力图: {out_path}")
    print(f"\n=== 4 个客观指标 ===")
    print(f"注意力熵 (0-1): {result['metrics']['entropy']}  (越低=越聚焦)")
    print(f"中央区密度比: {result['metrics']['center_density']}  (=1为均匀，>1为偏中央)")
    print(f"边缘忽视度 (0-1): {result['metrics']['edge_neglect']}  (越高=边缘越被忽略)")
    print(f"\nTop 3 热点区:")
    for p in result['metrics']['top3']:
        print(f"  #{p['rank']}  {p['zone']}  占比 {p['ratio']:.1%}")
