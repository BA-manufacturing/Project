"""제출 파일. 사전학습 ResNet 특징 + 정상 패치 메모리뱅크 (PatchCore 를 단순화한 것).

    load_model(category)    채점용 모델. 카테고리는 쓰지 않고 사진마다 판별함 (src/router.py)
    load_category_model(c)  그 카테고리 모델 하나
    Model.score_map(images) (n, 256, 256) 이상 맵. 클수록 이상
    Model.score(images)     (n,) 이미지 점수
    Model.threshold         판정 임계값. `team.py cv --save` 로 저장한 값이 있으면 읽음

모델 코드는 전 카테고리 공통이고, 카테고리마다 다른 것은 아래 CONFIGS 의 옵션뿐임.
사용법은 README_TEAM.md 참고.
"""

import json

import numpy as np

from .features import blur, cnn_features, dino, dino_blocks_features, dino_features, dino_hf, pool, resnet, upsample
from .paths import ARTIFACTS

# 카테고리별 옵션. 각자 자기 카테고리 줄만 고칠 것. 없는 카테고리는 Model 의 기본값을 씀.
# 고친 뒤에는 그 카테고리를 다시 학습해야 반영됨 (main.py train --categories ...).
COMMON = dict(border=1, density=0.5)       # mech·med_08,09 공통
CONFIGS = {
    # elec·med_06,07 (장서연). 백본은 13개 모두 DINOv2 8·12블록 (ResNet18 대비 최종 점수 0.832→0.914, 13개 모두 상승).
    # 최종 점수 = (fold밖 F1 + AUROC + AUPRO) / 3. 옵션은 fold 배정 50번에서 +0.01 이상, 90% 이상 이길 때만 채택.
    # 근거: runs/exp/bb/final.csv, robust.csv (example/cached.py 로 잼)
    "elec_01": dict(backbone="dino_l8_12"),                                  # 0.848 -> 0.916
    "elec_02": dict(backbone="dino_l8_12"),                                  # 0.922 -> 0.942
    "elec_03": dict(backbone="dino_l8_12"),                                  # 0.875 -> 0.932
    # fg_thr: 20 이면 어두운 결함 2장이 마스크 밖으로 잘림. density·view_k: 드문 방향의 정상 사진 오탐 (0.798 -> 0.912)
    "elec_04": dict(backbone="dino_l8_12", fg_thr=12, top=0.01, density=0.5, view_k=3),   # 0.615 -> 0.912
    "elec_05": dict(backbone="dino_l8_12", fg_thr=12, top=0.05),            # 0.784 -> 0.913
    "elec_06": dict(backbone="dino_l8_12"),                                  # 0.785 -> 0.899
    "elec_07": dict(backbone="dino_l8_12", top=0.05),                       # 0.925 -> 0.934
    "elec_08": dict(backbone="dino_l8_12"),                                  # 0.915 -> 0.943
    "elec_09": dict(backbone="dino_l8_12"),                                  # 0.784 -> 0.902
    "elec_10": dict(backbone="dino_l8_12"),                                  # 0.920 -> 0.970
    "elec_11": dict(backbone="dino_l8_12"),                                  # 0.751 -> 0.898 (top 0.10 -> 기본 0.01: +0.024)
    "med_06": dict(backbone="dino_l8_12"),                                   # 0.883 -> 0.926
    "med_07": dict(backbone="dino_l8_12", density=0.5),                     # 0.812 -> 0.935 (density: +0.013)
    # agri·groc·med_01~05 (백지현)
    # glob: 물체 전체가 이상한 결함(변색, 쭈글쭈글함, 넓은 갈라짐). AUROC / AUPRO 전 -> 후
    "agri_03": dict(glob=20, pad=16),                               # 0.952 / 0.802 -> 0.982 / 0.812
    # 아래는 5-fold 로 확인한 값 (fold 밖 AUROC / AUPRO, ResNet18+glob 설정 -> 지금 설정)
    # color, glob_r18 가중치는 "정상 칸 거리의 보통 크기"의 0.25배, 0.4배로 잡은 것
    "agri_01": dict(backbone="dino", color=3.3, color_k=20),        # 0.851 / 0.685 -> 0.963 / 0.825
    "agri_02": dict(backbone="dino", glob_r18=5.8, color=3.6, color_k=20),   # 0.906 / 0.737 -> 0.982 / 0.838
    "agri_04": dict(backbone="dino", color=3.4, color_k=20),        # 0.901 / 0.769 -> 0.988 / 0.871
    "groc_01": dict(backbone="dino", glob_r18=5.5, color=3.5, color_k=20),   # 0.889 / 0.722 -> 0.965 / 0.892
    "groc_02": dict(glob=20, hires=True, color=2.1, color_k=20),    # 0.842 / 0.752 -> 0.874 / 0.793 (색은 AUPRO 만 올림. 4.2 는 F1 이 무너짐)
    "groc_03": dict(backbone="dino", fg_thr=40, depth=True, color=3.7),   # 0.869 / 0.827 -> 0.903 / 0.918
    "med_02": dict(depth=True, color=2.8),                          # 0.986 / 0.954 -> 1.000 / 0.979
    # top=0.03: 약하지만 넓은 결함(가장자리 깨짐)이 상위 1% 평균에서 묻힘. fold로 고른 F1 med_01 0.871 -> 0.919, med_04 0.903 -> 0.928
    "med_01": dict(top=0.03),                                       # AUROC 0.971 -> 0.980 (맵은 그대로)
    "med_04": dict(backbone="dino", glob=3, top=0.03),              # 0.956 / 0.815 -> 0.979 / 0.879
    "med_05": dict(backbone="dino"),                                # 0.944 / 0.929 -> 0.978 / 0.952
    # mech·med_08,09 (송유나). coreset·border·density 근거는 example/exp_coreset.py, exp_border.py, exp_density.py
    "mech_01": dict(coreset=True, border=1, density=0.5),
    "mech_02": dict(top=0.05, coreset=True, border=1, density=0.5),
    "mech_03": dict(**COMMON),
    "mech_04": dict(top=0.10, coreset=True, border=1, density=0.5),
    "mech_05": dict(**COMMON),
    "mech_06": dict(**COMMON),
    "mech_07": dict(top=0.10, coreset=True, border=1, density=0.5),
    "mech_08": dict(coreset=True, border=1, density=0.5),
    "mech_09": dict(**COMMON),
    "mech_10": dict(coreset=True, border=1, density=0.5),
    "mech_11": dict(**COMMON),
    "med_08":  dict(top=0.10, coreset=True, border=1, density=0.5),
    "med_09":  dict(coreset=True, border=1, density=0.5),
}


