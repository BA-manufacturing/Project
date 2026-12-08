# 제조 비전 이상탐지 — 팀 제출본

정상 이미지만으로 학습한 패치 최근접 이웃 모델(PatchCore 를 단순화한 것)을 카테고리마다 하나씩 두고,
**입력 사진의 카테고리는 판별기가 스스로 정함**. 채점 때 학습은 다시 돌리지 않으며,
`load_model()` 은 `artifacts/` 의 배열만 읽음.

| 담당 | 카테고리 |
|---|---|
| 백지현 | agri_01~04, groc_01~03, med_01~05 |
| 장서연 | elec_01~11, med_06·07, 카테고리 판별기, 임계값, 통합 |
| 송유나 | mech_01~11, med_08·09 |

---

## 실행 순서

제출 파일 하나가 1GB 를 넘을 수 없어서 zip 을 여러 개로 나눴음. **`submission_1.zip`, `submission_2.zip`, `submission_3.zip` 을
모두 같은 곳에 풀면** `submission/` 폴더 하나로 합쳐짐 (모두 `submission/` 아래에 파일이 들어 있고 겹치는 파일은 없음).
`submission_1.zip` 에 코드·README·PDF·백본 가중치·판별기와 카테고리 모델 일부, 나머지 zip 에 남은 카테고리 모델.
하나라도 빠지면 그 카테고리에서 `model.npz 가 없음` 오류가 남.
아래 명령은 `submission/` 안에서 실행함.

```bash
uv sync                                   # pyproject.toml + uv.lock 그대로 설치 (torch 가 있어 첫 설치는 오래 걸림)
unzip dataset.zip                         # dataset/ 이 생김. 다른 곳에 있으면 아래 명령에 --data <폴더>

uv run python main.py check               # 38개 카테고리 출력 규격 검사 (카테고리당 16장)
uv run python main.py eval                # val 채점
uv run python main.py eval --split test   # 채점자용 (비공개 test)
```

학습 결과는 모두 `artifacts/` 에 들어 있으므로 위 순서에 학습 단계는 없음.
처음부터 다시 만들 때만 아래를 씀 (CPU 로 DINOv2 카테고리는 하나에 15분~2시간).

```bash
uv run python main.py train               # 카테고리별 모델 -> artifacts/<카테고리>/model.npz (train 만 사용)
uv run python main.py router              # 카테고리 판별기 -> artifacts/router.npz (train 만 사용)
```

`threshold.txt` 는 val 점수로 정한 값임 (아래 "val 사용"). 정하는 데 쓴 실험 스크립트(5-fold 비교)는 팀 저장소에만 있고
제출본에는 채점에 필요한 파일만 넣었음.

### 사전 준비

- **백본 가중치는 `artifacts/` 에 들어 있음**. 인터넷 없이 돌아감.

  | 파일 | 내용 | 쓰는 곳 |
  |---|---|---|
  | `artifacts/resnet18.pt` | torchvision ResNet18 ImageNet 가중치 (`state_dict`) | resnet18 백본, 판별기 |
  | `artifacts/dinov2_vits14.pt` | timm `vit_small_patch14_dinov2` 가중치 (`state_dict`) | `backbone="dino"` |
  | `artifacts/dinov2_small/` | Hugging Face `facebook/dinov2-small` (`config.json`, `model.safetensors`) | `backbone="dino_l8_12"`, 판별기 |

  파일이 없을 때만 첫 실행에서 내려받아 같은 자리에 저장함 (`src/features/backbone.py`).
- **특징 캐시는 필요 없음**. `runs/`, `features/` 는 실험용 캐시이고 제출본에 없음. 채점은 사진에서 바로 특징을 뽑음.
- 사용 패키지는 모두 `pyproject.toml` 과 `uv.lock` 에 있음 (numpy, scipy, scikit-learn, pandas, pillow, torch, torchvision, timm, transformers 등).

---

## 구조

```
main.py                 train / router / check / eval / baselines
src/
  model.py                모델 (Model), 카테고리별 옵션 CONFIGS, load_model
  router.py               카테고리 판별기 (Router), 판별 후 카테고리 모델을 부르는 Routed
  features/               백본 (ResNet18, DINOv2), 칸 특징, 업샘플·블러
  data.py schema.py metrics.py evaluate.py explain.py paths.py
pyproject.toml, uv.lock 패키지
artifacts/
  <카테고리>/model.npz      카테고리 모델 (38개)
  <카테고리>/threshold.txt  임계값
  router.npz              카테고리 판별기
  resnet18.pt, dinov2_vits14.pt, dinov2_small/   백본 가중치
발표자료.pdf
```

---

## 모델

모델 코드는 전 카테고리 공통(`src/model.py` 의 `Model`)이고, 카테고리마다 다른 것은 `CONFIGS` 의 옵션뿐임.

1. 사전학습 백본으로 사진을 32x32 칸 특징으로 바꿈
   (`resnet18` layer2+3 / `dino` DINOv2 마지막 층 / `dino_l8_12` DINOv2 8·12번째 블록).
2. train 정상 칸 특징을 메모리뱅크로 저장. 칸마다 뱅크에서 가장 가까운 정상 칸까지 거리가 그 칸의 이상 정도.
3. 전경 마스크 밖은 0, 256x256 으로 키우고 블러한 것이 이상 맵. 맵 상위 `top` 비율의 평균이 이미지 점수.
4. 카테고리별 옵션: `glob`·`glob_r18` (사진 전체 특징 거리), `color`·`color_k` (색 거리), `depth` (테두리 보정),
   `hires`, `pad`, `border`, `density` (국소 밀도 정규화), `view_k` (방향별 눈금), `coreset`, `aug`.
   각 옵션의 뜻과 근거는 `src/model.py` 의 `Model` 설명과 `CONFIGS` 주석에 있음.

