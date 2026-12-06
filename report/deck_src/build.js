// 진행 상황·결론 발표 자료 (pptxgenjs, 구조화된 덱)
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const FIG = process.argv[3];

const THEME = {
  name: "Patch Teal",
  headFontFace: "Malgun Gothic",
  bodyFontFace: "Malgun Gothic",
  colors: {
    dk1: "1F2933", lt1: "FFFFFF", dk2: "15313D", lt2: "EEF3F5",
    accent1: "0E7C86", accent2: "E39B1B", accent3: "9AA8B2",
    accent4: "C2410C", accent5: "3B6E8F", accent6: "5B7F2A",
    hlink: "0E7C86", folHlink: "3B6E8F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "제조 비전 이상탐지: 진행 상황과 결론";
pres.author = "장서연";
const C = pres.SchemeColor;

const W = 13.333, M = 0.6;

// ---------------------------------------------------------------- 레이아웃
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: 7.6, h: 2.0, fontSize: 40, bold: true, align: "left",
        color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.25, w: 7.6, h: 1.4, fontSize: 16, align: "left",
        color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.85, fontSize: 30, bold: true, align: "left",
        color: C.text1, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "제조 비전 이상탐지 · 진행 상황과 결론", options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10,
        color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.45, w: W - 2 * M, h: 0.9, fontSize: 32, bold: true, align: "left",
        color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});

// ---------------------------------------------------------------- 도우미
const shadow = () => ({ type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 });
let nObj = 0;
const nm = (s) => `${s}_${++nObj}`;

function card(s, x, y, w, h, fill = C.background2, opts = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { color: fill, width: 0 }, shadow: opts.shadow ? shadow() : undefined, objectName: nm("card") });
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", objectName: nm("text"), ...o });
}
function dot(s, x, y, label, fill = C.accent1, d = 0.42) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nm("dot") });
  s.addText(label, { isTextBox: true, x, y, w: d, h: d, margin: 0, align: "center", valign: "middle", fontSize: 14,
    bold: true, color: C.background1, objectName: nm("dotlabel") });
}
function stat(s, x, y, w, big, label, color = C.accent1, size = 40) {
  card(s, x, y, w, 1.75, C.background2);
  text(s, big, { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: 0.8, fontSize: size, bold: true, color, valign: "middle" });
  text(s, label, { x: x + 0.25, y: y + 1.0, w: w - 0.5, h: 0.65, fontSize: 13, color: C.text1 });
}
// 작은 칸 격자 모티프 (정상 칸 사이 이상 칸 하나)
function patchGrid(s, x, y, n, cell, gap, hot) {
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const isHot = hot.some(([a, b]) => a === i && b === j);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + j * (cell + gap), y: y + i * (cell + gap), w: cell, h: cell,
      rectRadius: 0.03, fill: { color: isHot ? C.accent2 : C.accent1, transparency: isHot ? 0 : 70 },
      line: { color: isHot ? C.accent2 : C.accent1, width: 0 }, objectName: nm("patch") });
  }
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  legendFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent3,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, dataLabelFontSize: 10, legendFontSize: 12, dataLabelColor: HEX.dk1,
  valGridLine: { color: "E3E8EB", size: 0.75 }, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false };

function content(section, title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

// ================================================================ 1. 표지
pres.addSection({ title: "개요" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "개요" });
  s.addText("제조 비전 이상탐지\n진행 상황과 결론", { placeholder: "title" });
  s.addText("38개 카테고리 · PatchCore + DINOv2\n2026년 12월 7일 · 장서연 (통합·임계값)", { placeholder: "body" });
  patchGrid(s, 9.0, 1.7, 7, 0.44, 0.1, [[2, 4], [3, 4], [3, 5]]);
  text(s, "정상 칸 사이에서 낯선 칸을 찾는다", { x: 9.0, y: 5.6, w: 3.7, h: 0.4, fontSize: 12, color: C.background2 });
  s.addNotes("38개 카테고리 이상탐지 과제의 진행 상황과 결론을 정리한 자료입니다.");
}