# 백본마다: 네트워크, 특징 함수, 사진 전체 특징(glob)에 쓸 차원이 시작하는 곳
BACKBONES = {
    "resnet18": (resnet, cnn_features, 128),     # layer2(128) + layer3(256). glob 은 layer3 만
    "dino": (dino, dino_features, 0),            # 마지막 층 384. glob 도 같은 특징
    "dino_l8_12": (dino_hf, dino_blocks_features, 384),   # 8·12번째 블록 384+384. glob 은 12번째 블록만
}


_NETS = {}


def shared_net(loader):
    """사전학습 네트워크를 한 번만 불러 같은 것을 나눠 씀 (모델 여러 개를 함께 들고 있을 때 메모리 절약).
    가중치는 고치지 않고 추론에만 쓰므로 결과는 따로 불렀을 때와 같음."""
    if loader not in _NETS:
        _NETS[loader] = loader()
    return _NETS[loader]


def foreground(images, thr, cell=8):
    """(n, 256, 256, 3) uint8 -> (n, 32, 32) bool. 배경보다 밝은 칸이 물체. cell=4 면 (n, 64, 64).

    thr 가 None 이면 마스크를 쓰지 않음 (전부 True).
    """
    n = len(images)
    if thr is None:
        return np.ones((n, 256 // cell, 256 // cell), bool)
    # shortcut: 어두운 배경을 가정한 고정 임계값, 배경이 밝은 카테고리는 fg_thr=None 으로 끌 것
    from scipy.ndimage import binary_dilation, label

    gray = np.asarray(images, np.float32).mean(axis=3, keepdims=True)
    fg = pool(gray, cell)[..., 0] > thr               # 칸 평균 밝기
    for i in range(n):                                # 사진마다 가장 큰 덩어리만 남김 (배경 반사광 제거)
        lab, k = label(fg[i])
        if k > 1:
            fg[i] = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    fg = binary_dilation(fg, structure=np.ones((1, 3, 3), bool), iterations=8 // cell)   # 8픽셀 넓힘 (테두리, 싹·돌출)
    fg[fg.mean(axis=(1, 2)) < 0.10] = True            # 물체를 못 찾은 사진은 마스크 포기
    return fg


def nearest(q, bank, skip=0):
    """q 의 각 행에서 bank 까지 (skip+1)번째로 가까운 거리. 사진 단위 비교용 (행이 수천 개 이하)."""
    d = (q ** 2).sum(1)[:, None] + (bank ** 2).sum(1)[None] - 2 * q @ bank.T
    return np.sqrt(np.maximum(np.sort(d, axis=1)[:, skip], 0))


def closest(q, bank, chunk=2048):
    """q 의 각 행에서 bank 까지 가장 가까운 거리. 행이 많아도 되게 나눠서 계산."""
    bsq = (bank ** 2).sum(1)
    out = np.empty(len(q), np.float32)
    for i in range(0, len(q), chunk):
        x = q[i:i + chunk]
        out[i:i + chunk] = np.sqrt(np.maximum(((x ** 2).sum(1)[:, None] + bsq[None] - 2 * x @ bank.T).min(1), 0))
    return out


def edge_depth(fg):
    """(n, 32, 32) bool -> 물체 테두리에서 몇 칸 안쪽인지 (배경 0, 테두리 1, ..., 4 이상은 4)."""
    from scipy.ndimage import distance_transform_edt

    return np.stack([np.minimum(distance_transform_edt(m), 4).astype(int) for m in fg])


def color_cells(images):
    """(n, 256, 256, 3) uint8 -> (n, 64, 64, 4). 4픽셀 칸의 평균 색(RGB)과 밝기의 고르지 않은 정도."""
    x = np.asarray(images, np.float32)
    g = x.mean(3, keepdims=True)
    return np.concatenate([pool(x, 4), np.sqrt(np.maximum(pool(g ** 2, 4) - pool(g, 4) ** 2, 0))], -1)


def color_sub(images):
    """(n, 256, 256, 3) -> (n, 32, 32, 4, 4). 8픽셀 칸마다 그 안의 4픽셀 칸 4개의 색 (color_cells 를 칸별로 묶은 것)."""
    c = color_cells(images)
    return c.reshape(len(c), 32, 2, 32, 2, 4).transpose(0, 1, 3, 2, 4, 5).reshape(len(c), 32, 32, 4, 4)


def near_colors(q, qc, bank, bcol, k, chunk=2048):
    """칸 특징 q 마다 bank 에서 닮은 칸 k개를 찾아, 가장 가까운 거리와 "그 k칸의 색"까지의 색 거리를 돌려줌.

    q (m, d), qc (m, 4, 4), bank (N, d), bcol (N, 4, 4) -> (m,), (m, 4).
    """
    bsq = (bank ** 2).sum(1)
    g, c = np.empty(len(q), np.float32), np.empty((len(q), 4), np.float32)
    for i in range(0, len(q), chunk):
        v = q[i:i + chunk]
        d = (v ** 2).sum(1)[:, None] + bsq[None] - 2 * v @ bank.T
        g[i:i + chunk] = np.sqrt(np.maximum(d.min(1), 0))
        cand = bcol[np.argpartition(d, k - 1, 1)[:, :k]].reshape(len(v), 1, k * 4, 4)      # 닮은 칸 k개의 색 4k개
        c[i:i + chunk] = np.sqrt(((qc[i:i + chunk][:, :, None] - cand) ** 2).sum(-1)).min(-1)
    return g, c


def padded(feat, net, images, pad, **kw):
    """사진을 반사 패딩해서 특징을 뽑고, 패딩에 해당하는 바깥 칸은 잘라 냄. pad=0 이면 그대로."""
    if not pad:
        return feat(net, images, **kw)
    c = pad // 8
    return feat(net, np.pad(images, ((0, 0), (pad, pad), (pad, pad), (0, 0)), mode="reflect"), **kw)[:, c:-c, c:-c]


def zoom2(images):
    """(n, 256, 256, 3) -> (n, 512, 512, 3). 픽셀을 2x2 로 반복."""
    return np.repeat(np.repeat(images, 2, 1), 2, 2)


def farthest_first(x, n, rng):
    """서로 가장 먼 행을 차례로 n개 고름 (PatchCore 의 coreset). 고른 행 번호를 돌려줌.

    무작위로 뽑으면 흔한 칸이 뱅크를 채우고 드문 정상 칸(테두리, 사진 경계)이 빠짐.
    이미 고른 것과 가장 다른 칸을 고르면 드문 칸이 반드시 들어감.
    """
    p = x @ (rng.standard_normal((x.shape[1], 64)) / 8).astype(np.float32)   # 거리 계산만 싸게 (무작위 사영)
    sq = (p ** 2).sum(1)
    picked = [int(rng.integers(len(x)))]
    d = np.full(len(x), np.inf, np.float32)           # 각 행에서 고른 행들까지의 최소 거리(제곱)
    for _ in range(n - 1):
        i = picked[-1]
        d = np.minimum(d, sq + sq[i] - 2 * (p @ p[i]))
        d[i] = -np.inf                                # 고른 행은 다시 고르지 않음
        picked.append(int(d.argmax()))
    return np.array(picked)


def greedy_coreset(x, k, rng, proj_dim=128):
    """서로 최대한 멀리 떨어진 k 개 행의 순번 (k-center greedy, PatchCore). coreset=True 의 뱅크 고르기.

    무작위 투영(128차원)으로 거리를 계산하고, 고른 순번은 원래 특징에 그대로 씀.
    mech·med_08,09 의 coreset 결과가 이 구현으로 나온 것이라 그대로 옮김 (example/exp_coreset.py).
    """
    import torch

    n, d = x.shape
    if k >= n:
        return np.arange(n)
    P = rng.standard_normal((d, proj_dim)).astype(np.float32) / np.sqrt(proj_dim)
    z = torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32) @ P)
    zz = (z * z).sum(1)
    sel = np.empty(k, dtype=np.int64)
    sel[0] = int(rng.integers(n))
    mind = zz + zz[sel[0]] - 2 * (z @ z[sel[0]])          # 뽑힌 칸들까지의 최소 거리(제곱)
    for i in range(1, k):
        j = int(torch.argmax(mind))                         # 가장 덜 덮인 칸을 추가
        sel[i] = j
        mind = torch.minimum(mind, zz + zz[j] - 2 * (z @ z[j]))
    return sel


# view_k 의 고정 상수
N_VIEW_CAL = 300      # 반쪽마다 눈금용으로 잴 train 사진 수
MIN_VIEW = 5          # 눈금용 사진이 이보다 적은 묶음은 눈금 1


# density 의 고정 상수 (튜닝하지 않음, example/exp_density.py 와 같음)
K_REF = 10            # r = 정상 칸 10번째 이웃까지 거리
N_REF_IMG = 200       # 밀도 측정에 쓰는 train 이미지 수
N_REF_MAX = 50000     # 밀도 측정 칸 수 상한


class Model:
    """패치 최근접 이웃.

    Args:
        bank_size: 메모리뱅크에 남길 정상 칸 수. 크면 정확하지만 느림.
        top: 이미지 점수로 쓸 맵 상위 비율. 작을수록 작은 결함에 민감하고 잡음에 약함.
        sigma: 이상 맵 블러 세기. 작을수록 좁은 결함이 덜 깎이고 잡음이 늘어남.
        fg_thr: 전경 마스크 밝기 임계값(0~255). None 이면 마스크를 끔.
        aug: 정상 이미지의 회전·뒤집기 사본 8가지를 뱅크에 넣음. 방향이 자유로운 물체에만.
        coreset: 뱅크를 무작위 대신 서로 가장 먼 칸부터 고름. 학습이 몇 분 느려짐.
            정상인데 드문 자리(테두리, 사진 경계에 닿은 곳)가 오탐될 때.
        backbone: "resnet18" 또는 "dino" (DINOv2 ViT-S/14). dino 는 채점이 2~3배 느림.
            칸 하나로는 정상과 닮아 보이는 결함이나 정상끼리 모습이 많이 다른 카테고리에서 나음.
            glob 가중치의 눈금이 달라서 dino 에서는 0~10 범위로 다시 맞출 것.
        glob: 사진 전체 특징(칸 특징을 사진 한 장으로 평균)이 정상 사진들에서 벗어난 정도를
            물체 영역 맵 전체에 더하는 가중치. 0 이면 끔. 칸 하나만 봐서는 정상과 구별되지 않는
            결함(전체 변색, 쭈글쭈글함, 넓은 갈라짐)용. 크면 이미지 점수는 오르고 위치 구분은 흐려짐.
        glob_r18: glob 과 같은데 사진 전체 특징만 ResNet18 로 뽑음. backbone="dino" 와 함께 씀.
            DINOv2 는 색에 둔감해서, 전체 변색을 ResNet18 이 대신 봄.
        color: 4픽셀 칸의 색을 정상 칸 색과 비교한 거리를 맵에 더하는 가중치. 0 이면 끔.
            작은 변색 결함용. 크면 정상의 색 얼룩이 오탐됨.
        color_k: 0 이면 색을 물체의 모든 정상 색과 비교함. 20 처럼 주면 "모양이 닮은 정상 칸 k개"의 색하고만 비교함.
            부위마다 정상 색이 다른 물체용 (예: 흰 껍질이 붙은 낟알). 모든 색과 비교하면 흰 껍질이 드문 색으로
            오탐되고, 몸통의 검은 점은 다른 부위의 어두운 색과 닮아 점수가 깎임.
        depth: 칸 거리를 "테두리에서 몇 칸 안쪽인가"별 정상 거리로 나눔. 테두리 칸은 배경이 섞여
            점수가 낮게 눌리므로, 가장자리의 작은 결함을 놓칠 때.
        hires: 사진을 2배로 키워 넣은 4픽셀 칸 거리를 8픽셀 칸 거리와 평균함 (resnet18 만).
            칸보다 가는 결함(갈라진 선, 작은 구멍)이 칸 평균에 묻힐 때. 채점이 3~4배 느려짐.
        pad: 사진 가장자리를 거울처럼 이어 붙여(반사 패딩) 이 픽셀만큼 키워서 백본에 넣음 (resnet18 만, 16의 배수).
            CNN 은 사진 밖을 회색으로 채워 계산하므로, 물체가 사진 틀에서 잘린 자리가 낯선 무늬로 보여 점수가 오름.
            물체가 사진 틀에 닿는 카테고리에서, 정상 사진의 맵이 사진 가장자리에서 밝을 때.
        border: 이상 맵에서 끌 사진 가장자리 칸 수 (32x32 격자 기준, 1칸 = 8픽셀). 0 이면 끄지 않음.
            사진 모서리에 생기는 가짜 고점을 없앰 (example/exp_border.py).
        density: 국소 밀도 정규화 세기 (LOF 방식). 0 이면 끔. 최근접 거리를 그 뱅크 칸 주변의
            정상 밀도로 나눠, 드문 정상 구조의 점수를 낮춤 (example/exp_density.py, 실험값 0.5).
            color_k 를 켜면 칸 거리를 near_colors 로 재서 적용되지 않음.
        view_k: 방향(시점)별 점수 눈금 맞춤의 묶음 수. 0 이면 끔. 같은 물체가 여러 방향으로 찍혀 있고
            드문 방향의 정상 사진이 맵 전체가 높게 나와 오탐될 때 (elec_04: 7% 인 방향의 정상 점수가 임계값 근처).
            사진 전체 특징(gbank)을 k-means 로 나눠 방향으로 삼고, train 을 반으로 나눠 서로를 채점해
            묶음별 정상 점수 중앙값 / 전체 중앙값 을 눈금으로 둠 (val 은 쓰지 않음). 채점 때 맵을 그 눈금으로 나눔.
            학습이 반쪽 모델 두 개만큼 느려짐 (example/cached.py 로 실험).
    """

    threshold = None
    EXTRA = ("prof", "cmu", "csd", "cbank", "cunit", "mu2", "sd2", "gbank2", "gunit2", "mu_hi", "sd_hi", "bank_hi", "bcol",
             "r", "vcent", "vscale")

    def __init__(self, bank_size=20000, top=0.01, sigma=4, fg_thr=20, aug=False, coreset=False, glob=0, seed=0,
                 backbone="resnet18", glob_r18=0, color=0, depth=False, hires=False, pad=0, color_k=0,
                 border=0, density=0.0, view_k=0):
        if (hires or pad) and backbone != "resnet18":
            raise ValueError("hires, pad 는 backbone='resnet18' 에서만 됨")
        if pad % 16:
            raise ValueError("pad 는 16의 배수 (layer3 의 칸 크기)")
        if density and color and color_k:
            raise ValueError("density 는 color_k 와 함께 쓸 수 없음 (칸 거리를 near_colors 로 잼)")
        self.cfg = dict(bank_size=bank_size, top=top, sigma=sigma, fg_thr=fg_thr, aug=aug, coreset=coreset,
                        glob=glob, seed=seed, backbone=backbone, glob_r18=glob_r18, color=color, depth=depth, hires=hires, pad=pad,
                        color_k=color_k, border=border, density=density, view_k=view_k)
        self.__dict__.update(self.cfg)
        self.w = None                                 # 뱅크 칸별 밀도 가중치 (density 를 쓸 때만)
        net, self.feat, self.l3 = BACKBONES[backbone]
        self.net = shared_net(net)
        if pad:
            self.feat = lambda net, x: padded(cnn_features, net, x, pad)
        self.net2 = shared_net(resnet) if glob_r18 else None

    def fit(self, images):
        """정상 이미지 (n, 256, 256, 3) uint8 로 학습. 메모리 때문에 100장씩 나눠 처리함."""
        rng = np.random.default_rng(self.seed)
        views = [lambda x: x]
        if self.aug:                                  # 90도 회전 4가지 x 좌우 뒤집기
            views = [lambda x, k=k, fl=fl: np.rot90(x[:, :, ::-1] if fl else x, k, axes=(1, 2))
                     for k in range(4) for fl in (False, True)]
        step = 100
        per = 5 * self.bank_size // (len(views) * -(-len(images) // step)) + 1   # 묶음당 뽑을 칸 수
        cand, whole, whole2, cells2, ccand = [], [], [], [], []
        local = self.color and self.color_k           # 색을 닮은 칸끼리만 비교: 메모리 칸마다 색을 같이 저장
        for i in range(0, len(images), step):
            for v in views:
                x = np.ascontiguousarray(v(images[i:i + step]))
                fg = foreground(x, self.fg_thr)
                f = self.feat(self.net, x)
                if v is views[0]:                     # 사진 전체 특징은 원본 방향만
                    whole.append(f[..., self.l3:].mean((1, 2)))
                    if self.glob_r18:
                        r = cnn_features(self.net2, x)[..., 128:]
                        whole2.append(r.mean((1, 2)))
                        cells2.append(r[fg][::7])     # 표준화 기준용 표본
                flat = f[fg]                          # 전경 칸만
                j = rng.choice(len(flat), min(per, len(flat)), replace=False)
                cand.append(flat[j])
                if local:
                    ccand.append(color_sub(x)[fg][j])
        flat = np.concatenate(cand)                   # 뱅크 크기의 약 5배 후보
        # 특징마다 단위가 달라서 정상 기준으로 표준화함
        self.mu, self.sd = flat.mean(0), flat.std(0) + 1e-6
        flat = (flat - self.mu) / self.sd
        n = min(self.bank_size, len(flat))
        flat = flat.astype(np.float32)
        keep = greedy_coreset(flat, n, rng) if self.coreset else rng.choice(len(flat), n, replace=False)
        self._set_bank(flat[keep])
        if self.density:                              # 드문 정상 구조 보정용 밀도
            self.r = self._bank_density(images)
            self._set_weight()
        if local:
            self.bcol = np.concatenate(ccand)[keep]   # 표준화는 _calibrate 에서
        # 사진 전체 특징: 정상 사진 한 장이 한 행. 단위는 정상끼리의 보통 거리(자기 자신 제외)
        self.gbank = ((np.concatenate(whole) - self.mu[self.l3:]) / self.sd[self.l3:]).astype(np.float32)
        self.gunit = float(np.median(nearest(self.gbank, self.gbank, skip=1)))
        if self.glob_r18:
            c = np.concatenate(cells2)
            self.mu2, self.sd2 = c.mean(0), c.std(0) + 1e-6
            self.gbank2 = ((np.concatenate(whole2) - self.mu2) / self.sd2).astype(np.float32)
            self.gunit2 = float(np.median(nearest(self.gbank2, self.gbank2, skip=1)))
        if self.depth or self.color:
            self._calibrate(images, rng)
        if self.hires:                                # 2배로 키운 사진의 칸으로 메모리를 하나 더 만듦
            step = 25                                 # 특징이 4배라 작게 나눔
            per = 5 * self.bank_size // -(-len(images) // step) + 1
            cand = []
            for i in range(0, len(images), step):
                x = images[i:i + step]
                f = padded(cnn_features, self.net, zoom2(x), 2 * self.pad, batch=8)[foreground(x, self.fg_thr, cell=4)]
                cand.append(f[rng.choice(len(f), min(per, len(f)), replace=False)])
            flat = np.concatenate(cand)
            self.mu_hi, self.sd_hi = flat.mean(0), flat.std(0) + 1e-6
            flat = ((flat - self.mu_hi) / self.sd_hi).astype(np.float32)
            self.bank_hi = flat[rng.choice(len(flat), min(self.bank_size, len(flat)), replace=False)]
        if self.view_k:
            self._fit_views(images)
        return self

    def _fit_views(self, images):
        """방향 묶음과 묶음별 점수 눈금 (view_k 용). train 만 씀."""
        from sklearn.cluster import KMeans

        km = KMeans(self.view_k, n_init=10, random_state=self.seed).fit(self.gbank)
        self.vcent = km.cluster_centers_.astype(np.float32)
        base = {**self.cfg, "view_k": 0}
        half = np.arange(len(images)) % 2
        scores, views = [], []
        for h in (0, 1):                              # h 쪽으로 학습한 모델로 다른 쪽을 잼 (자기 사진과 비교 안 됨)
            m = Model(**base).fit(images[np.flatnonzero(half == h)])
            other = np.flatnonzero(half != h)
            other = other[np.linspace(0, len(other) - 1, min(N_VIEW_CAL, len(other))).astype(int)]
            for i in range(0, len(other), 64):
                scores.append(m.score(images[other[i:i + 64]]))
            views.append(km.labels_[other])
        s, v = np.concatenate(scores), np.concatenate(views)
        med = np.median(s)
        self.vscale = np.array([np.median(s[v == k]) / med if (v == k).sum() >= MIN_VIEW else 1.0
                                for k in range(self.view_k)], np.float32)

    def _calibrate(self, images, rng):
        """깊이별 정상 거리와 색 거리의 눈금을 학습 사진에서 구함.

        학습 사진을 반으로 나눠 한쪽으로 만든 메모리로 다른 쪽을 잼 (자기 사진과 비교되지 않게).
        """
        cal = images[np.linspace(0, len(images) - 1, min(300, len(images))).astype(int)]
        fg, half = foreground(cal, self.fg_thr), np.arange(len(cal)) % 2
        pick = lambda x: x[rng.choice(len(x), min(self.bank_size, len(x)), replace=False)]
        local = self.color and self.color_k
        if self.depth or local:
            f = np.concatenate([self.feat(self.net, cal[i:i + 50]) for i in range(0, len(cal), 50)])
            f = ((f - self.mu) / self.sd).astype(np.float32)
        if self.depth:
            dist = np.zeros(fg.shape, np.float32)
            for h in (0, 1):
                q = f[half != h]
                dist[half != h] = closest(q.reshape(-1, q.shape[-1]), pick(f[half == h][fg[half == h]])).reshape(-1, 32, 32)
            dep = edge_depth(fg)
            p = np.array([np.median(dist[dep == k]) if (dep == k).any() else np.nan for k in (1, 2, 3, 4)])
            p = np.where(np.isnan(p), np.nanmax(p), p)    # 물체가 작아 안쪽 칸이 없는 경우
            self.prof = np.concatenate([[1], p / p[3]]).astype(np.float32)    # 배경(깊이 0)은 1
        if self.color:
            c, m = color_cells(cal), np.kron(fg, np.ones((2, 2), bool))
            self.cmu, self.csd = c[m].mean(0), c[m].std(0) + 1e-6
            c = ((c - self.cmu) / self.csd).astype(np.float32)
        if local:
            self.bcol = ((self.bcol - self.cmu) / self.csd).astype(np.float32)
            cs, out = ((color_sub(cal) - self.cmu) / self.csd).astype(np.float32), []
            for h in (0, 1):                              # 눈금: 정상 칸 색 거리의 95% 지점 (반쪽 메모리로 나머지 반쪽을 잼)
                a, b = fg & (half == h)[:, None, None], fg & (half != h)[:, None, None]
                j = rng.choice(int(a.sum()), min(self.bank_size, int(a.sum())), replace=False)
                out.append(near_colors(f[b][::3], cs[b][::3], f[a][j], cs[a][j], self.color_k)[1].ravel())
            self.cunit = float(np.quantile(np.concatenate(out), 0.95))
        elif self.color:
            def core(x):
                # 무작위로만 뽑으면 드문 정상 색이 빠져 AUROC 가 씨앗에 따라 0.03 흔들림 (groc_03 0.877~0.904).
                # 서로 먼 색부터 고르면 0.919 로 안정됨
                x = x[rng.choice(len(x), min(100000, len(x)), replace=False)]
                return x[farthest_first(x, min(self.bank_size, len(x)), rng)]

            self.cbank = core(c[m])
            # 눈금: 정상 칸 색 거리의 95% 지점
            self.cunit = float(np.quantile(closest(c[half == 1][m[half == 1]], core(c[half == 0][m[half == 0]])), 0.95))

    def _bank_density(self, images):
        """뱅크 칸마다, train 정상 무작위 칸 중 K_REF 번째로 가까운 칸까지 거리 (density 용)."""
        rng = np.random.default_rng(self.seed + 1)   # fit 과 다른 난수열
        idx = np.sort(rng.choice(len(images), min(N_REF_IMG, len(images)), replace=False))
        out = []
        for s in range(0, len(idx), 50):
            x = np.ascontiguousarray(images[idx[s:s + 50]])
            f = self.feat(self.net, x)[foreground(x, self.fg_thr)]
            out.append(((f - self.mu) / self.sd).astype(np.float32))
        ref = np.concatenate(out)
        if len(ref) > N_REF_MAX:
            ref = ref[rng.choice(len(ref), N_REF_MAX, replace=False)]
        ref_sq = (ref ** 2).sum(1)
        r = np.empty(len(self.bank), dtype=np.float32)
        for i in range(0, len(self.bank), 256):
            x = self.bank[i:i + 256]
            d = (x ** 2).sum(1)[:, None] + ref_sq[None] - 2 * x @ ref.T
            r[i:i + 256] = np.sqrt(np.maximum(np.partition(d, K_REF - 1, axis=1)[:, K_REF - 1], 0))
        return r

    def _set_weight(self):
        r = np.asarray(self.r, dtype=np.float32)
        med = np.sort(r)[(len(r) - 1) // 2]          # 아래쪽 중앙값
        self.w = (np.maximum(r / med, 1e-3) ** self.density).astype(np.float32)

    def _set_bank(self, bank):
        self.bank = bank
        self.bank_sq = (bank ** 2).sum(1)

    def _nearest(self, q, chunk=2048):
        """q 의 각 행에서 메모리뱅크 최근접 거리. density 를 켜면 그 뱅크 칸의 밀도 가중치로 나눔."""
        out = np.empty(len(q), dtype=np.float32)
        for i in range(0, len(q), chunk):
            x = q[i:i + chunk]
            d = (x ** 2).sum(1)[:, None] + self.bank_sq[None] - 2 * x @ self.bank.T
            if self.w is None:
                out[i:i + chunk] = np.sqrt(np.maximum(d.min(1), 0))
            else:
                j = d.argmin(1)
                out[i:i + chunk] = np.sqrt(np.maximum(d[np.arange(len(d)), j], 0)) / self.w[j]
        return out

    def score_map(self, images):
        """(n, 256, 256, 3) uint8 -> (n, 256, 256) float."""
        f = ((self.feat(self.net, images) - self.mu) / self.sd).astype(np.float32)
        n, h, w, d = f.shape
        local = self.color and self.color_k
        if local:
            qc = ((color_sub(images) - self.cmu) / self.csd).astype(np.float32).reshape(-1, 4, 4)
            grid, cl = near_colors(f.reshape(-1, d), qc, self.bank, self.bcol, self.color_k)
            grid = grid.reshape(n, h, w)
        else:
            grid = self._nearest(f.reshape(-1, d)).reshape(n, h, w)
        fg = foreground(images, self.fg_thr)
        if self.border:                                   # 가장자리 칸도 0 (모서리 가짜 고점 제거)
            b = self.border
            fg[:, :b, :] = False; fg[:, -b:, :] = False
            fg[:, :, :b] = False; fg[:, :, -b:] = False
        grid = grid * fg                                  # 배경 칸은 0
        patch = grid
        if self.depth:
            grid = grid / self.prof[edge_depth(fg)]
        if self.glob:                                     # 사진 전체가 정상에서 벗어난 만큼 물체 전체를 올림
            far = nearest(f[..., self.l3:].mean((1, 2)), self.gbank) / self.gunit
            grid = grid + self.glob * far[:, None, None] * fg
        if self.glob_r18:
            g = (cnn_features(self.net2, images)[..., 128:].mean((1, 2)) - self.mu2) / self.sd2
            far = nearest(g.astype(np.float32), self.gbank2) / self.gunit2
            grid = grid + self.glob_r18 * far[:, None, None] * fg
        up = upsample(grid)
        if self.hires:                                    # 칸 거리 부분만 8픽셀과 4픽셀의 평균으로 바꿈
            f2 = ((padded(cnn_features, self.net, zoom2(images), 2 * self.pad, batch=8) - self.mu_hi) / self.sd_hi).astype(np.float32)
            g4 = closest(f2.reshape(-1, d), self.bank_hi).reshape(n, 64, 64) * foreground(images, self.fg_thr, cell=4)
            up = up + (upsample(g4) - upsample(patch)) / 2
        if self.color:
            if local:                                     # 칸마다 4개씩 나온 색 거리를 64x64 로 펼침
                cg = cl.reshape(n, 32, 32, 2, 2).transpose(0, 1, 3, 2, 4).reshape(n, 64, 64)
            else:
                c = ((color_cells(images) - self.cmu) / self.csd).astype(np.float32)
                cg = closest(c.reshape(-1, c.shape[-1]), self.cbank).reshape(n, 64, 64)
            up = up + self.color * upsample(cg * np.kron(fg, np.ones((2, 2), bool))) / self.cunit
        out = blur(up, sigma=self.sigma)
        if self.view_k:                                   # 방향 묶음별 눈금으로 나눔
            g = f[..., self.l3:].mean((1, 2))             # f 는 이미 표준화돼 gbank 와 같은 눈금
            d = (g ** 2).sum(1)[:, None] + (self.vcent ** 2).sum(1)[None] - 2 * g @ self.vcent.T
            out = out / self.vscale[d.argmin(1)][:, None, None]
        self._last = (images, out)
        return self._last[1]

    def score(self, images):
        """(n,) 이미지 점수. 맵 상위 top 비율의 평균."""
        # 채점 코드가 같은 묶음으로 score_map 과 score 를 차례로 부르므로, 방금 만든 맵이면 다시 계산하지 않음 (시간 절반)
        last = getattr(self, "_last", (None, None))
        m = (last[1] if last[0] is images else self.score_map(images)).reshape(len(images), -1)
        k = max(1, int(m.shape[1] * self.top))
        return np.sort(m, axis=1)[:, -k:].mean(axis=1)

    # ------------------------------------------------------------ 저장과 불러오기
    # 학습 결과(배열)와 옵션만 저장함. 옵션을 함께 저장해야 채점 때 학습과 같은 처리가 보장됨.

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        extra = {k: getattr(self, k) for k in self.EXTRA if hasattr(self, k)}
        np.savez(folder / "model.npz", mu=self.mu, sd=self.sd, bank=self.bank,
                 gbank=self.gbank, gunit=self.gunit, config=json.dumps(self.cfg), **extra)
        # 다시 학습하면 점수 눈금이 바뀌므로 옛 임계값은 지움
        (folder / "threshold.txt").unlink(missing_ok=True)

    @classmethod
    def load(cls, folder):
        z = np.load(folder / "model.npz")
        m = cls(**json.loads(str(z["config"])))
        m.mu, m.sd = z["mu"], z["sd"]
        if "gbank" in z.files:
            m.gbank, m.gunit = z["gbank"], float(z["gunit"])
        elif m.glob:                                  # glob 이 생기기 전에 학습한 파일
            raise ValueError(f"{folder} 는 glob 없이 학습한 파일임. 다시 학습할 것")
        for k in cls.EXTRA:                           # 옵션을 켠 모델에만 있는 배열
            if k in z.files:
                setattr(m, k, float(z[k]) if z[k].ndim == 0 else z[k])
        m._set_bank(z["bank"])
        if m.density and hasattr(m, "r"):
            m._set_weight()
        thr = folder / "threshold.txt"
        if thr.exists():
            m.threshold = float(thr.read_text())
        return m


def train(category, images):
    """카테고리 하나를 학습해서 artifacts/<category>/ 에 저장함. `main.py train` 이 부름."""
    Model(**CONFIGS.get(category, {})).fit(images).save(ARTIFACTS / category)


def load_category_model(category):
    """그 카테고리 모델 하나 (artifacts/<category>/). 점수 눈금과 임계값은 그 카테고리 것."""
    folder = ARTIFACTS / category
    if not (folder / "model.npz").exists():
        raise FileNotFoundError(f"{folder} 에 model.npz 가 없음. 먼저 학습할 것 "
                                f"(python main.py train --categories {category})")
    return Model.load(folder)


def load_model(category=None):
    """채점용 모델. 채점 때는 카테고리가 주어지지 않으므로 인자는 쓰지 않음 (예전 호출과 맞추려고 남겨 둠).

    사진마다 판별기(artifacts/router.npz)로 카테고리를 맞히고 그 카테고리 모델로 맵·점수를 냄.
    점수·맵은 그 모델의 임계값으로 나눈 값이고 threshold 는 1.0 (src/router.py).
    """
    from .router import Routed
    return Routed()