### 카테고리 판별 (`src/router.py`)

채점 때는 카테고리가 주어지지 않으므로 `load_model()` 은 카테고리 인자를 쓰지 않고, 사진마다 카테고리를 판별함.

- 사진 한 장을 요약 특징 세 개로 바꿈: ResNet18 layer2·3·4 격자 평균, DINOv2-S (224 입력) CLS 토큰,
  전경 칸 RGB 히스토그램 (4x4x4).
- 특징마다 train 기준으로 표준화·L2 정규화 → 기준 사진(카테고리당 train 300장, 전부 정상)과 코사인 유사도 →
  가까운 10장의 가중 투표로 카테고리 확률 → 세 확률의 평균이 가장 높은 카테고리.
- 그 카테고리 모델로 맵과 점수를 내고, **그 모델의 임계값으로 나눔**. 여러 모델의 점수 눈금이 다르기 때문이며,
  나눈 값이 1 이상이면 불량이므로 `Routed.threshold = 1.0`. 카테고리를 맞게 고른 사진은 나누기 전과 순위·판정이 같음.
- 판별 방법은 val 로 골랐음. val 4,437장 정확도 0.9815 (정상 0.994, 불량 0.956).
  틀린 82장은 대부분 서로 닮은 카테고리 사이 (agri_03, med_04↔med_07, groc_01).

---

## 전처리

| 종류 | 무엇 | 어디에 |
|---|---|---|
| **train 으로 계산해 저장** | 칸 특징 표준화 평균·표준편차 (`mu`, `sd`) | `model.npz` |
| | 메모리뱅크 (`bank`), 사진 전체 특징 뱅크 (`gbank`, `gunit`) | `model.npz` |
| | 옵션별 통계: 색 표준화·색 뱅크 (`cmu`, `csd`, `cbank`, `bcol`), 테두리 깊이별 정상 거리 (`prof`), 밀도 반경 (`r`), 방향 묶음 중심·눈금 (`vcent`, `vscale`), ResNet 보조 특징 (`mu2`, `sd2`, `gbank2`) | `model.npz` |
| | 판별기: 특징별 평균·표준편차·정규화된 기준 특징, 기준 사진 라벨 | `router.npz` |
| **사진마다 그때 계산** | ImageNet 평균·표준편차 정규화, DINOv2 입력 확대 (448 또는 224, bicubic) | `src/features/backbone.py` |
| | 전경 마스크: 8픽셀 칸 평균 밝기 > `fg_thr`, 가장 큰 덩어리만, 한 칸 넓힘 | `src/model.py` `foreground` |
| | 맵 업샘플 (32 → 256), 가우시안 블러 | `src/features/patches.py` |

모든 학습 통계는 train 정상 이미지만으로 계산함.

## val 사용

- **val 은 뱅크·가중치·판별기 기준 사진에 넣지 않음.** 위 표의 저장 값은 전부 train 에서 나옴.
- val 은 옵션 고르기, 임계값 정하기 (`threshold.txt`), 판별 방법 고르기, 결과 해석 검증에만 씀.
- 옵션과 임계값 규칙은 val 을 5조각으로 나눠 확인함 (4조각으로 고르고 남은 1조각에서 잼). 임계값은 전 카테고리
  공통 분위수 q (6개 카테고리는 카테고리별 최적)이고, 저장 값은 val 전체로 정함.

## 저장 형식

- `model.npz`, `router.npz` 는 `np.savez` 로 저장한 숫자·문자열 배열뿐임. 옵션은 JSON 문자열로 함께 저장해
  불러올 때 같은 처리를 보장함. **클래스를 pickle 하지 않음** (`np.load` 기본값 `allow_pickle=False` 로 읽힘).
- 백본 가중치는 `state_dict` / safetensors.
- `threshold.txt` 는 숫자 하나.

---

## 결과 (val)

최종 점수 = (fold 밖 F1 + AUROC + AUPRO) / 3. F1 은 각 사진을 그 사진이 빠진 4조각으로 정한 임계값으로 판정해 잼.
38개 카테고리 평균.

| | F1 | AUROC | AUPRO | 최종 |
|---|---|---|---|---|
| 처음 모델 (ResNet18, 기본 옵션, 기본 임계값) | 0.365 | 0.847 | 0.835 | 0.682 |
| 카테고리를 알 때 | 0.880 | 0.971 | 0.920 | 0.924 |
| 카테고리를 판별할 때 (제출본, 추정) | 0.879 | 0.970 | (≈0.920) | ≈0.923 |

판별기의 영향 (val, `runs/routed_effect.csv`). 판별이 틀린 82장(정상 17장, 불량 65장)만 점수가 바뀌므로,
그 사진들만 판별된 카테고리 모델로 다시 채점하고 나머지는 자기 모델 점수/임계값을 그대로 씀.

- 38개 평균 AUROC −0.0008, F1 (저장한 임계값 기준) −0.0004. 영향은 12개 카테고리에만 있음.
- 가장 손해: groc_01 (13장 틀림) AUROC 0.969 → 0.935, F1 0.893 → 0.860. elec_03 AUROC −0.004.
- 오히려 오름: med_04 (17장이 다른 카테고리 모델로 감) AUROC 0.980 → 0.993, F1 0.916 → 0.935.
- AUPRO 는 맵 전체가 필요해 다시 재지 않았음. 바뀌는 것은 틀린 82장의 맵뿐이라 위 표에는 판별 전 값을 적음.