// ================================================================ 2. 요약
{
  const s = content("개요", "한 장 요약: 백본 교체로 0.917 → 0.924");
  const cw = 2.85, gap = 0.2;
  stat(s, M, 1.45, cw, "0.917", "현재 최종 점수\n(38개 평균, artifacts 확정본)", C.text1);
  stat(s, M + (cw + gap), 1.45, cw, "0.924", "DINOv2 교체 10개\n반영 시 (팀원 동의 대기)", C.accent1);
  stat(s, M + 2 * (cw + gap), 1.45, cw, "93%", "맞힌 불량 중 결함 부위가\n점수를 올린 비율 (LIME)", C.accent1);
  stat(s, M + 3 * (cw + gap), 1.45, cw, "10 / 10", "Colab 학습 모델을\n로컬 재채점해 완전 일치", C.accent1);
  const rows = [
    ["백본이 성능을 결정", "옵션 미세조정은 대부분 ±0.01. ResNet18 → DINOv2 8·12블록 교체가 결정적이었음"],
    ["임계값은 단순한 규칙", "기본 q=0.92 (val 정상 점수의 92% 지점), 근거가 뚜렷한 6개만 카테고리 최적 F1"],
    ["판단 근거는 타당", "남은 오류는 아주 작은 결함과, 정상끼리도 다양한 agri·groc 에 몰려 있음"],
  ];
  rows.forEach(([h, b], i) => {
    const y = 3.65 + i * 1.0;
    dot(s, M, y + 0.05, String(i + 1));
    text(s, h, { x: M + 0.65, y, w: 3.2, h: 0.5, fontSize: 18, bold: true, valign: "middle" });
    text(s, b, { x: M + 3.9, y, w: 8.2, h: 0.55, fontSize: 15, valign: "middle" });
  });
  s.addNotes("현재 확정 점수는 0.917이고, 팀원 동의를 받아 10개 카테고리의 백본을 바꾸면 0.924가 됩니다. 해석 결과 모델의 판단 근거도 대체로 타당했습니다.");
}

// ================================================================ 3. 문제와 평가
{
  const s = content("개요", "문제: 정상 사진만으로 불량과 결함 위치 찾기");
  // 흐름
  const boxes = [["학습", "정상 사진만\n카테고리당 1,000~1,462장"], ["입력", "새 사진 한 장"], ["출력", "이상 맵 256×256\n이미지 점수 · 불량 판정"]];
  boxes.forEach(([h, b], i) => {
    const x = M + i * 4.2;
    card(s, x, 1.45, 3.7, 1.45, i === 2 ? C.accent1 : C.background2);
    const col = i === 2 ? C.background1 : C.text1;
    text(s, h, { x: x + 0.25, y: 1.6, w: 3.1, h: 0.4, fontSize: 13, bold: true, color: i === 2 ? C.background2 : C.accent1 });
    text(s, b, { x: x + 0.25, y: 2.0, w: 3.1, h: 0.8, fontSize: 16, color: col });
    if (i < 2) s.addShape(pres.shapes.CHEVRON, { x: x + 3.83, y: 1.95, w: 0.25, h: 0.45, fill: { color: C.accent3 },
      line: { color: C.accent3, width: 0 }, objectName: nm("arrow") });
  });
  // 지표
  text(s, "평가: 카테고리마다 세 지표를 평균하고, 38개를 다시 평균", { x: M, y: 3.25, w: 12, h: 0.4, fontSize: 16, bold: true });
  const mets = [["F1", "불량 판정이 맞는가. 임계값에 달림.\nval 5개 fold 중 임계값을 정하지 않은 fold 에서만 잼"],
    ["AUROC", "이미지 점수로 정상과 불량을\n얼마나 잘 가르는가 (임계값 무관)"],
    ["AUPRO", "이상 맵이 결함 영역을\n얼마나 정확히 짚는가"]];
  mets.forEach(([h, b], i) => {
    const x = M + i * 4.2;
    card(s, x, 3.8, 3.7, 1.75, C.background2);
    text(s, h, { x: x + 0.25, y: 3.95, w: 3.4, h: 0.5, fontSize: 22, bold: true, color: C.accent1 });
    text(s, b, { x: x + 0.25, y: 4.5, w: 3.25, h: 0.95, fontSize: 13 });
  });
  // 도메인
  const dom = [["agri", 4], ["elec", 11], ["groc", 3], ["mech", 11], ["med", 9]];
  text(s, "38개 카테고리", { x: M, y: 5.95, w: 1.8, h: 0.45, fontSize: 14, bold: true, valign: "middle" });
  dom.forEach(([d, n], i) => {
    const x = M + 1.9 + i * 2.0;
    card(s, x, 5.95, 1.8, 0.45, C.background2);
    text(s, `${d}  ${n}개`, { x, y: 5.95, w: 1.8, h: 0.45, fontSize: 14, align: "center", valign: "middle" });
  });
  s.addNotes("학습 데이터에는 불량이 한 장도 없습니다. F1은 임계값을 정한 데이터와 다른 fold에서만 재서 낙관적으로 나오지 않게 했습니다.");
}

