"""카테고리 판별기. 채점 때는 카테고리가 주어지지 않으므로, 사진마다 카테고리를 먼저 맞히고
그 카테고리의 모델로 맵과 점수를 냄.

    python main.py router          train 사진으로 판별기를 만들어 artifacts/router.npz 에 저장
    load_model()                   판별기 + 카테고리 모델들 (Routed)

판별 방법 (example/exp_catcls.py 에서 val 로 고른 것, val 정확도 0.98)
  사진 한 장을 세 가지 요약 특징으로 바꿈
    resnet_full  ResNet18 layer2·3·4 격자 전체 평균 (896)
    dino_cls     DINOv2 ViT-S/14 (224 입력) 마지막 층 CLS 토큰 (384)
    color        전경 칸 RGB 히스토그램 4x4x4, 제곱근 (64)
  특징마다 train 기준으로 표준화·L2 정규화 → 기준 사진들과 코사인 유사도 → 가까운 10장이
  exp(10 x 유사도) 만큼 투표한 카테고리 확률. 세 특징의 확률을 평균해 가장 높은 카테고리.
  기준 사진은 카테고리마다 train 에서 300장 (random_state=0). val 은 쓰지 않음.

여러 카테고리 모델의 점수가 섞이므로 점수와 맵을 그 모델의 임계값으로 나눔. 1 이상이면 불량.
카테고리를 맞게 고른 사진은 순위와 판정이 나누기 전과 같음.
"""

from collections import OrderedDict

import numpy as np

from .features import cnn_features, dino_hf, resnet
from .paths import ARTIFACTS

PATH = ARTIFACTS / "router.npz"
FEATS = ("resnet_full", "dino_cls", "color")
TRAIN_PER = 300
K = 10
TEMP = 10
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def _unit(a):
    return a / np.linalg.norm(a, axis=1, keepdims=True)


