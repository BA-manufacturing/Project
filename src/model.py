"""제출 파일. 사전학습 ResNet 특징 + 정상 패치 메모리뱅크 (PatchCore 를 단순화한 것).

    load_model(category)    그 카테고리를 예측할 모델을 돌려줌
    Model.score_map(images) (n, 256, 256) 이상 맵. 클수록 이상
    Model.score(images)     (n,) 이미지 점수
    Model.threshold         판정 임계값. `team.py cv --save` 로 저장한 값이 있으면 읽음

모델 코드는 전 카테고리 공통이고, 카테고리마다 다른 것은 아래 CONFIGS 의 옵션뿐임.
사용법은 README_TEAM.md 참고.
"""

import json

import numpy as np

from .features import blur, cnn_features, dino, dino_features, pool, resnet, upsample
from .paths import ARTIFACTS

# 카테고리별 옵션. 각자 자기 카테고리 줄만 고칠 것. 없는 카테고리는 Model 의 기본값을 씀.
# 고친 뒤에는 그 카테고리를 다시 학습해야 반영됨 (main.py train --categories ...).
CONFIGS = {
    "elec_04": dict(fg_thr=12),      # 20 이면 어두운 결함 2장이 마스크 밖으로 잘림
    "elec_05": dict(fg_thr=12),
    # glob: 물체 전체가 이상한 결함(변색, 쭈글쭈글함, 넓은 갈라짐). AUROC / AUPRO 전 -> 후
    "agri_01": dict(glob=20),        # 0.743 / 0.686 -> 0.845 / 0.691
    "agri_02": dict(glob=40),        # 0.686 / 0.675 -> 0.903 / 0.713
    "agri_03": dict(glob=20),        # 0.880 / 0.759 -> 0.956 / 0.800
    "agri_04": dict(glob=20),        # 0.838 / 0.750 -> 0.896 / 0.779
    "groc_01": dict(glob=80),        # 0.486 / 0.516 -> 0.890 / 0.704
    "groc_02": dict(glob=20),        # 0.801 / 0.691 -> 0.847 / 0.757
    "med_04": dict(glob=40),         # 0.856 / 0.643 -> 0.958 / 0.807
}


# 백본마다: 네트워크, 특징 함수, 사진 전체 특징(glob)에 쓸 차원이 시작하는 곳
BACKBONES = {
    "resnet18": (resnet, cnn_features, 128),     # layer2(128) + layer3(256). glob 은 layer3 만
    "dino": (dino, dino_features, 0),            # 마지막 층 384. glob 도 같은 특징
}


def foreground(images, thr):
    """(n, 256, 256, 3) uint8 -> (n, 32, 32) bool. 배경보다 밝은 칸이 물체.

    thr 가 None 이면 마스크를 쓰지 않음 (전부 True).
    """
    n = len(images)
    if thr is None:
        return np.ones((n, 32, 32), bool)
    # shortcut: 어두운 배경을 가정한 고정 임계값, 배경이 밝은 카테고리는 fg_thr=None 으로 끌 것
    from scipy.ndimage import binary_dilation, label

    gray = np.asarray(images, np.float32).mean(axis=3, keepdims=True)
    fg = pool(gray, 8)[..., 0] > thr                  # 8픽셀 칸 평균 밝기
    for i in range(n):                                # 사진마다 가장 큰 덩어리만 남김 (배경 반사광 제거)
        lab, k = label(fg[i])
        if k > 1:
            fg[i] = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    fg = binary_dilation(fg, structure=np.ones((1, 3, 3), bool))   # 한 칸 넓힘 (테두리, 싹·돌출)
    fg[fg.mean(axis=(1, 2)) < 0.10] = True            # 물체를 못 찾은 사진은 마스크 포기
    return fg