// ================================================================ 4. 모델
{
  const s = content("개요", "모델: 정상 칸과의 거리로 이상을 잰다 (PatchCore)");
  const steps = ["사전학습 백본으로 사진을 32×32 칸 특징으로 바꿈",
    "정상 사진의 물체(전경) 칸 2만 개를 메모리뱅크에 저장",
    "새 사진의 칸마다 가장 가까운 정상 칸까지 거리 = 이상 맵",
    "맵 상위 1% 평균 = 점수. 임계값 이상이면 불량"];
  steps.forEach((t, i) => {
    const x = M + i * 3.07;
    card(s, x, 1.45, 2.85, 1.9, C.background2);
    dot(s, x + 0.25, 1.65, String(i + 1));
    text(s, t, { x: x + 0.25, y: 2.2, w: 2.4, h: 1.05, fontSize: 14 });
  });
  text(s, "백본 3가지. 카테고리마다 다른 것은 CONFIGS 의 옵션값뿐", { x: M, y: 3.7, w: 12, h: 0.4, fontSize: 16, bold: true });
  const hdr = { bold: true, color: HEX.lt1, fill: { color: HEX.accent1 } };
  const rows = [
    [{ text: "백본", options: hdr }, { text: "특징", options: hdr }, { text: "쓰는 곳", options: hdr }],
    ["resnet18", "layer2 + layer3 (384차원)", "mech, med_01~03, med_08·09, agri_03, groc_02"],
    ["dino", "DINOv2 ViT-S/14 마지막 층 (384)", "agri_01·02·04, groc_01·03, med_04·05"],
    ["dino_l8_12", "DINOv2 ViT-S/14 8·12번째 블록 (768), 448 입력", "elec 11개, med_06·07"],
  ];
  s.addTable(rows, { x: M, y: 4.2, w: W - 2 * M, colW: [2.0, 4.6, 5.53], fontSize: 13, color: HEX.dk1,
    border: { type: "solid", color: "D5DDE2", pt: 0.75 }, rowH: 0.48, valign: "middle", margin: [0, 0.12, 0, 0.12],
    objectName: "backbone_table" });
  text(s, "주요 옵션: fg_thr(전경 마스크) · top · coreset · border · density(드문 정상 보정) · glob · color/color_k · depth · hires · pad · view_k",
    { x: M, y: 6.3, w: 12.1, h: 0.45, fontSize: 12, color: C.accent5 });
  s.addNotes("모델 코드는 하나이고 카테고리마다 옵션만 다릅니다. 가장 큰 차이는 어떤 백본으로 칸 특징을 뽑느냐입니다.");
}

// ================================================================ 5. 작업 방식
{
  const s = content("개요", "작업 방식: 한 번에 하나, 근거가 있을 때만 채택");
  const own = [["백지현", "agri_01~04 · groc_01~03\nmed_01~05", "모델 통합"],
    ["장서연", "elec_01~11 · med_06·07", "임계값 · 통합 검증\nColab GPU 실험 · 해석"],
    ["송유나", "mech_01~11 · med_08·09", "실험 기록 · 사례 그림"]];
  own.forEach(([n, c, r], i) => {
    const y = 1.45 + i * 1.75;
    card(s, M, y, 5.4, 1.55, C.background2);
    text(s, n, { x: M + 0.3, y: y + 0.2, w: 1.6, h: 0.5, fontSize: 20, bold: true, color: C.accent1 });
    text(s, c, { x: M + 1.9, y: y + 0.22, w: 3.3, h: 0.7, fontSize: 13 });
    text(s, r, { x: M + 1.9, y: y + 0.92, w: 3.3, h: 0.55, fontSize: 12, color: C.accent5 });
  });
  const rules = [["val 은 학습에 쓰지 않음", "메모리뱅크는 train 정상만. val 은 임계값과 평가 전용"],
    ["옵션은 한 번에 하나", "효과가 없어도 기록표에 남김"],
    ["채택 기준", "최종 +0.01 이상, fold 를 50번 다르게 나눠도 90% 이상 이길 때"],
    ["팀원 설정 변경", "확실한 근거와 본인 동의가 있을 때만"]];
  rules.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.3;
    dot(s, 6.55, y, String(i + 1), C.accent2);
    text(s, h, { x: 7.15, y: y - 0.02, w: 5.6, h: 0.45, fontSize: 17, bold: true, valign: "middle" });
    text(s, b, { x: 7.15, y: y + 0.45, w: 5.6, h: 0.6, fontSize: 14 });
  });
  s.addNotes("채택 기준은 우연한 이득을 걸러내기 위해 fold를 50번 다르게 나눠 90% 이상 이기는지까지 봤습니다.");
}

// ================================================================ 6. 진행 경과
pres.addSection({ title: "과정" });
{
  const s = content("과정", "진행 경과");
  const steps = [["옵션 탐색", "elec·med 13개에서\nsigma·top·fg_thr·aug·\nbank_size 하나씩", "top 만 일부 효과"],
    ["백본 교체", "13개 ResNet18 →\nDINOv2 8·12블록", "최종 0.842 → 0.914"],
    ["임계값 규칙", "q=0.92 기본,\n최적 F1 은 6개만", "테스트 기반 임계값 배제"],
    ["통합·검증", "38개 최종 표,\n팀원 표와 대조", "백지현 12/12 일치"],
    ["Colab GPU 비교", "팀원 25개에\nDINOv2 시험", "10개 채택 후보"],
    ["해석", "38개 오탐·미탐,\nLIME, Grad-CAM", "판단 근거 확인"]];
  const x0 = M + 0.95, dx = 2.03;
  s.addShape(pres.shapes.LINE, { x: x0, y: 2.0, w: dx * 5, h: 0, line: { color: HEX.accent3, width: 2 }, objectName: "timeline" });
  steps.forEach(([h, b, r], i) => {
    const cx = x0 + i * dx;
    dot(s, cx - 0.3, 1.7, String(i + 1), i >= 4 ? C.accent2 : C.accent1, 0.6);
    text(s, h, { x: cx - 1.0, y: 2.5, w: 2.0, h: 0.45, fontSize: 16, bold: true, align: "center" });
    text(s, b, { x: cx - 1.0, y: 3.0, w: 2.0, h: 1.3, fontSize: 13, align: "center" });
    card(s, cx - 0.925, 4.55, 1.85, 0.95, C.background2);
    text(s, r, { x: cx - 0.85, y: 4.55, w: 1.7, h: 0.95, fontSize: 13, bold: true, align: "center", valign: "middle", color: C.accent1 });
  });
  text(s, "①~④ 각자 카테고리 실험과 통합 (11월 말) · ⑤~⑥ GPU 비교와 해석 (12월 초)", { x: M, y: 6.1, w: 12, h: 0.4, fontSize: 13, color: C.accent5 });
  s.addNotes("옵션 탐색에서는 효과가 거의 없었고, 백본 교체가 전환점이었습니다. 이후 임계값 규칙을 정하고, 팀원 카테고리에 같은 백본을 GPU로 시험한 뒤 해석까지 진행했습니다.");
}