def color_hist(images, fg, bins=4):
    """전경 칸 RGB 히스토그램. 8픽셀 칸 단위 마스크를 픽셀로 키워 씀."""
    m = np.repeat(np.repeat(fg, 8, 1), 8, 2)
    q = (np.asarray(images) // (256 // bins)).astype(np.int32)
    code = (q[..., 0] * bins + q[..., 1]) * bins + q[..., 2]
    out = np.zeros((len(images), bins ** 3), np.float32)
    for i in range(len(images)):
        out[i] = np.bincount(code[i][m[i]], minlength=bins ** 3)
    return np.sqrt(out / np.maximum(out.sum(1, keepdims=True), 1))


def describe(images, nets, batch=16):
    """(n, 256, 256, 3) uint8 -> {특징 이름: (n, d)}. 사진마다 따로 계산 (train 통계 없음)."""
    import torch
    import torch.nn.functional as F

    from .model import foreground

    rn, dn = nets
    f = cnn_features(rn, images, layers=("layer2", "layer3", "layer4"))
    out = dict(resnet_full=f.mean((1, 2)), color=color_hist(images, foreground(images, 20)))
    cls = []
    with torch.no_grad():
        for i in range(0, len(images), batch):
            x = (np.asarray(images[i:i + batch], np.float32) / 255.0 - MEAN) / STD
            x = F.interpolate(torch.from_numpy(x).permute(0, 3, 1, 2), size=(224, 224), mode="bicubic",
                              align_corners=False)
            cls.append(dn(pixel_values=x).last_hidden_state[:, 0].numpy())
    out["dino_cls"] = np.concatenate(cls)
    return out


class Router:
    """요약 특징 k-NN 카테고리 판별기. 저장하는 것은 배열뿐 (특징별 mu, sd, 정규화된 기준 특징, 라벨)."""

    def __init__(self):
        from .model import shared_net
        self.nets = (shared_net(resnet), shared_net(dino_hf))

    def fit_features(self, d, labels):
        """d: {특징: (n, dim)} train 사진 특징, labels: (n,) 카테고리 이름."""
        self.classes = np.array(sorted(set(labels)))
        self.y = np.searchsorted(self.classes, labels)
        self.mu, self.sd, self.ref = {}, {}, {}
        for k in FEATS:
            x = np.asarray(d[k], np.float64)
            self.mu[k], self.sd[k] = x.mean(0), x.std(0) + 1e-6
            self.ref[k] = _unit((x - self.mu[k]) / self.sd[k]).astype(np.float32)
        return self

    def fit(self, ds, per=TRAIN_PER, log=print):
        """Dataset 의 train 사진으로만 학습. 카테고리마다 per 장."""
        parts, labels = [], []
        for name in ds.categories:
            cat = ds.category(name)
            rows = cat.train.sample(min(per, len(cat.train)), random_state=0)
            for _, x in cat.batches(rows, batch=64):
                parts.append(describe(x, self.nets))
                labels += [name] * len(x)
            log(f"  판별기 특징 {name}")
        d = {k: np.concatenate([p[k] for p in parts]) for k in FEATS}
        return self.fit_features(d, np.array(labels))

    def proba(self, images):
        """(n, 카테고리 수) 확률."""
        d = describe(images, self.nets)
        rows = np.arange(len(images))
        total = np.zeros((len(images), len(self.classes)))
        for k in FEATS:
            q = _unit((np.asarray(d[k], np.float64) - self.mu[k]) / self.sd[k]).astype(np.float32)
            s = q @ self.ref[k].T
            idx = np.argpartition(-s, K, 1)[:, :K]
            votes = np.zeros_like(total)
            for j in range(K):
                np.add.at(votes, (rows, self.y[idx[:, j]]), np.exp(TEMP * s[rows, idx[:, j]]))
            total += votes / votes.sum(1, keepdims=True)
        return total / len(FEATS)

    def predict(self, images):
        """(n,) 카테고리 이름."""
        return self.classes[self.proba(images).argmax(1)]

    def save(self, path=PATH):
        arrays = {f"{p}_{k}": getattr(self, p)[k] for p in ("mu", "sd", "ref") for k in FEATS}
        np.savez(path, classes=self.classes, y=self.y, **arrays)

    @classmethod
    def load(cls, path=PATH):
        if not path.exists():
            raise FileNotFoundError(f"{path} 가 없음. 먼저 만들 것 (python main.py router)")
        z = np.load(path)                             # 문자열 배열이라 pickle 필요 없음
        r = cls()
        r.classes, r.y = z["classes"], z["y"]
        r.mu = {k: z[f"mu_{k}"] for k in FEATS}
        r.sd = {k: z[f"sd_{k}"] for k in FEATS}
        r.ref = {k: z[f"ref_{k}"] for k in FEATS}
        return r


_ROUTER = []


def _router():
    """판별기는 한 번만 읽어 나눠 씀 (카테고리마다 load_model 을 불러도 다시 읽지 않음)."""
    if not _ROUTER:
        _ROUTER.append(Router.load())
    return _ROUTER[0]


class Routed:
    """사진마다 카테고리를 판별해 그 카테고리 모델로 맵·점수를 냄. 점수·맵은 그 모델 임계값으로 나눈 값.

    카테고리 모델은 처음 쓸 때 불러오고, 메모리 때문에 최근 cache 개만 들고 있음.
    """

    threshold = 1.0

    def __init__(self, router=None, cache=4):
        self.router = router or _router()
        self.cache = cache
        self.models = OrderedDict()
        self.last_routes = None

    def model(self, name):
        from .model import load_category_model
        if name in self.models:
            self.models.move_to_end(name)
        else:
            self.models[name] = load_category_model(name)
            while len(self.models) > self.cache:
                self.models.popitem(last=False)
        return self.models[name]

    def score_map(self, images):
        routes = self.router.predict(images)
        maps = np.zeros((len(images), 256, 256), np.float32)
        scores = np.zeros(len(images))
        for name in dict.fromkeys(routes):
            i = np.flatnonzero(routes == name)
            m = self.model(name)
            if not m.threshold:
                raise ValueError(f"artifacts/{name}/threshold.txt 가 없음. 판별 결과를 섞으려면 임계값이 필요함")
            x = images[i]
            mp = m.score_map(x)
            s = m.score(x)
            maps[i] = mp / m.threshold
            scores[i] = s / m.threshold
        self.last_routes = routes
        self._last = (images, maps, scores)
        return maps

    def score(self, images):
        last = getattr(self, "_last", (None, None, None))
        if last[0] is not images:
            self.score_map(images)
        return self._last[2]