def nearest(q, bank, skip=0):
    """q 의 각 행에서 bank 까지 (skip+1)번째로 가까운 거리. 사진 단위 비교용 (행이 수천 개 이하)."""
    d = (q ** 2).sum(1)[:, None] + (bank ** 2).sum(1)[None] - 2 * q @ bank.T
    return np.sqrt(np.maximum(np.sort(d, axis=1)[:, skip], 0))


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
    """

    threshold = None

    def __init__(self, bank_size=20000, top=0.01, sigma=4, fg_thr=20, aug=False, coreset=False, glob=0, seed=0,
                 backbone="resnet18"):
        self.cfg = dict(bank_size=bank_size, top=top, sigma=sigma, fg_thr=fg_thr, aug=aug, coreset=coreset,
                        glob=glob, seed=seed, backbone=backbone)
        self.__dict__.update(self.cfg)
        net, self.feat, self.l3 = BACKBONES[backbone]
        self.net = net()

    def fit(self, images):
        """정상 이미지 (n, 256, 256, 3) uint8 로 학습. 메모리 때문에 100장씩 나눠 처리함."""
        rng = np.random.default_rng(self.seed)
        views = [lambda x: x]
        if self.aug:                                  # 90도 회전 4가지 x 좌우 뒤집기
            views = [lambda x, k=k, fl=fl: np.rot90(x[:, :, ::-1] if fl else x, k, axes=(1, 2))
                     for k in range(4) for fl in (False, True)]
        step = 100
        per = 5 * self.bank_size // (len(views) * -(-len(images) // step)) + 1   # 묶음당 뽑을 칸 수
        cand, whole = [], []
        for i in range(0, len(images), step):
            for v in views:
                x = np.ascontiguousarray(v(images[i:i + step]))
                fg = foreground(x, self.fg_thr)
                f = self.feat(self.net, x)
                if v is views[0]:                     # 사진 전체 특징은 원본 방향만
                    whole.append(f[..., self.l3:].mean((1, 2)))
                flat = f[fg]                          # 전경 칸만
                cand.append(flat[rng.choice(len(flat), min(per, len(flat)), replace=False)])
        flat = np.concatenate(cand)                   # 뱅크 크기의 약 5배 후보
        # 특징마다 단위가 달라서 정상 기준으로 표준화함
        self.mu, self.sd = flat.mean(0), flat.std(0) + 1e-6
        flat = (flat - self.mu) / self.sd
        n = min(self.bank_size, len(flat))
        flat = flat.astype(np.float32)
        keep = farthest_first(flat, n, rng) if self.coreset else rng.choice(len(flat), n, replace=False)
        self._set_bank(flat[keep])
        # 사진 전체 특징: 정상 사진 한 장이 한 행. 단위는 정상끼리의 보통 거리(자기 자신 제외)
        self.gbank = ((np.concatenate(whole) - self.mu[self.l3:]) / self.sd[self.l3:]).astype(np.float32)
        self.gunit = float(np.median(nearest(self.gbank, self.gbank, skip=1)))
        return self

    def _set_bank(self, bank):
        self.bank = bank
        self.bank_sq = (bank ** 2).sum(1)

    def _nearest(self, q, chunk=2048):
        """q 의 각 행에서 메모리뱅크 최근접 거리."""
        out = np.empty(len(q), dtype=np.float32)
        for i in range(0, len(q), chunk):
            x = q[i:i + chunk]
            d = (x ** 2).sum(1)[:, None] + self.bank_sq[None] - 2 * x @ self.bank.T
            out[i:i + chunk] = np.sqrt(np.maximum(d.min(1), 0))
        return out

    def score_map(self, images):
        """(n, 256, 256, 3) uint8 -> (n, 256, 256) float."""
        f = ((self.feat(self.net, images) - self.mu) / self.sd).astype(np.float32)
        n, h, w, d = f.shape
        grid = self._nearest(f.reshape(-1, d)).reshape(n, h, w)
        fg = foreground(images, self.fg_thr)
        grid = grid * fg                                  # 배경 칸은 0
        if self.glob:                                     # 사진 전체가 정상에서 벗어난 만큼 물체 전체를 올림
            far = nearest(f[..., self.l3:].mean((1, 2)), self.gbank) / self.gunit
            grid = grid + self.glob * far[:, None, None] * fg
        return blur(upsample(grid), sigma=self.sigma)

    def score(self, images):
        """(n,) 이미지 점수. 맵 상위 top 비율의 평균."""
        m = self.score_map(images).reshape(len(images), -1)
        k = max(1, int(m.shape[1] * self.top))
        return np.sort(m, axis=1)[:, -k:].mean(axis=1)

    # ------------------------------------------------------------ 저장과 불러오기
    # 학습 결과(배열)와 옵션만 저장함. 옵션을 함께 저장해야 채점 때 학습과 같은 처리가 보장됨.

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        np.savez(folder / "model.npz", mu=self.mu, sd=self.sd, bank=self.bank,
                 gbank=self.gbank, gunit=self.gunit, config=json.dumps(self.cfg))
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
        m._set_bank(z["bank"])
        thr = folder / "threshold.txt"
        if thr.exists():
            m.threshold = float(thr.read_text())
        return m


def train(category, images):
    """카테고리 하나를 학습해서 artifacts/<category>/ 에 저장함. `main.py train` 이 부름."""
    Model(**CONFIGS.get(category, {})).fit(images).save(ARTIFACTS / category)


def load_model(category):
    """그 카테고리를 예측할 모델을 돌려줌. 채점할 때 이 함수로 가져와 score_map 만 돌림."""
    folder = ARTIFACTS / category
    if not (folder / "model.npz").exists():
        raise FileNotFoundError(f"{folder} 에 model.npz 가 없음. 먼저 학습할 것 "
                                f"(python main.py train --categories {category})")
    return Model.load(folder)