// ================================================================ 7. 백본 효과
{
  const s = content("과정", "옵션 조정보다 백본 교체가 훨씬 컸다");
  s.addChart(pres.charts.BAR, [
    { name: "ResNet18", labels: ["AUROC", "AUPRO", "F1 (fold 밖)", "최종"], values: [0.895, 0.878, 0.753, 0.842] },
    { name: "DINOv2 8·12블록", labels: ["AUROC", "AUPRO", "F1 (fold 밖)", "최종"], values: [0.964, 0.933, 0.844, 0.914] },
  ], { x: M, y: 1.35, w: 7.6, h: 5.3, barDir: "col", barGapWidthPct: 60, chartColors: [HEX.accent3, HEX.accent1],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisMinVal: 0.6, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1,
    valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", showTitle: true, title: "장서연 담당 13개 평균",
    titleFontSize: 14, titleColor: HEX.dk1, ...chartText });
  const c7 = [["옵션 탐색", "sigma, top, fg_thr, aug, bank_size 를 하나씩 바꿈. 대부분 ±0.01 안, top 만 일부 효과", C.accent5],
    ["백본 교체", "13개 중 12개 채택. 가장 약하던 elec_04 는 AUROC 0.715 → 0.919", C.accent1],
    ["F1 이 가장 크게 오름", "0.753 → 0.844. 정상과 불량 점수가 더 멀어져 임계값 하나로 가르기 쉬워짐", C.accent1]];
  c7.forEach(([h, b, col], i) => {
    const y = 1.45 + i * 1.78;
    card(s, 8.6, y, 4.13, 1.6, C.background2);
    text(s, h, { x: 8.85, y: y + 0.15, w: 3.7, h: 0.42, fontSize: 16, bold: true, color: col });
    text(s, b, { x: 8.85, y: y + 0.6, w: 3.7, h: 0.9, fontSize: 13 });
  });
  s.addNotes("같은 옵션에 백본만 바꿨을 때 13개 평균 최종 점수가 0.842에서 0.914로 올랐습니다. F1이 가장 크게 올랐습니다.");
}

// ================================================================ 8. 임계값
{
  const s = content("과정", "임계값: 단순한 규칙이 안전하다");
  const cols = [
    ["기본 규칙", "q = 0.92", "val 정상 점수의 92% 지점을 임계값으로.\n32개 카테고리", C.accent1],
    ["카테고리 최적 F1", "6개", "groc_02 · elec_10 · med_08\nmed_02 · mech_03 · mech_08\n\n조건: fold 밖 F1 +0.03 이상,\n50회 중 90% 이상 이김", C.accent5],
    ["쓰지 않은 것", "되돌림", "테스트 점수로 실시간 임계값:\n채점 코드가 점수 전에 임계값을 읽어\n불가능하고 규칙 위반\n\nelec_05·09, med_04 의 최적 임계값:\n근거가 약해 q=0.92 로", C.accent4],
  ];
  cols.forEach(([h, big, b, col], i) => {
    const x = M + i * 4.1;
    card(s, x, 1.45, 3.9, 4.0, C.background2);
    text(s, h, { x: x + 0.3, y: 1.7, w: 3.3, h: 0.45, fontSize: 17, bold: true, color: col });
    text(s, big, { x: x + 0.3, y: 2.2, w: 3.3, h: 0.9, fontSize: 36, bold: true, color: col, valign: "middle" });
    text(s, b, { x: x + 0.3, y: 3.3, w: 3.4, h: 2.0, fontSize: 14 });
  });
  card(s, M, 5.7, W - 2 * M, 0.85, C.background2);
  text(s, "임계값은 F1 에만 영향. AUROC·AUPRO 는 점수와 이상 맵만으로 정해져 임계값과 무관", { x: M + 0.3, y: 5.7, w: 11.5, h: 0.85, fontSize: 15, valign: "middle" });
  s.addNotes("임계값은 F1을 직접 좌우해서 과적합하기 쉽습니다. 그래서 공통 규칙을 기본으로 하고, 이득이 크고 일관된 곳만 예외를 뒀습니다.");
}

