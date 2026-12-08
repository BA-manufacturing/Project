# 제조 비전 이상탐지 — 팀 제출본

정상 이미지만으로 학습한 패치 최근접 이웃 모델(PatchCore 를 단순화한 것)을 카테고리마다 하나씩 두고,
카테고리별 학습이기 때문에 분류기가 포함돼있습니다.
채점 때 학습은 다시 돌리지 않으며, `load_model()` 은 `artifacts/` 의 배열만 읽습니다.
dataset.zip 또는 dataset/은 Cybercampus의 용량 제한으로 인해 포함할 수 없었으므로 교수님께서 submission 폴더 내에 배치해주셔야 합니다.
Cybercampus 의 파일당 1GB 제한 때문에 제출 파일을 `submission_1.zip`, `submission_2.zip`, `submission_3.zip` 으로 나눴습니다.
**세 zip 을 모두 같은 곳에 풀면** `submission/` 폴더 하나로 합쳐집니다 (하나라도 빠지면 그 카테고리에서 `model.npz 가 없음` 오류가 납니다).

---

## 실행 순서

```bash
uv sync                                   # pyproject.toml + uv.lock 그대로 설치 (torch 가 있어 첫 설치는 오래 걸림)
unzip dataset.zip                         # dataset/ 이 생김. 다른 곳에 있으면 아래 명령에 --data <폴더>

uv run python main.py check               # 38개 카테고리 출력 규격 검사 (카테고리당 16장)
uv run python main.py eval                # val 채점
uv run python main.py eval --split test   # 채점자용 (비공개 test)
```


`threshold.txt` 는 val 점수로 정한 값임. val 은 임계값·옵션 선택에만 쓰고 메모리뱅크·판별기에는 넣지 않음.

### 사전 준비 (이미 폴더에 들어가 있음.)

- 백본 가중치는 `artifacts/` 에 들어 있음

  | 파일 | 내용 | 쓰는 곳 |
  |---|---|---|
  | `artifacts/resnet18.pt` | torchvision ResNet18 ImageNet 가중치 (`state_dict`) | resnet18 백본, 판별기 |
  | `artifacts/dinov2_vits14.pt` | timm `vit_small_patch14_dinov2` 가중치 (`state_dict`) | `backbone="dino"` |
  | `artifacts/dinov2_small/` | Hugging Face `facebook/dinov2-small` (`config.json`, `model.safetensors`) | `backbone="dino_l8_12"`, 판별기 |

  파일이 없을 때만 첫 실행에서 내려받아 같은 자리에 저장함 (`src/features/backbone.py`).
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