// ================================================================ 9. 현재 성능
pres.addSection({ title: "결과" });
{
  const s = content("결과", "현재 성능: 38개 평균 0.917");
  s.addChart(pres.charts.BAR, [{ name: "최종", labels: ["med", "elec", "mech", "agri", "groc"], values: [0.933, 0.925, 0.916, 0.894, 0.869] }],
    { x: M, y: 1.35, w: 6.2, h: 5.3, barDir: "col", barGapWidthPct: 55, chartColors: [HEX.accent1], showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisMinVal: 0.8, valAxisMaxVal: 0.95, valAxisLabelFormatCode: "0.00",
      showLegend: false, showTitle: true, title: "도메인별 최종 점수", titleFontSize: 14, titleColor: HEX.dk1, ...chartText });
  const hdr = { bold: true, color: HEX.lt1, fill: { color: HEX.accent1 }, align: "center" };
  const num = (v, b) => ({ text: v, options: { align: "center", bold: !!b } });
  const rows = [
    [{ text: "구분", options: hdr }, { text: "F1", options: hdr }, { text: "AUROC", options: hdr }, { text: "AUPRO", options: hdr }, { text: "최종", options: hdr }],
    ["장서연 (13)", num("0.873"), num("0.969"), num("0.935"), num("0.926", 1)],
    ["송유나 (13)", num("0.856"), num("0.964"), num("0.922"), num("0.914", 1)],
    ["백지현 (12)", num("0.881"), num("0.966"), num("0.881"), num("0.909", 1)],
    [{ text: "전체 38개", options: { bold: true, fill: { color: HEX.lt2 } } }, { text: "0.870", options: { align: "center", bold: true, fill: { color: HEX.lt2 } } },
      { text: "0.966", options: { align: "center", bold: true, fill: { color: HEX.lt2 } } }, { text: "0.914", options: { align: "center", bold: true, fill: { color: HEX.lt2 } } },
      { text: "0.917", options: { align: "center", bold: true, color: HEX.accent1, fill: { color: HEX.lt2 } } }],
  ];
  s.addTable(rows, { x: 7.1, y: 1.6, w: 5.63, colW: [1.63, 1.0, 1.0, 1.0, 1.0], fontSize: 14, color: HEX.dk1,
    border: { type: "solid", color: "D5DDE2", pt: 0.75 }, rowH: 0.52, valign: "middle", margin: [0, 0.1, 0, 0.1], objectName: "owner_table" });
  text(s, "약한 곳: AUROC 는 모두 높지만 agri·groc 는 위치(AUPRO)와 판정(F1)이 낮음. 최하위 groc_02 0.799, agri_01 0.863",
    { x: 7.1, y: 4.6, w: 5.63, h: 1.0, fontSize: 14 });
  text(s, "F1 은 fold 밖 값. 임계값: q=0.92 32개, 카테고리 최적 6개", { x: 7.1, y: 5.85, w: 5.63, h: 0.6, fontSize: 12, color: C.accent5 });
  s.addNotes("현재 확정본은 0.917입니다. AUROC는 모든 도메인에서 높고, 차이는 주로 판정(F1)과 위치(AUPRO)에서 납니다.");
}

// ================================================================ 10. 채택 후보 10개
{
  const s = content("결과", "DINOv2 교체 10개를 반영하면 0.924");
  const cats = ["mech_01", "mech_02", "mech_04", "mech_05", "mech_06*", "mech_09", "mech_10", "med_03", "med_08", "med_09"];
  s.addChart(pres.charts.BAR, [
    { name: "현재", labels: cats, values: [0.892, 0.916, 0.881, 0.815, 0.907, 0.937, 0.944, 0.945, 0.920, 0.882] },
    { name: "DINOv2 교체", labels: cats, values: [0.940, 0.929, 0.917, 0.877, 0.913, 0.945, 0.958, 0.957, 0.952, 0.917] },
  ], { x: M, y: 1.35, w: 8.0, h: 5.35, barDir: "col", barGapWidthPct: 45, chartColors: [HEX.accent3, HEX.accent1],
    showValue: false, valAxisMinVal: 0.75, valAxisMaxVal: 1.0, valAxisLabelFormatCode: "0.00", showLegend: true, legendPos: "b",
    showTitle: true, title: "카테고리별 최종 점수", titleFontSize: 14, titleColor: HEX.dk1, ...chartText, catAxisLabelFontSize: 11 });
  stat(s, 8.95, 1.45, 3.78, "0.917 → 0.924", "38개 평균 최종 점수", C.accent1, 30);
  text(s, "송유나 0.914 → 0.934\n백지현 0.909 → 0.911", { x: 9.2, y: 3.35, w: 3.5, h: 0.6, fontSize: 13, color: C.accent5 });
  const notes = ["10개 모두 50회 중 90% 이상 이김", "Colab 모델을 로컬에서 다시 채점: 점수 상관 1.0000, 차이 0",
    "agri·groc 는 교체하면 나빠져 유지 (groc_02 0.755 → 0.690)", "* mech_06 은 border·density 도 뺌. 반영은 팀원 동의 후"];
  notes.forEach((t, i) => text(s, t, { x: 8.95, y: 4.15 + i * 0.66, w: 3.78, h: 0.62, fontSize: 13, bullet: true }));
  s.addNotes("팀원 25개 카테고리에 같은 기준으로 시험해 10개가 통과했습니다. Colab에서 학습한 모델을 로컬에서 다시 채점해 결과가 완전히 같은 것도 확인했습니다.");
}

// ================================================================ 11. 해석: 맞힌 불량
pres.addSection({ title: "해석" });
function figHeaders(s, y, x0, w, labels) {
  const n = labels.length, cw = w / n;
  labels.forEach((l, i) => text(s, l, { x: x0 + i * cw, y, w: cw, h: 0.35, fontSize: 12, align: "center", color: C.accent5, bold: true }));
}
{
  const s = content("해석", "해석 ① 맞힌 불량은 결함을 보고 맞혔다");
  const fw = 8.4, fh = fw * 446 / 1868;
  figHeaders(s, 1.45, M, fw, ["불량 (초록 = 결함)", "채운 정상 사진", "LIME: 빨강 = 점수 올림", "이상 맵 / 임계값"]);
  s.addImage({ path: path.join(FIG, "lime_tp.png"), x: M, y: 1.85, w: fw, h: fh, altText: "mech_01 stain 불량의 LIME 결과: 결함 조각이 점수를 가장 많이 올림", objectName: "lime_tp" });
  text(s, "mech_01 stain · 점수/임계값 1.81", { x: M, y: 1.95 + fh, w: fw, h: 0.35, fontSize: 11, color: C.accent3 });
  card(s, M, 4.65, fw, 1.95, C.background2);
  text(s, "LIME 을 이렇게 씀", { x: M + 0.3, y: 4.8, w: 7.8, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
  text(s, "사진을 40개 안팎의 조각으로 나누고, 일부 조각을 가장 비슷한 학습 정상 사진으로 바꿔 200번 채점함. 점수를 많이 떨어뜨리는 조각 = 판단 근거. 회색으로 가리면 회색 자체가 이상이라 정상으로 채움",
    { x: M + 0.3, y: 5.25, w: 7.8, h: 1.25, fontSize: 13 });
  stat(s, 9.4, 1.45, 3.33, "71 / 76", "맞힌 불량 중 점수를 가장 올린\n조각이 결함 위인 경우 (93%)", C.accent1);
  card(s, 9.4, 3.4, 3.33, 3.2, C.background2);
  text(s, "이상 맵 최고점이\n결함 안에 있는 비율", { x: 9.65, y: 3.55, w: 2.9, h: 0.75, fontSize: 14, bold: true });
  [["장서연", "0.81"], ["백지현", "0.78"], ["송유나", "0.66"]].forEach(([n, v], i) => {
    text(s, n, { x: 9.65, y: 4.5 + i * 0.6, w: 1.6, h: 0.5, fontSize: 15, valign: "middle" });
    text(s, v, { x: 11.3, y: 4.5 + i * 0.6, w: 1.2, h: 0.5, fontSize: 20, bold: true, color: C.accent1, align: "right", valign: "middle" });
  });
  s.addNotes("맞힌 불량은 결함 부위를 정상으로 바꾸면 점수가 떨어졌습니다. 배경이나 우연한 무늬로 맞힌 것이 아니라는 근거입니다.");
}

// ================================================================ 12. 해석: 놓친 불량
{
  const s = content("해석", "해석 ② 놓친 불량은 결함이 정상 변화에 묻혔다");
  const fw = 8.4, fh = fw * 446 / 1868;
  figHeaders(s, 1.45, M, fw, ["놓친 불량 (초록 = 결함)", "채운 정상 사진", "LIME: 결함 조각 영향 없음", "이상 맵 / 임계값"]);
  s.addImage({ path: path.join(FIG, "lime_fn.png"), x: M, y: 1.85, w: fw, h: fh, altText: "mech_01 scratch 미탐: 결함 조각이 점수를 올리지 않음", objectName: "lime_fn" });
  text(s, "mech_01 scratch · 점수/임계값 0.97 (임계값 바로 아래)", { x: M, y: 1.95 + fh, w: fw, h: 0.35, fontSize: 11, color: C.accent3 });
  s.addChart(pres.charts.BAR, [{ name: "미탐", labels: ["최고점이 테두리", "결함 면적 0.5% 미만", "최고점이 결함 밖"], values: [5, 45, 50] }],
    { x: M, y: 4.55, w: fw, h: 2.15, barDir: "bar", barGapWidthPct: 45, chartColors: [HEX.accent2], showValue: true,
      dataLabelPosition: "outEnd", showLegend: false, showTitle: true, title: "미탐 122장의 단서 (한 장에 여럿 가능)", titleFontSize: 13,
      titleColor: HEX.dk1, valAxisHidden: true, ...chartText, valGridLine: { style: "none" } });
  stat(s, 9.4, 1.45, 3.33, "13 / 57", "놓친 불량 중 결함 조각이\n점수를 올린 경우 (23%)", C.accent2);
  card(s, 9.4, 3.4, 3.33, 3.2, C.background2);
  text(s, "뜻", { x: 9.65, y: 3.55, w: 2.9, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });
  text(s, "위치를 잘못 짚은 게 아니라 결함이 안 보인 것. 임계값을 낮춰 잡기보다, 작은 결함 감도(top 비율, 해상도)를 올려야 함",
    { x: 9.65, y: 4.0, w: 2.9, h: 2.4, fontSize: 14 });
  s.addNotes("놓친 불량은 대부분 결함이 매우 작거나, 모델이 결함이 아닌 다른 곳을 가장 이상하다고 봤습니다. LIME에서도 결함 조각이 점수에 거의 영향을 주지 않았습니다.");
}

// ================================================================ 13. 해석: 백본과 위치
{
  const s = content("해석", "해석 ③ DINOv2 는 결함 위치도 더 정확히 짚는다");
  const fw = 6.6, fh = fw * 468 / 1460;
  figHeaders(s, 1.4, M, fw, ["원본", "ResNet18 (현재)", "DINOv2 8·12블록"]);
  s.addImage({ path: path.join(FIG, "bb_anom.png"), x: M, y: 1.78, w: fw, h: fh, altText: "med_03 불량: ResNet18 은 0.96 으로 놓치고 DINOv2 는 1.19 로 결함 위에서 잡음", objectName: "bb_anom" });
  text(s, "불량: ResNet18 0.96 (놓침) → DINOv2 1.19, 최고점이 결함 안", { x: M, y: 1.86 + fh, w: fw, h: 0.32, fontSize: 12 });
  const y2 = 2.35 + fh;
  s.addImage({ path: path.join(FIG, "bb_fp.png"), x: M, y: y2, w: fw, h: fh, altText: "med_03 정상: ResNet18 은 1.09 로 오탐, DINOv2 는 0.83", objectName: "bb_fp" });
  text(s, "정상: ResNet18 1.09 (오탐) → DINOv2 0.83", { x: M, y: y2 + fh + 0.08, w: fw, h: 0.32, fontSize: 12 });
  stat(s, 7.7, 1.45, 5.03, "0.72 → 0.80", "팀원 25개에서 이상 맵 최고점이\n결함 안에 있는 비율 (21개 개선)", C.accent1);
  card(s, 7.7, 3.4, 5.03, 2.75, C.background2);
  text(s, "크게 오른 곳", { x: 7.95, y: 3.55, w: 4.5, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
  [["med_03", "0.73 → 0.97"], ["mech_07", "0.55 → 0.79"], ["mech_04", "0.62 → 0.78"], ["agri_03", "0.59 → 0.76"]].forEach(([c, v], i) => {
    text(s, c, { x: 7.95, y: 4.05 + i * 0.5, w: 1.8, h: 0.45, fontSize: 15, valign: "middle" });
    text(s, v, { x: 10.3, y: 4.05 + i * 0.5, w: 2.2, h: 0.45, fontSize: 16, bold: true, align: "right", valign: "middle" });
  });
  text(s, "그림: med_03. 색 = 이상 맵 ÷ 각 모델 임계값 (1 이상이면 불량), + = 최고점", { x: 7.7, y: 6.3, w: 5.03, h: 0.45, fontSize: 11, color: C.accent3 });
  s.addNotes("같은 사진에서 ResNet18은 결함을 놓치고 정상의 무늬를 오탐했지만, DINOv2는 결함 위에서 점수가 올라갔습니다. 점수뿐 아니라 위치가 정확해졌다는 근거입니다.");
}

// ================================================================ 14. 해석: 도메인 난이도
{
  const s = content("해석", "해석 ④ agri·groc 는 불량과 정상 변화가 같은 크기");
  s.addChart(pres.charts.BAR, [
    { name: "불량", labels: ["mech", "med", "elec", "agri", "groc"], values: [5.5, 3.8, 2.5, 1.7, 1.7] },
    { name: "오탐 난 정상", labels: ["mech", "med", "elec", "agri", "groc"], values: [3.6, 2.3, 1.9, 1.4, 1.8] },
  ], { x: M, y: 1.35, w: 7.4, h: 5.3, barDir: "col", barGapWidthPct: 55, chartColors: [HEX.accent2, HEX.accent3], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 6, valAxisLabelFormatCode: "0",
    showLegend: true, legendPos: "b", showTitle: true, title: "가장 이상한 칸 거리 ÷ 정상끼리 보통 거리 (중앙값)",
    titleFontSize: 14, titleColor: HEX.dk1, ...chartText });
  card(s, 8.4, 1.45, 4.33, 2.0, C.background2);
  text(s, "구조적으로 어려운 도메인", { x: 8.65, y: 1.6, w: 3.9, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });
  text(s, "농산물·식료품은 정상끼리도 모양이 다양해 결함이 그 안에 묻힘. 점수표 하위권과 일치 (groc_02 0.799, agri_01 0.863)",
    { x: 8.65, y: 2.05, w: 3.9, h: 1.3, fontSize: 13 });
  card(s, 8.4, 3.65, 4.33, 1.55, C.background2);
  text(s, "오탐 235장", { x: 8.65, y: 3.8, w: 3.9, h: 0.4, fontSize: 15, bold: true, color: C.accent5 });
  text(s, "q=0.92 라 정상의 8% 는 구조적 오탐. 단서: 테두리 27, 밝기 이탈 26 (groc_02 는 23장 중 8장)",
    { x: 8.65, y: 4.22, w: 3.9, h: 0.9, fontSize: 13 });
  card(s, 8.4, 5.4, 4.33, 1.25, C.background2);
  text(s, "Grad-CAM 은 보조용: 최고점이 결함 위 71/128 (55%). 거리 기반 모델이라 거칠게 나옴",
    { x: 8.65, y: 5.4, w: 3.9, h: 1.25, fontSize: 13, valign: "middle" });
  s.addNotes("mech는 불량이 정상보다 훨씬 멀리 떨어져 있어 쉽고, agri와 groc는 불량과 정상 변화가 같은 크기라 어렵습니다.");
}

// ================================================================ 15. 결론
pres.addSection({ title: "결론" });
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "결론" });
  s.addText("결론", { placeholder: "title" });
  const items = [["백본이 성능을 결정했다", "옵션 조정은 ±0.01. DINOv2 8·12블록 교체는 13개 최종 +0.072, 팀원 10개 반영 시 38개 평균 +0.007. 결함 위치도 더 정확해짐"],
    ["임계값은 단순한 규칙이 안전하다", "q=0.92 기본, 이득이 크고 일관된 6개만 카테고리 최적. 과적합 위험이 큰 개별 조정은 되돌림"],
    ["판단 근거는 대체로 타당하다", "맞힌 불량의 93% 는 결함 부위 때문에 점수가 오름. 남은 오류는 작은 결함과 agri·groc 의 정상 다양성"]];
  items.forEach(([h, b], i) => {
    const y = 1.65 + i * 1.65;
    dot(s, M, y + 0.05, String(i + 1), C.accent2, 0.55);
    text(s, h, { x: M + 0.85, y, w: 11.2, h: 0.55, fontSize: 22, bold: true, color: C.background1, valign: "middle" });
    text(s, b, { x: M + 0.85, y: y + 0.6, w: 11.2, h: 0.8, fontSize: 15, color: C.background2 });
  });
  patchGrid(s, 11.5, 6.35, 2, 0.28, 0.07, [[0, 1]]);
  s.addNotes("세 가지로 정리합니다. 백본이 결정적이었고, 임계값은 단순한 규칙을 지켰고, 해석 결과 모델의 판단 근거도 타당했습니다.");
}

// ================================================================ 16. 남은 일
{
  const s = content("결론", "남은 일");
  const todo = [["팀원 동의", "송유나 9개, 백지현 med_03 에 DINOv2 교체 동의 받기", "대기"],
    ["CONFIGS 반영", "backbone=\"dino_l8_12\" 추가, mech_06 은 border·density 제거", "동의 후"],
    ["모델·임계값 반영", "기존 모델 백업 → 10개 교체, med_08 최적 F1 · 나머지 q=0.92, load_model 확인, 최종 표 재생성", "동의 후"],
    ["개선 여지", "작은 결함 감도 (top, 해상도), groc_02 밝기 오탐, agri·groc 정상 다양성", "선택"],
    ["제출 전 점검", "전체 train · check 실행", "마지막"]];
  todo.forEach(([h, b, tag], i) => {
    const y = 1.45 + i * 1.07;
    card(s, M, y, W - 2 * M, 0.9, C.background2);
    dot(s, M + 0.25, y + 0.24, String(i + 1));
    text(s, h, { x: M + 0.9, y, w: 2.8, h: 0.9, fontSize: 17, bold: true, valign: "middle" });
    text(s, b, { x: M + 3.8, y, w: 6.6, h: 0.9, fontSize: 14, valign: "middle" });
    const tc = tag === "대기" ? C.accent2 : (tag === "동의 후" ? C.accent1 : C.accent3);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: W - M - 1.6, y: y + 0.24, w: 1.35, h: 0.42, rectRadius: 0.21, fill: { color: tc },
      line: { color: tc, width: 0 }, objectName: nm("tag") });
    text(s, tag, { x: W - M - 1.6, y: y + 0.24, w: 1.35, h: 0.42, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle" });
  });
  s.addNotes("가장 먼저 팀원 동의를 받아 10개 카테고리를 반영하고, 최종 표를 다시 만듭니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
