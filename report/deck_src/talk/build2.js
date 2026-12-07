// 다른 팀 대상 40분 발표: 설계 -> baseline -> 진단 -> 원인별 해결 -> 실패 -> 검증 (pptxgenjs, 구조화된 덱)
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const FIG = process.argv[3];        // report/fig2
const FIG1 = process.argv[4];       // report/fig
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf-8"));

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
const DOMCOL = { agri: "5B7F2A", groc: "E39B1B", elec: "0E7C86", mech: "3B6E8F", med: "C2410C" };
const DOMKO = { agri: "농산물", groc: "식료품", elec: "전자", mech: "기계", med: "의료" };
const DOMS = ["agri", "groc", "elec", "mech", "med"];

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "PatchCore 이상탐지: 원인에서 해결까지";
pres.author = "장서연";
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;
const f3 = (v) => Number(v).toFixed(3);
const pct = (v) => `${Math.round(v * 100)}%`;
const sgn = (v, d = 3) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);

// ---------------------------------------------------------------- 레이아웃
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.7, w: 8.0, h: 2.3, fontSize: 40, bold: true, align: "left",
        color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.3, w: 8.0, h: 1.5, fontSize: 16, align: "left",
        color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.6, w: 9.0, h: 1.2, fontSize: 40, bold: true, align: "left",
        color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.0, w: 9.5, h: 1.2, fontSize: 18, align: "left",
        color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: W - 2 * M, h: 0.8, fontSize: 28, bold: true, align: "left",
        color: C.text1, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "PatchCore 이상탐지 · 원인에서 해결까지", options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10,
        color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.45, w: W - 2 * M, h: 0.9, fontSize: 30, bold: true, align: "left",
        color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});

// ---------------------------------------------------------------- 도우미
let nObj = 0;
const nm = (s) => `${s}_${++nObj}`;
function card(s, x, y, w, h, fill = C.background2, line) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { color: line || fill, width: line ? 1.25 : 0 }, objectName: nm("card") });
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", objectName: nm("text"), ...o });
}
function dot(s, x, y, label, fill = C.accent1, d = 0.42, fs = 14) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nm("dot") });
  s.addText(label, { isTextBox: true, x, y, w: d, h: d, margin: 0, align: "center", valign: "middle", fontSize: fs,
    bold: true, color: C.background1, objectName: nm("dotlabel") });
}
function pngSize(p) {
  const b = fs.readFileSync(p);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
// 상자 안에 비율 유지해 넣기 (가운데 정렬)
function img(s, p, x, y, w, h, align = "center") {
  const [pw, ph] = pngSize(p);
  let iw = w, ih = (w * ph) / pw;
  if (ih > h) { ih = h; iw = (h * pw) / ph; }
  const ix = align === "left" ? x : x + (w - iw) / 2;
  s.addImage({ path: p, x: ix, y: y + (h - ih) / 2, w: iw, h: ih, objectName: nm("img"),
    altText: path.basename(p, ".png") });
  return { x: ix, y: y + (h - ih) / 2, w: iw, h: ih };
}
function patchGrid(s, x, y, n, cell, gap, hot, base = C.accent1) {
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const isHot = hot.some(([a, b]) => a === i && b === j);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + j * (cell + gap), y: y + i * (cell + gap), w: cell, h: cell,
      rectRadius: 0.03, fill: { color: isHot ? C.accent2 : base, transparency: isHot ? 0 : 70 },
      line: { color: isHot ? C.accent2 : base, width: 0 }, objectName: nm("patch") });
  }
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  legendFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent3,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, dataLabelFontSize: 10, legendFontSize: 12, dataLabelColor: HEX.dk1,
  valGridLine: { color: "E3E8EB", size: 0.75 }, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false };

// 흐름 표시 (오른쪽 위): 지금 단계 강조
const STEPS = ["설계", "baseline", "진단", "원인별 해결", "안 된 것", "해석·검증"];
function tracker(s, cur) {
  const w = 1.02, h = 0.3, gap = 0.04;
  const x0 = W - M - STEPS.length * (w + gap) + gap;
  STEPS.forEach((t, i) => {
    const on = i === cur;
    s.addShape(pres.shapes.CHEVRON, { x: x0 + i * (w + gap), y: 0.16, w, h,
      fill: { color: on ? C.accent1 : C.background2 }, line: { color: on ? C.accent1 : C.background2, width: 0 },
      objectName: nm("step") });
    s.addText(t, { isTextBox: true, x: x0 + i * (w + gap) + 0.12, y: 0.16, w: w - 0.24, h, margin: 0, fontSize: 9,
      bold: on, align: "center", valign: "middle", color: on ? C.background1 : C.accent3, objectName: nm("steplabel") });
  });
}
function content(section, title, step) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (step !== undefined) tracker(s, step);
  return s;
}
function divider(section, num, title, sub) {
  const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(sub, { placeholder: "body" });
  text(s, num, { x: M, y: 1.4, w: 3, h: 1.2, fontSize: 64, bold: true, color: C.accent2 });
  patchGrid(s, 10.3, 2.4, 5, 0.42, 0.08, [[1 + (num.length % 3), 2]]);
  return s;
}
// 원인 슬라이드: 왼쪽 그림, 오른쪽 증상/원인/해결/효과/판단
function causeSlide(no, title, fig, cap, rows, big, bigLabel, notes) {
  const s = content("4. 원인별 해결", title, 3);
  const r = img(s, fig, M, 1.55, 6.3, 5.15);
  if (cap) text(s, cap, { x: M - 0.1, y: 6.72, w: 6.6, h: 0.25, fontSize: 9, color: C.accent3, align: "center" });
  const x = 7.25, w = W - M - x;
  let y = 1.55;
  const labels = { 증상: C.accent4, 원인: C.text2, 해결: C.accent1, 판단: C.accent5 };
  rows.forEach(([k, v]) => {
    const hh = v.length > 60 ? 0.95 : v.length > 30 ? 0.72 : 0.5;
    text(s, k, { x, y, w: 0.8, h: 0.34, fontSize: 13, bold: true, color: labels[k] || C.text1 });
    text(s, v, { x: x + 0.85, y, w: w - 0.85, h: hh, fontSize: 14 });
    y += hh + 0.18;
  });
  card(s, x, 5.35, w, 1.35, C.background2);
  text(s, big, { x: x + 0.25, y: 5.45, w: w - 0.5, h: 0.65, fontSize: big.length > 18 ? 22 : 28, bold: true, color: C.accent1, valign: "middle" });
  text(s, bigLabel, { x: x + 0.25, y: 6.1, w: w - 0.5, h: 0.5, fontSize: 12 });
  s.addNotes(notes);
  return s;
}

// ================================================================ 1. 표지
pres.addSection({ title: "도입" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "도입" });
  s.addText("PatchCore 이상탐지\n원인에서 해결까지", { placeholder: "title" });
  s.addText(`38개 카테고리 · baseline ${f3(D.mean.base.final)} → ${f3(D.mean.cur.final)}\n` +
    "무엇이 틀렸는지 보고, 원인별로 고치고, 정말 결함을 보는지 확인한 과정", { placeholder: "body" });
  patchGrid(s, 9.3, 1.7, 7, 0.44, 0.1, [[2, 4], [3, 4], [3, 5]]);
  text(s, "정상 칸 사이에서 낯선 칸을 찾는다", { x: 9.3, y: 5.6, w: 3.7, h: 0.4, fontSize: 12, color: C.background2 });
  s.addNotes("같은 과제를 한 팀들께, 저희가 기본 모델에서 시작해 어떤 오류를 보고 어떤 원인이라고 판단했는지, 무엇을 고쳤고 무엇이 안 됐는지, 그리고 모델이 정말 결함을 보고 있는지 확인한 과정을 말씀드리겠습니다.");
}

// ================================================================ 2. 한 장 요약
{
  const s = content("도입", "한 장 요약: 카테고리가 아니라 '원인'으로 풀었다");
  const cw = 3.85, gap = 0.2;
  const stats = [
    [f3(D.mean.base.final), "baseline (ResNet18 기본값)\n38개 평균 최종 점수", C.accent3],
    [f3(D.mean.cur.final), "현재 확정본\n(백본 교체 10개 반영 시 " + f3(D.mean.new.final) + ")", C.accent1],
    ["7가지 원인", "오탐·미탐을 원인 종류로 묶어\n원인마다 한 가지 해결", C.accent2],
  ];
  stats.forEach(([b, l, col], i) => {
    const x = M + i * (cw + gap);
    card(s, x, 1.6, cw, 1.9);
    text(s, b, { x: x + 0.3, y: 1.75, w: cw - 0.6, h: 0.85, fontSize: 38, bold: true, color: col, valign: "middle" });
    text(s, l, { x: x + 0.3, y: 2.65, w: cw - 0.6, h: 0.75, fontSize: 13 });
  });
  // 흐름
  const fw = 1.9, fg = 0.1, y = 4.2;
  const flow = [["설계", "PatchCore +\n팀 규칙"], ["baseline", "F1 이 약점,\nagri·groc 최약"], ["진단", "오탐·미탐 +\n이상맵 최고점"],
    ["원인별 해결", "마스크·드문 정상·\n넓은·색·작은·특징·임계"], ["안 된 것", "왜 안 됐는지\n까지 기록"], ["해석·검증", "무엇이 남았나?\n결함을 보나?"]];
  flow.forEach(([h, b], i) => {
    const x = M + i * (fw + fg);
    s.addShape(pres.shapes.CHEVRON, { x, y, w: fw, h: 0.62, fill: { color: i === 3 ? C.accent2 : C.accent1 },
      line: { color: i === 3 ? C.accent2 : C.accent1, width: 0 }, objectName: nm("flow") });
    text(s, h, { x: x + 0.25, y, w: fw - 0.5, h: 0.62, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, b, { x, y: y + 0.8, w: fw, h: 0.9, fontSize: 12, align: "center", color: C.text1 });
  });
  text(s, "핵심 판단: 옵션을 늘리기보다 '이 오류는 왜 났나'를 먼저 묻고, 같은 원인의 카테고리에 같은 처방을 썼다.",
    { x: M, y: 6.1, w: W - 2 * M, h: 0.5, fontSize: 15, bold: true, color: C.text2 });
  s.addNotes("결론부터 말씀드리면, 기본 모델에서 현재까지 점수가 크게 올랐고, 그 과정은 카테고리별 튜닝이 아니라 오류의 원인을 7가지로 묶어 원인마다 처방을 정한 흐름이었습니다. 발표는 오른쪽 위 순서대로 진행합니다.");
}

// ================================================================ 3. 과제
pres.addSection({ title: "1. 설계" });
{
  const s = content("1. 설계", "과제: 정상만 보고 배워서, 처음 보는 불량을 찾고 위치까지", 0);
  img(s, path.join(FIG, "samples.png"), M, 1.5, 8.2, 4.9, "left");
  const x = 9.15, w = W - M - x;
  const items = [["5 도메인 · 38 카테고리", "농산물·식료품·전자·기계·의료"],
    ["train = 정상만", "카테고리당 정상 1,000장 내외"],
    ["val = 정상 + 불량", "평균 117장 중 불량 39장 (9~52장)"],
    ["최종 점수", "(F1 + AUROC + AUPRO) / 3\n38개 평균"]];
  items.forEach(([h, b], i) => {
    const y = 1.55 + i * 1.22;
    card(s, x, y, w, 1.08);
    text(s, h, { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
    text(s, b, { x: x + 0.2, y: y + 0.5, w: w - 0.4, h: 0.55, fontSize: 12 });
  });
  text(s, "F1 은 임계값이 있어야 나옴 → test 를 보기 전에 임계값을 정해야 하는 것이 숨은 난제",
    { x: M, y: 6.45, w: 8.3, h: 0.4, fontSize: 13, bold: true, color: C.accent4 });
  s.addNotes("다들 아시는 과제지만 저희가 중요하게 본 조건만 짚겠습니다. 학습은 정상만, 평가는 F1, AUROC, AUPRO 평균입니다. AUROC와 AUPRO는 순위만 맞으면 되지만 F1은 임계값이 있어야 합니다. 그런데 임계값은 test를 보기 전에 정해야 해서, 이것이 뒤에 나오는 원인 7번입니다.");
}

// ================================================================ 4. 파이프라인
{
  const s = content("1. 설계", "파이프라인: 칸마다 '가장 가까운 정상 칸'까지의 거리", 0);
  const boxes = [["사진", "256×256"], ["특징 추출", "32×32 칸\nResNet18 / DINOv2"], ["전경 마스크", "어두운 배경 칸 제외"],
    ["정상 칸 은행", "train 정상에서\n2만 칸"], ["이상 맵", "칸마다 최근접\n정상 칸 거리"], ["이미지 점수", "맵 상위 1% 평균"],
    ["판정", "점수 ≥ 임계값\n(val 정상 92% 지점)"]];
  const bw = 1.62, gap = 0.17, y = 1.75;
  boxes.forEach(([h, b], i) => {
    const x = M + i * (bw + gap);
    card(s, x, y, bw, 1.55, i === 3 ? C.text2 : C.background2);
    text(s, h, { x: x + 0.1, y: y + 0.15, w: bw - 0.2, h: 0.4, fontSize: 14, bold: true, align: "center",
      color: i === 3 ? C.background1 : C.accent1 });
    text(s, b, { x: x + 0.1, y: y + 0.6, w: bw - 0.2, h: 0.85, fontSize: 11, align: "center",
      color: i === 3 ? C.background2 : C.text1 });
    if (i < boxes.length - 1) s.addShape(pres.shapes.CHEVRON, { x: x + bw + 0.025, y: y + 0.64, w: 0.12, h: 0.26,
      fill: { color: C.accent3 }, line: { color: C.accent3, width: 0 }, objectName: nm("arr") });
  });
  // 손잡이 (원인 번호와 연결)
  text(s, "단계마다 손잡이가 있다 — 뒤의 원인 번호가 어느 단계를 고쳤는지", { x: M, y: 3.6, w: 9, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  const knobs = [[1, "특징 추출", "6 백본 교체 (DINOv2)\n3 전역 특징 glob · 4 색 특징 color"], [2, "전경 마스크", "1 전경 문턱 fg_thr"],
    [3, "정상 칸 은행", "2 coreset · border · density · view_k"], [5, "이미지 점수", "3·5 상위 비율 top · 해상도 hires"],
    [6, "판정", "7 임계값 규칙 q / 카테고리 최적"]];
  knobs.forEach(([, h, b], k) => {
    const cx = M + k * 2.45;
    card(s, cx, 4.15, 2.3, 1.45, C.background1, HEX.accent2);
    text(s, h, { x: cx + 0.15, y: 4.25, w: 2.0, h: 0.35, fontSize: 13, bold: true, color: C.accent2 });
    text(s, b, { x: cx + 0.15, y: 4.62, w: 2.05, h: 0.95, fontSize: 11 });
  });
  text(s, "점수 = 거리라서, 어떤 오류든 '어느 칸의 거리가 왜 크거나 작았나'로 되짚을 수 있음 → 진단이 쉬운 구조를 일부러 고름",
    { x: M, y: 5.95, w: W - 2 * M, h: 0.6, fontSize: 14, color: C.text1 });
  s.addNotes("PatchCore 계열입니다. 사진을 32×32 칸의 특징으로 바꾸고, 정상 사진들의 칸 2만 개를 은행에 넣은 뒤, 새 사진의 칸마다 가장 가까운 정상 칸까지의 거리를 이상 맵으로 씁니다. 이 구조를 고른 이유는 점수가 거리라서 틀린 판정을 칸 단위로 되짚을 수 있기 때문입니다. 아래 주황 상자는 각 단계의 손잡이이고, 번호는 뒤에서 설명할 원인 번호입니다.");
}

// ================================================================ 5. 팀 규칙
{
  const s = content("1. 설계", "실험 규칙: 우연한 개선을 걸러내는 장치", 0);
  const rules = [["val 은 은행에 넣지 않는다", "val 불량을 본 모델은 점수가 부풀려짐. val 은 채점과 임계값에만"],
    ["옵션은 한 번에 하나", "두 개를 같이 바꾸면 어느 쪽 효과인지 모름. 원인-처방을 1:1 로 확인"],
    ["채택 기준: 두 가지 모두", `최종 점수 +0.01 이상, 그리고 fold 배정을 50번 바꿔도 90% 이상 이김`],
    ["새 기능은 실험 파일에, 기본값 꺼짐", "팀원 설정을 깨지 않고 시험. 다른 사람 설정은 근거 + 동의가 있어야 바꿈"]];
  rules.forEach(([h, b], i) => {
    const y = 1.6 + i * 1.15;
    dot(s, M, y + 0.12, String(i + 1), i === 2 ? C.accent2 : C.accent1, 0.55, 18);
    text(s, h, { x: M + 0.8, y, w: 5.2, h: 0.45, fontSize: 17, bold: true });
    text(s, b, { x: M + 0.8, y: y + 0.45, w: 6.4, h: 0.55, fontSize: 13, color: C.text1 });
  });
  const x = 8.0, w = W - M - x;
  card(s, x, 1.6, w, 4.45);
  text(s, "왜 50번인가", { x: x + 0.3, y: 1.75, w: w - 0.6, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
  text(s, "불량이 카테고리당 9~52장뿐이라, 사진 몇 장의 운으로 F1 이 0.02~0.05 씩 흔들림.", { x: x + 0.3, y: 2.2, w: w - 0.6, h: 0.8, fontSize: 13 });
  text(s, `예: 카테고리별 최적 임계값은\n한 번 재면 좋아 보이지만\n50번 평균 ${f3(D.thr.cat)} vs 공통 q ${f3(D.thr.q)}\n이긴 비율 ${pct(D.thr.win)} → 동전 던지기`,
    { x: x + 0.3, y: 3.05, w: w - 0.6, h: 1.6, fontSize: 14, bold: true, color: C.text2 });
  text(s, "→ 원인 7 에서 다시 다룸", { x: x + 0.3, y: 5.4, w: w - 0.6, h: 0.4, fontSize: 12, color: C.accent3 });
  s.addNotes("세 번째 규칙이 저희 판단의 기준입니다. 불량 장수가 적어서 한 번 잰 개선은 운일 수 있습니다. 그래서 fold 배정을 50번 바꿔 다시 재고, 평균 0.01 이상 오르면서 90% 이상 이길 때만 채택했습니다. 예를 들어 카테고리별 최적 임계값은 한 번 재면 좋아 보이지만 50번 평균으로는 공통 규칙과 같았고 이긴 비율도 절반 정도였습니다.");
}

// ================================================================ 6. baseline 38개
pres.addSection({ title: "2. baseline" });
{
  const s = content("2. baseline", `baseline: 평균 ${f3(D.mean.base.final)}, 카테고리마다 편차가 크다`, 1);
  const order = D.cats.map((c, i) => i).sort((a, b) => D.base.final[a] - D.base.final[b]);
  const labels = order.map((i) => D.cats[i]);
  const data = DOMS.map((d) => ({ name: DOMKO[d], labels,
    values: order.map((i) => (D.domain[i] === d ? D.base.final[i] : 0)) }));
  s.addChart(pres.charts.BAR, data, { x: M, y: 1.5, w: 8.9, h: 5.2, barDir: "col", barGrouping: "stacked",
    chartColors: DOMS.map((d) => DOMCOL[d]), valAxisMinVal: 0.3, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1,
    valAxisLabelFormatCode: "0.0", catAxisLabelRotate: 270, ...chartText, catAxisLabelFontSize: 8, showLegend: true,
    legendPos: "t", barGapWidthPct: 30, objectName: nm("chart") });
  const x = 9.8, w = W - M - x;
  text(s, "도메인 평균", { x, y: 1.55, w, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  DOMS.slice().sort((a, b) => D.dom_mean.base[a].final - D.dom_mean.base[b].final).forEach((d, i) => {
    const y = 2.05 + i * 0.62;
    s.addShape(pres.shapes.RECTANGLE, { x, y: y + 0.1, w: 0.22, h: 0.32, fill: { color: DOMCOL[d] }, line: { color: DOMCOL[d], width: 0 }, objectName: nm("sw") });
    text(s, DOMKO[d], { x: x + 0.35, y, w: 1.3, h: 0.5, fontSize: 14, valign: "middle" });
    text(s, f3(D.dom_mean.base[d].final), { x: x + 1.6, y, w: 1.3, h: 0.5, fontSize: 18, bold: true, valign: "middle", color: DOMCOL[d] });
  });
  const lo = order.slice(0, 3).map((i) => `${D.cats[i]} ${f3(D.base.final[i])}`).join("\n");
  card(s, x, 5.25, w, 1.45);
  text(s, "가장 낮은 셋", { x: x + 0.2, y: 5.33, w: w - 0.4, h: 0.3, fontSize: 12, bold: true, color: C.accent4 });
  text(s, lo, { x: x + 0.2, y: 5.65, w: w - 0.4, h: 1.0, fontSize: 13 });
  s.addNotes("모든 카테고리에 같은 기본값, 즉 ResNet18과 기본 옵션으로 돌린 결과입니다. 현재와 같은 잣대인 fold 밖 F1로 쟀습니다. 평균은 낮지 않지만 카테고리 간 편차가 매우 큽니다. 농산물과 식료품이 가장 약했습니다.");
}

// ================================================================ 7. baseline 지표 분해
{
  const s = content("2. baseline", "어디서 잃나: F1 이 가장 낮고, AUROC 가 높아도 F1 은 무너진다", 1);
  const data = ["F1", "AUROC", "AUPRO"].map((k) => ({ name: k, labels: DOMS.map((d) => DOMKO[d]),
    values: DOMS.map((d) => D.dom_mean.base[d][k]) }));
  s.addChart(pres.charts.BAR, data, { x: M, y: 1.5, w: 7.4, h: 5.1, barDir: "col", barGrouping: "clustered",
    chartColors: [HEX.accent4, HEX.accent1, HEX.accent5], valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2,
    valAxisLabelFormatCode: "0.0", showValue: true, dataLabelFormatCode: "0.00", dataLabelPosition: "outEnd", ...chartText,
    dataLabelFontSize: 9, showLegend: true, legendPos: "t", objectName: nm("chart") });
  const x = 8.4, w = W - M - x;
  const m = D.mean.base;
  [["F1", m.F1, C.accent4], ["AUROC", m.AUROC, C.accent1], ["AUPRO", m.AUPRO, C.accent5]].forEach(([k, v, col], i) => {
    const y = 1.6 + i * 0.85;
    text(s, k, { x, y, w: 1.6, h: 0.6, fontSize: 16, bold: true, valign: "middle" });
    text(s, f3(v), { x: x + 1.7, y, w: 1.5, h: 0.6, fontSize: 26, bold: true, color: col, valign: "middle" });
  });
  card(s, x, 4.3, w, 2.3);
  text(s, "판단", { x: x + 0.25, y: 4.42, w: 2, h: 0.35, fontSize: 13, bold: true, color: C.accent5 });
  text(s, "F1 은 '정상의 꼬리'와 '불량의 꼬리'가 겹치는 곳에서 결정됨. 순위(AUROC)를 조금 올리는 것보다 겹치는 사진이 왜 생기는지를 봐야 한다 → 오탐·미탐을 직접 열어 보기로.",
    { x: x + 0.25, y: 4.8, w: w - 0.5, h: 1.7, fontSize: 13 });
  s.addNotes("지표를 나눠 보면 F1이 가장 낮습니다. AUROC가 0.9를 넘어도 F1은 크게 낮은 카테고리가 많았습니다. F1은 정상 점수 분포의 위쪽 꼬리와 불량 점수의 아래쪽 꼬리가 겹치는 사진들이 결정합니다. 그래서 다음 단계는 그 겹치는 사진, 즉 오탐과 미탐을 직접 열어 보는 것이었습니다.");
}

// ================================================================ 8. 진단 방법
pres.addSection({ title: "3. 진단" });
{
  const s = content("3. 진단", "진단 방법: 틀린 사진마다 이상 맵의 '최고점'이 어디 있는가", 2);
  img(s, path.join(FIG, "diag_gallery.png"), M, 1.5, 8.3, 5.2, "left");
  const x = 9.2, w = W - M - x;
  const q = [["최고점이 결함 안인데 점수가 낮다", "결함이 작거나 정상과 비슷함 → 크기·해상도·특징"],
    ["최고점이 결함 밖", "결함을 못 봄. 마스크가 지웠거나 다른 곳이 더 튐"],
    ["최고점이 테두리·배경", "드문 정상(방향, 가장자리)이 튐 → 은행 문제"],
    ["사진 전체 밝기·색이 다름", "칸 거리로는 안 보이는 전역 차이"]];
  text(s, "자동으로 붙인 단서", { x, y: 1.5, w, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  q.forEach(([h, b], i) => {
    const y = 1.98 + i * 1.18;
    card(s, x, y, w, 1.05);
    text(s, h, { x: x + 0.18, y: y + 0.08, w: w - 0.36, h: 0.38, fontSize: 13, bold: true, color: C.accent4 });
    text(s, b, { x: x + 0.18, y: y + 0.48, w: w - 0.36, h: 0.55, fontSize: 12 });
  });
  s.addNotes("38개 카테고리의 오탐과 미탐을 모두 열어 보고, 이상 맵의 최고점이 어디 있는지에 따라 네 가지 단서를 자동으로 붙였습니다. 왼쪽은 baseline의 실제 오류 예시입니다. 하늘색 선이 정답 결함, 색이 이상 맵입니다.");
}

// ================================================================ 9. 단서 분포
{
  const s = content("3. 진단", `baseline 오류 ${D.base_err.FN + D.base_err.FP}장을 단서별로 세면`, 2);
  const e = D.base_err;
  s.addChart(pres.charts.BAR, [{ name: "미탐 (불량을 놓침)", labels: ["작은 결함 (<0.5%)", "최고점이 결함 밖", "최고점이 테두리"],
    values: [e.FN_tiny, e.FN_outside, e.FN_border] }], { x: M, y: 1.55, w: 6.0, h: 2.6, barDir: "bar",
    chartColors: [HEX.accent4], showValue: true, dataLabelPosition: "outEnd", ...chartText, showTitle: true,
    title: `미탐 ${e.FN}장 (불량 ${e.n_bad}장 중)`, titleFontSize: 13, titleColor: HEX.dk1, showLegend: false, objectName: nm("chart") });
  s.addChart(pres.charts.BAR, [{ name: "오탐", labels: ["최고점이 테두리", "밝기 이탈 |z|>2", "단서 없음 (드문 정상)"],
    values: [e.FP_border, e.FP_bright, e.FP_none] }], { x: M, y: 4.25, w: 6.0, h: 2.5, barDir: "bar",
    chartColors: [HEX.accent5], showValue: true, dataLabelPosition: "outEnd", ...chartText, showTitle: true,
    title: `오탐 ${e.FP}장 (정상 ${e.n_good}장 중)`, titleFontSize: 13, titleColor: HEX.dk1, showLegend: false, objectName: nm("chart") });
  const data = [{ name: "미탐", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => e.FN_by_dom[d]) },
    { name: "오탐", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => e.FP_by_dom[d]) }];
  s.addChart(pres.charts.BAR, data, { x: 6.9, y: 1.55, w: 5.8, h: 3.4, barDir: "col", barGrouping: "stacked",
    chartColors: [HEX.accent4, HEX.accent5], ...chartText, showLegend: true, legendPos: "t", showValue: true,
    dataLabelPosition: "ctr", dataLabelColor: "FFFFFF", showTitle: true, title: "도메인별 오류 수", titleFontSize: 13,
    titleColor: HEX.dk1, objectName: nm("chart") });
  card(s, 6.9, 5.15, 5.8, 1.55);
  text(s, `최고점이 결함 안에 있던 불량: ${pct(e.peak_in)}\n→ 절반 가까이는 '어디가 이상한지'부터 틀림. 점수 조정보다 맵을 고치는 게 먼저.`,
    { x: 7.1, y: 5.25, w: 5.4, h: 1.4, fontSize: 14, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("baseline의 오류를 단서별로 세었습니다. 한 사진에 단서가 여러 개 붙을 수 있습니다. 미탐은 최고점이 결함 밖에 있는 경우가 가장 많았습니다. 즉 모델이 결함 위치부터 못 찾고 있었습니다. 그래서 임계값을 만지기 전에 이상 맵 자체를 고치는 것을 우선했습니다.");
}

// ================================================================ 10. 원인 지도
{
  const s = content("3. 진단", "증상 → 원인 7가지: 이후 모든 실험은 이 표의 한 줄을 검증하는 것", 2);
  const rows = [
    ["1", "어두운 결함이 맵에서 구멍", "전경 마스크가 결함 칸을 배경으로 지움", "fg_thr", "elec_04·05, groc_03"],
    ["2", "테두리·드문 방향의 정상이 튐", "은행에 드문 정상이 적고 밀도 차이 무시", "coreset · border · density · view_k", "mech 전체, med_07·08·09, elec_04"],
    ["3", "넓은·전체 변형을 놓침", "칸 하나는 국소만 봄", "glob · glob_r18 · top", "agri_02·03, groc_01·02, med_04"],
    ["4", "색만 다른 결함을 놓침", "특징이 질감 위주, 색 정보 약함", "color · color_k", "agri, groc, med_02"],
    ["5", "아주 작은·얇은 결함 미탐", "32×32 칸보다 결함이 작음", "hires · top", "groc_02, med_01"],
    ["6", "최고점이 엉뚱한 곳", "ResNet18 특징이 정상 변이와 결함을 못 가름", "DINOv2 백본", "elec·med 13개, 팀원 25개 중 다수"],
    ["7", "AUROC 는 좋은데 F1 낮음", "임계값이 정상 꼬리에 맞춰짐", "q 규칙 / 카테고리 최적", "groc_02 등 6개"],
  ];
  const xs = [M, M + 0.55, M + 3.55, M + 7.0, M + 9.65], ws = [0.45, 2.9, 3.35, 2.55, 2.5];
  ["", "증상", "원인 가설", "손잡이", "주로 해당"].forEach((h, i) =>
    text(s, h, { x: xs[i], y: 1.5, w: ws[i], h: 0.35, fontSize: 12, bold: true, color: C.accent3 }));
  rows.forEach((r, k) => {
    const y = 1.9 + k * 0.7;
    if (k % 2 === 0) s.addShape(pres.shapes.RECTANGLE, { x: M - 0.05, y: y - 0.05, w: W - 2 * M + 0.1, h: 0.66,
      fill: { color: C.background2 }, line: { color: C.background2, width: 0 }, objectName: nm("band") });
    dot(s, xs[0], y + 0.06, r[0], C.accent2, 0.42, 13);
    text(s, r[1], { x: xs[1], y, w: ws[1], h: 0.56, fontSize: 12.5, bold: true, valign: "middle", color: C.accent4 });
    text(s, r[2], { x: xs[2], y, w: ws[2], h: 0.56, fontSize: 12, valign: "middle" });
    text(s, r[3], { x: xs[3], y, w: ws[3], h: 0.56, fontSize: 12, bold: true, valign: "middle", color: C.accent1 });
    text(s, r[4], { x: xs[4], y, w: ws[4], h: 0.56, fontSize: 11, valign: "middle", color: C.text1 });
  });
  s.addNotes("진단 결과를 증상에서 원인으로 묶은 표입니다. 카테고리 이름이 아니라 원인으로 묶었기 때문에, 예를 들어 전자부품에서 찾은 처방을 식료품에도 시험할 수 있었습니다. 이제 한 줄씩, 고치기 전과 후를 그림으로 보여드리겠습니다.");
}

// ================================================================ 11~17 원인별
pres.addSection({ title: "4. 원인별 해결" });

const CS = Object.fromEntries((D.cause_stats || []).map((r) => [r.key, r]));
// q 규칙은 오탐률을 고정(정상의 8%)하므로 같은 오탐률에서 미탐 수 변화로 비교
const csTxt = (k) => (CS[k] ? `val 미탐 ${CS[k].FN_before}→${CS[k].FN_after} / 불량 ${CS[k].n_bad} (같은 오탐률)` : "");

causeSlide(1, "원인 1 · 전경 마스크가 어두운 결함을 지웠다", path.join(FIG, "cause_fg.png"),
  `elec_04 · 전 fg_thr 20 / 후 12 · 색 = 맵÷임계값 · ${csTxt("fg")}`,
  [["증상", "어두운 인쇄 불량·파편 안쪽이 이상 맵에서 0 (구멍)"],
   ["원인", "밝기 20 미만 칸을 배경으로 보고 점수를 0 으로 둠. 어두운 결함 = 배경 취급"],
   ["해결", "전경 문턱 fg_thr 20 → 12 (반대로 groc_03 은 배경 반사 때문에 40)"],
   ["판단", "문턱을 없애면(None) 배경 잡음이 튀어 더 나빠짐 → '없애기'가 아니라 '낮추기'"]],
  "elec_04  0.615 → 0.912", "fg_thr 에 density·view_k (원인 2) 를 더한 최종. 마스크 확인 그림으로 원인 먼저 확정",
  "첫 번째 원인입니다. 전자부품 elec_04에서 어두운 인쇄 불량이 이상 맵에서 구멍처럼 0으로 나왔습니다. 확인해 보니 전경 마스크가 밝기 20 미만 칸을 배경으로 지우고 있었습니다. 문턱을 12로 낮추자 결함 칸에 점수가 생겼습니다. 문턱을 아예 없애는 것도 시험했는데, 배경 잡음이 튀어서 더 나빠졌습니다.");

causeSlide(2, "원인 2 · 드문 정상(테두리·방향)이 오탐이 됐다", path.join(FIG, "cause_rare.png"),
  `mech_04 정상 사진 · 후: + coreset·border·density · ${csTxt("rare")}`,
  [["증상", "정상인데 테두리, 드문 방향의 칸에서 최고점"],
   ["원인", "무작위 2만 칸 은행에 드문 정상이 거의 없고, 밀도 차이를 무시"],
   ["해결", "coreset (고르게 뽑기) · border (테두리 1칸 무시) · density (드문 곳은 거리 할인) · view_k (방향 보기)"],
   ["판단", "넷 다 '정상을 더 잘 대표하기'라는 같은 원인의 처방 → 묶어서 기계 11개에 공통 적용"]],
  "density: 0.865 → 0.904", "13개 카테고리 평균 (F1 은 떨어진 곳 없음). coreset AUROC 13/13 상승, border F1 5개↑ 0개↓",
  "두 번째는 정상인데 튀는 경우입니다. 최고점이 테두리나 드문 방향의 칸에 있었습니다. 원인은 은행이 정상을 고르게 대표하지 못하는 것이었습니다. 그래서 은행을 고르게 뽑는 coreset, 테두리 무시, 밀도 보정을 같은 원인의 처방으로 묶었고, 기계 부품 전체에 공통 설정으로 썼습니다.");

causeSlide(3, "원인 3 · 넓은·전체 변형은 칸 하나로는 안 보인다", path.join(FIG, "cause_glob2.png"),
  `agri_03 불량 (결함 = 물체 전체) · 후: + glob · ${csTxt("glob2")}`,
  [["증상", "모양 전체가 휘거나 넓게 변색된 불량의 점수가 낮음"],
   ["원인", "칸마다 '비슷한 정상 칸'이 어딘가 있어 국소 거리는 작음"],
   ["해결", "사진 전체 특징 거리(glob)를 점수에 더함, 넓은 결함은 top 비율도 키움"],
   ["판단", "glob 은 coreset 과 함께 쓰면 효과가 겹쳐 사라짐 → 넓은 결함 카테고리에만"]],
  `agri_03 미탐 ${CS.glob2 ? CS.glob2.FN_before : "?"} → ${CS.glob2 ? CS.glob2.FN_after : "?"}`, "glob 하나만 켰을 때 (val). med_04 도 glob=3 으로 AUROC 0.956 → 0.979",
  "세 번째는 넓은 결함입니다. 사진 전체가 휘거나 넓게 변색되면, 칸 하나하나는 어딘가에 비슷한 정상 칸이 있어서 거리가 작게 나옵니다. 그래서 사진 전체 특징의 거리를 더했습니다. 다만 coreset과 같이 쓰면 효과가 사라져서 넓은 결함이 많은 카테고리에만 썼습니다.");

causeSlide(4, "원인 4 · 색만 다른 결함은 질감 특징이 못 본다", path.join(FIG, "cause_color.png"),
  `agri_01 불량 · 전 DINOv2 / 후 + color·color_k · ${csTxt("color")}`,
  [["증상", "반점·열 손상처럼 모양은 같고 색만 다른 불량을 놓침"],
   ["원인", "사전학습 특징은 질감·모양 위주. 색 차이가 거리에 거의 안 드러남"],
   ["해결", "칸 평균 색 거리를 더함 (color), 색이 가까운 정상 k개와 비교 (color_k)"],
   ["판단", "색이 원래 다양한 agri_02·04 에선 단순 색 거리가 해로움 → color_k 로 '비슷한 색끼리'만 비교"]],
  "spot 0.875 → 0.973", "agri_01 반점(spot) 종류의 AUROC. agri_02 열 손상 0.86 → 1.00",
  "네 번째는 색입니다. 농산물의 반점이나 열 손상은 모양은 정상과 같고 색만 다릅니다. 사전학습 특징은 질감 위주라 이걸 잘 못 봅니다. 그래서 칸의 평균 색 거리를 더했습니다. 그런데 색이 원래 다양한 카테고리에서는 오히려 나빠져서, 색이 비슷한 정상끼리만 비교하는 color_k로 고쳤습니다.");

{
  const s = content("4. 원인별 해결", "원인 5 · 칸보다 작은 결함: 크기별로 보면 한계가 분명하다", 3);
  const z = D.size;
  s.addChart(pres.charts.BAR, [{ name: "baseline", labels: z.labels, values: z.base }, { name: "현재", labels: z.labels, values: z.cur }],
    { x: M, y: 1.5, w: 7.3, h: 5.1, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1],
      valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, valAxisLabelFormatCode: "0%", showValue: true,
      dataLabelFormatCode: "0%", dataLabelPosition: "outEnd", ...chartText, showLegend: true, legendPos: "t",
      showTitle: true, title: "결함 면적별 미탐률 (38개 전체 불량)", titleFontSize: 13, titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.3, w = W - M - x;
  const rows = [["증상", "면적 0.5% 미만 결함은 맵에서 1~2칸, 상위 1% 평균에 묻힘", C.accent4],
    ["해결", "hires (2배 확대 입력), top 비율 조정", C.accent1],
    ["효과", "groc_02 미탐 24 → 18장 (hires)\nmed_01 F1 0.871 → 0.919 (top 0.03)", C.text2],
    ["판단", `큰 결함은 ${pct(z.base[4])} → ${pct(z.cur[4])} 로 줄었지만 0.5% 미만은 ${pct(z.base[0])} → ${pct(z.cur[0])} 그대로 → 칸 방식의 해상도 한계, 남은 미탐의 주원인으로 인정`, C.accent5]];
  let y = 1.55;
  rows.forEach(([k, v, col]) => {
    text(s, k, { x, y, w: 0.8, h: 0.34, fontSize: 13, bold: true, color: col });
    text(s, v, { x: x + 0.85, y, w: w - 0.85, h: 0.95, fontSize: 14 });
    y += 1.2;
  });
  text(s, `막대 아래 불량 장수: ${z.n.join(" / ")}`, { x: M, y: 6.65, w: 7.3, h: 0.3, fontSize: 10, color: C.accent3, align: "center" });
  s.addNotes("다섯 번째는 작은 결함입니다. 결함 면적별로 미탐률을 나누면 경향이 분명합니다. 작은 결함은 맵에서 한두 칸이라 상위 1% 평균에 묻힙니다. 해상도를 두 배로 키우거나 top 비율을 조정해서 줄였지만, 작은 결함은 여전히 가장 많이 놓칩니다. 이것은 남은 한계로 인정했습니다.");
}

causeSlide(6, "원인 6 · 특징 자체가 정상 변이와 결함을 못 가른다", path.join(FIG, "cause_bb.png"),
  `elec_11 불량 · 전 ResNet18 / 후 DINOv2 · ${csTxt("bb")}`,
  [["증상", "옵션을 바꿔도 최고점이 결함 밖 → 특징 문제로 판단"],
   ["원인", "ImageNet 분류용 ResNet18 은 '정상끼리의 차이'와 '결함'을 비슷하게 표현"],
   ["해결", "자기지도 DINOv2 ViT-S/14 의 8번(질감)+12번(의미) 블록을 이어 768차원"],
   ["판단", "단일 옵션 중 효과가 가장 큼. 단, agri·groc 에선 오히려 떨어진 곳도 있어 카테고리별 채택"]],
  "13개: 0.84 → 0.91", "elec·med 13개 평균 최종 점수. 팀원 25개 중 10개도 교체 시 +0.007 (38개 평균)",
  "여섯 번째가 가장 큰 효과였습니다. 옵션을 아무리 바꿔도 최고점이 결함 밖에 있는 카테고리가 있었고, 이건 특징 자체의 문제라고 판단했습니다. DINOv2의 8번과 12번 블록을 이어 쓰자 13개 평균이 0.84에서 0.91로 올랐습니다. 다만 농산물과 식료품에서는 떨어진 곳도 있어서 카테고리별로 채택했습니다.");

{
  const s = content("4. 원인별 해결", "원인 7 · 임계값: 전체로는 이득 0, 근거 있는 6개만 바꿨다", 3);
  const t = D.thr;
  const n = 14;
  const labels = t.cats.slice(0, n), dv = t.d.slice(0, n), wv = t.w.slice(0, n);
  s.addChart(pres.charts.BAR, [{ name: "F1 차이 (카테고리 최적 − 공통 q)", labels, values: dv }],
    { x: M - 0.1, y: 1.5, w: 6.6, h: 5.1, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelFormatCode: "+0.000;-0.000",
      dataLabelPosition: "outEnd", ...chartText, catAxisLabelFontSize: 10, valAxisLabelFormatCode: "0.00", catAxisOrientation: "maxMin",
      showLegend: false, showTitle: true, title: "fold 밖 F1 차이, 50번 평균 (상위 14개)", titleFontSize: 13, titleColor: HEX.dk1,
      objectName: nm("chart") });
  const x = 8.5, w = W - M - x;
  card(s, x, 1.55, w, 1.5);
  text(s, `38개 전체: ${f3(t.cat)} vs ${f3(t.q)}`, { x: x + 0.2, y: 1.65, w: w - 0.4, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  text(s, `카테고리 최적이 이긴 비율 ${pct(t.win)} → 전체 교체는 과적합`, { x: x + 0.2, y: 2.2, w: w - 0.4, h: 0.75, fontSize: 13 });
  const six = t.cats.filter((c, i) => t.d[i] >= 0.01 && t.w[i] >= 0.9);
  card(s, x, 3.2, w, 1.75, C.background1, HEX.accent1);
  text(s, `채택 기준 통과 ${six.length}개`, { x: x + 0.2, y: 3.3, w: w - 0.4, h: 0.45, fontSize: 18, bold: true, color: C.accent1 });
  text(s, six.join(", ") + "\n(+0.01 이상, 50번 중 90% 이상 승)", { x: x + 0.2, y: 3.78, w: w - 0.4, h: 1.1, fontSize: 13 });
  card(s, x, 5.1, w, 1.55);
  text(s, "판단: test 점수를 보고 임계값을 정하는 방식은 채점 순서상 불가능 → val 만으로 정하고, 바꿀 때는 근거를 숫자로 남김",
    { x: x + 0.2, y: 5.2, w: w - 0.4, h: 1.35, fontSize: 13, color: C.text1 });
  s.addNotes("마지막 원인은 임계값입니다. 카테고리마다 F1이 최대가 되는 임계값을 쓰면 좋아 보이지만, fold 배정을 50번 바꿔 재면 전체 평균은 공통 규칙과 같았습니다. 과적합입니다. 그래서 공통 규칙을 기본으로 두고, 채택 기준을 통과한 6개만 카테고리 최적으로 바꿨습니다. 그래프에서 위쪽 6개가 그것이고, 아래쪽은 이겨도 차이가 작거나 이긴 비율이 낮습니다.");
}

// ---------------- 원인별 기여 (ablation)
if (D.ablate) {
  const s = content("4. 원인별 해결", "원인별 기여: 지금 설정에서 묶음 하나씩 끄면 얼마나 떨어지나", 3);
  const GK = { foreground: "1 전경 마스크", rare_normal: "2 드문 정상", wide_defect: "3 넓은 결함 · top", color: "4 색", backbone: "6 백본" };
  {
    const ks = Object.keys(GK).filter((k) => D.ablate[k]);
    s.addChart(pres.charts.BAR, [{ name: "평균 기여", labels: ks.map((k) => `${GK[k]} (${D.ablate[k].pos}/${D.ablate[k].n}개 ↑)`), values: ks.map((k) => D.ablate[k].mean) }],
      { x: M - 0.1, y: 1.5, w: 6.6, h: 5.1, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelFormatCode: "+0.000;-0.000",
        dataLabelPosition: "outEnd", ...chartText, valAxisLabelFormatCode: "0.00", catAxisOrientation: "maxMin", showLegend: false,
        showTitle: true, title: "켰을 때 − 껐을 때 최종 점수 (쓰는 카테고리 평균)", titleFontSize: 12, titleColor: HEX.dk1,
        objectName: nm("chart") });
    const x = 7.3, w = W - M - x;
    const AD = D.ablate_dom || {};
    const mix = (a, b, t) => [0, 2, 4].map((k) => Math.round(parseInt(a.substr(k, 2), 16) * (1 - t) + parseInt(b.substr(k, 2), 16) * t)
      .toString(16).padStart(2, "0")).join("").toUpperCase();
    const hd = [{ text: "", options: { fill: { color: "FFFFFF" } } }].concat(DOMS.map((d) => ({ text: DOMKO[d],
      options: { bold: true, align: "center", color: HEX.dk1, fill: { color: "FFFFFF" } } })));
    const rowsT = [hd].concat(ks.map((k) => [{ text: GK[k], options: { bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } }]
      .concat(DOMS.map((d) => {
        const v = AD[k] && AD[k][d];
        if (!v) return { text: "–", options: { align: "center", color: HEX.accent3, fill: { color: "F6F8F9" } } };
        const t = Math.max(0, Math.min(1, v[0] / 0.15));
        return { text: (v[0] >= 0 ? "+" : "−") + Math.abs(v[0]).toFixed(3), options: { align: "center", bold: t > 0.5,
          color: t > 0.55 ? "FFFFFF" : HEX.dk1, fill: { color: v[0] < -0.0005 ? "F8DCCB" : mix("EEF3F5", HEX.accent1, t) } } };
      }))));
    s.addTable(rowsT, { x, y: 1.55, w, colW: [1.53].concat(DOMS.map(() => (w - 1.53) / 5)), rowH: 0.42, fontSize: 11,
      fontFace: "+mn-lt", border: { type: "solid", color: "FFFFFF", pt: 2 }, valign: "middle", margin: 0.04, objectName: nm("table") });
    text(s, "도메인별 평균 기여 (– = 그 묶음을 안 씀)", { x, y: 4.15, w, h: 0.3, fontSize: 10, color: C.accent3 });
    const nb = {};
    D.ablate_rows.filter((r) => r.delta < -0.005).forEach((r) => {
      (nb[r.category] = nb[r.category] || []).push(`${GK[r.group].slice(2).split(" ")[0]} −${Math.abs(r.delta).toFixed(3)}`); });
    const negs = Object.entries(nb).map(([c, v]) => `${c} (${v.join(", ")})`);
    card(s, x, 4.6, w, 1.35, C.background2);
    text(s, "처방은 도메인의 성질을 따라간다: 백본·색은 농산물·식료품(자연물의 색·질감), 드문 정상은 기계(방향·테두리)" +
      (negs.length ? `
떨어진 곳: ${negs.join(", ")}` : ""),
      { x: x + 0.15, y: 4.6, w: w - 0.3, h: 1.35, fontSize: 12, bold: true, color: C.text2, valign: "middle" });
    text(s, "±0.005 기준. hires·pad·aug 를 쓰는 agri_03·groc_02 는 캐시로 못 돌려 제외",
      { x, y: 6.1, w, h: 0.5, fontSize: 10, color: C.accent3 });
  }
  s.addNotes("앞의 처방들이 지금도 제 몫을 하는지 확인하려고, 현재 설정에서 원인 묶음을 하나씩 껐을 때 점수가 얼마나 떨어지는지 쟀습니다. 오른쪽 표는 같은 기여를 도메인별로 나눈 것입니다. 백본과 색은 농산물·식료품에서, 드문 정상 처방은 기계에서 가장 컸습니다. 처방의 효과가 도메인의 성질을 그대로 따라간다는 뜻입니다.");
}

// ---------------- baseline -> 현재
{
  const s = content("4. 원인별 해결", `결과: baseline ${f3(D.mean.base.final)} → 현재 ${f3(D.mean.cur.final)}, 약한 도메인이 가장 많이 올랐다`, 3);
  const data = [{ name: "baseline", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => D.dom_mean.base[d].final) },
    { name: "현재", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => D.dom_mean.cur[d].final) }];
  s.addChart(pres.charts.BAR, data, { x: M, y: 1.5, w: 7.4, h: 5.1, barDir: "col", barGrouping: "clustered",
    chartColors: [HEX.accent3, HEX.accent1], valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0",
    showValue: true, dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd", ...chartText, dataLabelFontSize: 9,
    showLegend: true, legendPos: "t", objectName: nm("chart") });
  const x = 8.4, w = W - M - x;
  const b = D.mean.base, c = D.mean.cur;
  [["F1", b.F1, c.F1], ["AUROC", b.AUROC, c.AUROC], ["AUPRO", b.AUPRO, c.AUPRO], ["최종", b.final, c.final]].forEach(([k, v0, v1], i) => {
    const y = 1.6 + i * 0.9;
    card(s, x, y, w, 0.78, i === 3 ? C.text2 : C.background2);
    const col = i === 3 ? C.background1 : C.text1;
    text(s, k, { x: x + 0.2, y, w: 1.0, h: 0.78, fontSize: 15, bold: true, valign: "middle", color: col });
    text(s, `${f3(v0)} → ${f3(v1)}`, { x: x + 1.15, y, w: 1.9, h: 0.78, fontSize: 15, valign: "middle", color: col });
    text(s, sgn(v1 - v0), { x: x + 3.0, y, w: w - 3.2, h: 0.78, fontSize: 17, bold: true, align: "right", valign: "middle",
      color: i === 3 ? C.accent2 : C.accent1 });
  });
  text(s, "F1 이 가장 많이 오름 = 정상·불량의 꼬리 겹침이 줄었다는 뜻. 그래도 농산물·식료품은 여전히 최하위 → 다음 장",
    { x, y: 5.3, w, h: 1.3, fontSize: 13, color: C.text2, bold: true });
  s.addNotes("일곱 가지 처방을 모두 반영한 결과입니다. 세 지표 모두 올랐고 F1이 가장 많이 올랐습니다. 정상과 불량의 꼬리가 덜 겹치게 됐다는 뜻입니다. 다만 농산물과 식료품은 여전히 가장 낮습니다. 이건 다음 장에서 말씀드릴 실패 이야기와 연결됩니다.");
}

// ================================================================ 5. 안 된 것
pres.addSection({ title: "5. 안 된 것" });
{
  const s = content("5. 안 된 것", "시도했지만 안 된 것: 대부분 '원인과 처방이 안 맞았다'", 4);
  const fails = [
    ["데이터 증강 aug", "회전·뒤집기로 정상 다양화", "agri_01 효과 없음, elec 하락", "방향 자체가 정상의 특징인 카테고리가 많음"],
    ["전경 마스크 없애기", "어두운 결함 살리기", "배경 잡음이 오탐", "원인 1 은 '낮추기'로 해결"],
    ["sigma · bank_size", "맵 매끄럽게 / 은행 키우기", "±0.005 이내", "원인이 아닌 곳을 만짐"],
    ["top 더 작게", "작은 결함 잡기", "어디서도 안 오름", "잡음 칸 하나가 점수를 좌우"],
    ["DINOv2-base (큰 모델)", "더 좋은 특징", "3개 중 2개 하락", "크기보다 층 선택이 중요"],
    ["3×3 이웃 평균", "칸 잡음 줄이기", "mech_10·med_08 무효", "작은 결함까지 흐려짐"],
    ["평균 색만 쓰는 방식", "색 결함 전용", "groc_01 0.725 / 0.668", "색만으로는 모양 결함을 놓침"],
    ["agri·groc 백본 교체", "원인 6 을 확장", "groc_02 0.755 → 0.690", "정상끼리 차이가 이미 큼 (다음 장)"],
  ];
  const cw = 2.92, ch = 2.45, gx = 0.17, gy = 0.2;
  fails.forEach(([h, want, got, why], i) => {
    const x = M + (i % 4) * (cw + gx), y = 1.5 + Math.floor(i / 4) * (ch + gy);
    card(s, x, y, cw, ch);
    text(s, h, { x: x + 0.18, y: y + 0.12, w: cw - 0.36, h: 0.4, fontSize: 14, bold: true, color: C.text2 });
    text(s, [{ text: "기대 ", options: { bold: true, color: C.accent3 } }, { text: want }], { x: x + 0.18, y: y + 0.6, w: cw - 0.36, h: 0.5, fontSize: 11.5 });
    text(s, [{ text: "결과 ", options: { bold: true, color: C.accent4 } }, { text: got }], { x: x + 0.18, y: y + 1.1, w: cw - 0.36, h: 0.5, fontSize: 11.5 });
    text(s, [{ text: "이유 ", options: { bold: true, color: C.accent1 } }, { text: why }], { x: x + 0.18, y: y + 1.6, w: cw - 0.36, h: 0.75, fontSize: 11.5 });
  });
  s.addNotes("시도했지만 채택하지 않은 것들입니다. 공통점은 원인을 확인하기 전에 일반적으로 좋다는 기법을 넣었다는 것입니다. 예를 들어 데이터 증강은 방향 자체가 정상의 특징인 카테고리에서 오히려 해로웠습니다. 실패도 원인과 함께 기록해 두니 같은 실수를 반복하지 않았습니다.");
}
{
  const s = content("5. 안 된 것", "가장 큰 벽: agri·groc 는 '불량'과 '이상한 정상'의 거리가 같다", 4);
  img(s, path.join(FIG, "nearest_groc02.png"), M, 1.5, 7.3, 4.4, "left");
  text(s, "groc_02 · 노란 칸 = 맵 최고점, 오른쪽 = train 전체에서 가장 가까운 정상 칸", { x: M, y: 5.95, w: 7.3, h: 0.3, fontSize: 10, color: C.accent3 });
  const ratio = [["기계", 5.5, 3.6], ["의료", 3.8, 2.3], ["전자", 2.5, 1.9], ["농산물", 1.7, 1.4], ["식료품", 1.7, 1.8]];
  s.addChart(pres.charts.BAR, [{ name: "불량", labels: ratio.map((r) => r[0]), values: ratio.map((r) => r[1]) },
    { name: "오탐 정상", labels: ratio.map((r) => r[0]), values: ratio.map((r) => r[2]) }],
    { x: 8.15, y: 1.45, w: W - M - 8.15, h: 3.6, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent4, HEX.accent5],
      showValue: true, dataLabelFormatCode: "0.0", dataLabelPosition: "outEnd", ...chartText, showLegend: true, legendPos: "t",
      showTitle: true, title: "최고점 칸 ↔ 최근접 정상 칸 거리 (정상 평균의 배수, 중앙값)", titleFontSize: 11, titleColor: HEX.dk1,
      objectName: nm("chart") });
  card(s, 8.15, 5.2, W - M - 8.15, 1.5);
  text(s, "판단: 칸 거리 방식의 구조적 한계. 옵션으로 더 짜내기보다 한계로 인정하고, 남은 시간은 검증에 씀",
    { x: 8.35, y: 5.3, w: W - M - 8.55, h: 1.3, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("가장 큰 벽은 농산물과 식료품이었습니다. 위쪽 불량은 벌레 구멍인데, train 정상 중에도 비슷한 구멍이 있는 사진이 있습니다. 아래는 정상인데 배경의 조각 때문에 오탐이 된 사진입니다. 오른쪽 그래프처럼 기계 부품은 불량이 정상보다 훨씬 멀지만, 농산물과 식료품은 불량과 이상한 정상의 거리가 거의 같습니다. 그래서 이건 방식의 한계로 인정했습니다.");
}

// ================================================================ 6. 검증
pres.addSection({ title: "6. 해석·검증" });
// ---------- 해석 1: 단서별 오류 수 전/후
{
  const s = content("6. 해석·검증", "해석 1 · 무엇이 고쳐졌고 무엇이 남았나: 오류 단서 전/후", 5);
  const b = D.base_err, c = D.cur_err;
  const cues = [["미탐 전체", b.FN, c.FN], ["미탐 · 최고점이 결함 밖", b.FN_outside, c.FN_outside], ["미탐 · 최고점이 테두리", b.FN_border, c.FN_border],
    ["미탐 · 작은 결함 <0.5%", b.FN_tiny, c.FN_tiny], ["오탐 · 최고점이 테두리", b.FP_border, c.FP_border], ["오탐 · 밝기 이탈", b.FP_bright, c.FP_bright]];
  s.addChart(pres.charts.BAR, [{ name: "baseline", labels: cues.map((r) => r[0]), values: cues.map((r) => r[1]) },
    { name: "현재", labels: cues.map((r) => r[0]), values: cues.map((r) => r[2]) }],
    { x: M - 0.1, y: 1.5, w: 7.0, h: 5.15, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1],
      catAxisOrientation: "maxMin", showValue: true, valAxisHidden: true, valGridLine: { style: "none" }, dataLabelPosition: "outEnd", ...chartText, catAxisLabelFontSize: 11,
      showLegend: true, legendPos: "t", showTitle: true, titleFontSize: 12, titleColor: HEX.dk1,
      title: `오류 장수 (val ${(D.base_err.n_bad + D.base_err.n_good).toLocaleString("en-US")}장 · 오탐 수는 규칙상 비슷 ${b.FP} → ${c.FP})`, objectName: nm("chart") });
  const x = 7.55, w = W - M - x;
  const rows = [
    ["고쳐짐", `결함 밖 최고점 미탐 ${b.FN_outside} → ${c.FN_outside}, 테두리 ${b.FN_border} → ${c.FN_border}`, "원인 1·2·3·6 의 처방이 겨눈 곳", C.accent1],
    ["덜 고쳐짐", `작은 결함 미탐 ${b.FN_tiny} → ${c.FN_tiny}`, `남은 미탐 중 비중 ${pct(b.FN_tiny / b.FN)} → ${pct(c.FN_tiny / c.FN)}: 원인 5 (칸 크기) 한계`, C.accent2],
    ["오히려 늘어남", `밝기 이탈 오탐 ${b.FP_bright} → ${c.FP_bright}`, "식료품 4 → 10, 농산물 3 → 5: 다른 오탐이 빠지자 '이상한 정상'이 드러남", C.accent4]];
  rows.forEach(([h, v, d], i) => {
    const y = 1.55 + i * 1.5;
    card(s, x, y, w, 1.35);
    s.addShape(pres.shapes.RECTANGLE, { x, y: y + 0.15, w: 0.07, h: 1.05, fill: { color: rows[i][3] }, line: { color: rows[i][3], width: 0 }, objectName: nm("mark") });
    text(s, h, { x: x + 0.25, y: y + 0.1, w: w - 0.4, h: 0.35, fontSize: 13, bold: true, color: rows[i][3] });
    text(s, v, { x: x + 0.25, y: y + 0.45, w: w - 0.4, h: 0.35, fontSize: 13, bold: true });
    text(s, d, { x: x + 0.25, y: y + 0.8, w: w - 0.4, h: 0.5, fontSize: 11, color: C.text2 });
  });
  text(s, "→ 남은 오류는 '작은 결함'과 'agri·groc 의 이상한 정상' 두 가지로 좁혀졌다", { x, y: 6.1, w, h: 0.6, fontSize: 13, bold: true, color: C.text2 });
  s.addNotes("진단에서 쓴 단서를 지금 모델에 그대로 다시 적용했습니다. 오탐 수는 규칙상 거의 같으니 미탐 쪽 변화를 보시면 됩니다. 최고점이 결함 밖에 있던 미탐과 테두리 미탐은 거의 사라졌습니다. 반면 작은 결함 미탐은 덜 줄어서, 남은 미탐에서 차지하는 비중은 오히려 커졌습니다. 밝기가 튀는 정상의 오탐은 늘었는데, 대부분 식료품과 농산물입니다. 다른 오탐이 빠지면서 이상하게 생긴 정상이 남은 오탐 자리를 채운 것으로 봅니다.");
}
// ---------- 해석 2: 결함 유형별 미탐률
{
  const s = content("6. 해석·검증", "해석 2 · 결함 유형별: 남은 미탐은 '가늘고 작은' 결함에 몰린다", 5);
  const T = D.dtype;
  s.addChart(pres.charts.BAR, [{ name: "baseline", labels: T.labels.map((l, i) => `${l} (${T.n[i]})`), values: T.base },
    { name: "현재", labels: T.labels.map((l, i) => `${l} (${T.n[i]})`), values: T.cur }],
    { x: M - 0.1, y: 1.5, w: 7.05, h: 5.2, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1], valAxisHidden: true, valGridLine: { style: "none" },
      catAxisOrientation: "maxMin", showValue: true, dataLabelFormatCode: "0%", dataLabelPosition: "outEnd", ...chartText,
      catAxisLabelFontSize: 11, dataLabelFontSize: 9, valAxisLabelFormatCode: "0%", valAxisMaxVal: 0.6, showLegend: true, legendPos: "t",
      showTitle: true, title: "결함 유형별 미탐률 (val 15장 이상, 괄호 = 장수, fold밖 공통 규칙)", titleFontSize: 12, titleColor: HEX.dk1,
      objectName: nm("chart") });
  const k = (l) => T.labels.indexOf(l);
  const r = (l) => `${pct(T.base[k(l)])} → ${pct(T.cur[k(l)])}`;
  const x = 7.65, w = W - M - x;
  const cards = [
    ["가장 많이 좋아짐", `protrusion ${r("protrusion")} · crack ${r("crack")}`, "튀어나옴·갈라짐 = 모양이 바뀌는 결함 → 넓은 결함·백본 처방이 겨눈 곳", C.accent1],
    ["아직 가장 어려움", `spot ${r("spot")} · scratch ${r("scratch")}`, `scratch 는 남은 미탐 수도 가장 많음 (${T.missed[k("scratch")]}장). 면적 중앙값 1.3% 로 전체 불량(2.5%)의 절반`, C.accent4]];
  cards.forEach(([h, v, d, col], i) => {
    const y = 1.55 + i * 2.05;
    card(s, x, y, w, 1.85);
    text(s, h, { x: x + 0.25, y: y + 0.12, w: w - 0.5, h: 0.35, fontSize: 13, bold: true, color: col });
    text(s, v, { x: x + 0.25, y: y + 0.5, w: w - 0.5, h: 0.45, fontSize: 15, bold: true });
    text(s, d, { x: x + 0.25, y: y + 1.0, w: w - 0.5, h: 0.8, fontSize: 11.5, color: C.text2 });
  });
  text(s, "→ 결함 '종류'보다 '굵기·크기'가 미탐을 가른다. 다음 해법은 새 특징이 아니라 해상도 (원인 5)",
    { x, y: 5.75, w, h: 0.95, fontSize: 13, bold: true, color: C.text2 });
  s.addNotes("같은 미탐을 결함 유형별로 나눠 봤습니다. 튀어나옴과 갈라짐처럼 모양이 바뀌는 결함은 크게 좋아졌습니다. 반면 반점과 긁힘은 아직 가장 많이 놓칩니다. 특히 긁힘은 남은 미탐 수가 가장 많은데, 면적이 전체 불량의 절반 정도로 가늡니다. 그래서 남은 문제는 결함의 종류보다 굵기와 크기의 문제라고 판단했고, 다음 해법은 새로운 특징보다 해상도라고 봅니다.");
}
// ---------- 해석 3: 점수 분포와 F1 분해
{
  const s = content("6. 해석·검증", "해석 3 · AUROC 가 높아도 F1 이 낮은 이유: 임계값 근처의 꼬리", 5);
  const H = D.hist;
  const names = Object.keys(H.cats);
  const cw = (W - 2 * M - 0.3) / 3;
  names.forEach((c, i) => {
    const h = H.cats[c];
    s.addChart(pres.charts.BAR, [{ name: "정상", labels: H.labels, values: h.good }, { name: "불량", labels: H.labels, values: h.bad }],
      { x: M + i * (cw + 0.15), y: 1.5, w: cw, h: 3.0, barDir: "col", barGrouping: "clustered", barGapWidthPct: 40,
        chartColors: [HEX.accent3, HEX.accent4], ...chartText, catAxisLabelFontSize: 8, valAxisLabelFontSize: 8,
        valAxisLabelFormatCode: "0%", valAxisMaxVal: 1, valAxisMajorUnit: 0.25, showLegend: false,
        showTitle: true, titleFontSize: 10, titleColor: HEX.dk1,
        title: `${c}   AUROC ${f3(h.AUROC)} · F1 ${f3(h.F1)} · 미탐 ${pct(h.miss)}`, objectName: nm("chart") });
  });
  text(s, `회색 = 정상, 주황 = 불량. 가로축 = 점수 / 임계값 (정상 점수의 ${Math.round(H.q * 100)}% 분위), 1.0 왼쪽 = 정상 판정. 세로축 = 그 집단 안의 비율`,
    { x: M, y: 4.55, w: W - 2 * M, h: 0.3, fontSize: 10, color: C.accent3 });
  const F = D.f1dec;
  s.addChart(pres.charts.BAR, [{ name: "F1", labels: ["38개 평균"], values: [F.f1] }, { name: "규칙의 고정 오탐 비용", labels: ["38개 평균"], values: [F.rule] },
    { name: "미탐 비용", labels: ["38개 평균"], values: [F.miss] }],
    { x: M - 0.1, y: 4.95, w: 7.0, h: 1.75, barDir: "bar", barGrouping: "stacked", chartColors: [HEX.accent1, HEX.accent3, HEX.accent4],
      showValue: true, dataLabelFormatCode: "0.000", dataLabelPosition: "ctr", ...chartText, dataLabelColor: "FFFFFF", valAxisMaxVal: 1,
      valAxisHidden: true, catAxisHidden: true, showLegend: true, legendPos: "t", legendFontSize: 10, objectName: nm("chart") });
  card(s, 7.3, 4.95, W - M - 7.3, 1.75);
  text(s, `F1 이 1 에서 모자란 ${f3(F.rule + F.miss)} 중 ${f3(F.rule)} 는 다 맞혀도 남는 오탐(정상의 약 8%) 비용, ${f3(F.miss)} 가 미탐. ` +
    "AUROC 는 순서만 보지만 F1 은 임계값 근처의 꼬리를 본다 → groc_02 는 불량의 절반이 0.8–1.0 에 걸림",
    { x: 7.5, y: 5.0, w: W - M - 7.7, h: 1.65, fontSize: 12, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("왜 AUROC가 높아도 F1이 낮은지 점수 분포로 보겠습니다. 세 그래프는 점수를 임계값으로 나눈 값의 분포입니다. med_02는 정상과 불량이 완전히 갈라져 있습니다. elec_11과 groc_02는 순서로는 대체로 맞지만 불량 상당수가 임계값 바로 아래인 0.8에서 1 사이에 걸려 있어서 미탐이 됩니다. 아래 막대는 F1 손실을 나눈 것입니다. 정상의 약 8%를 오탐으로 받아들이는 규칙 때문에 다 맞혀도 남는 비용이 절반, 나머지 절반이 미탐입니다. 그래서 F1을 더 올리려면 임계값 근처의 꼬리를 줄여야 합니다.");
}
// ---------- 해석 4: AUPRO 와 결함 크기
{
  const s = content("6. 해석·검증", "해석 4 · AUPRO 가 낮은 이유: 넓은 결함을 일부만 칠한다", 5);
  img(s, path.join(FIG, "interp_wide.png"), M, 1.5, 5.6, 5.2, "left");
  const A = D.aupro_area;
  const x = 6.5, w = W - M - x;
  s.addChart(pres.charts.BAR, [{ name: "AUPRO", labels: A.labels.map((l, i) => `${l} (${A.n[i]}개)`), values: A.aupro }],
    { x, y: 1.45, w: w * 0.55, h: 3.1, barDir: "col", chartColors: [HEX.accent5], showValue: true, dataLabelFormatCode: "0.000",
      dataLabelPosition: "outEnd", ...chartText, catAxisLabelFontSize: 10, valAxisMinVal: 0.7, valAxisMaxVal: 1, valAxisMajorUnit: 0.1,
      valAxisLabelFormatCode: "0.0", showLegend: false, showTitle: true, title: "결함 면적별 평균 AUPRO",
      titleFontSize: 10, titleColor: HEX.dk1, objectName: nm("chart") });
  const x2 = x + w * 0.58, w2 = w - w * 0.58;
  [[`ρ = ${A.rho_area.toFixed(2)}`, "AUPRO ↔ 결함 면적"], [`ρ = ${A.rho_peak.toFixed(2)}`, "AUPRO ↔ 최고점이 결함 안"]].forEach(([b, l], i) => {
    const y = 1.6 + i * 1.5;
    card(s, x2, y, w2, 1.3);
    text(s, b, { x: x2 + 0.15, y: y + 0.1, w: w2 - 0.3, h: 0.6, fontSize: 22, bold: true, color: i === 0 ? C.accent4 : C.accent3, valign: "middle" });
    text(s, l, { x: x2 + 0.15, y: y + 0.75, w: w2 - 0.3, h: 0.45, fontSize: 11 });
  });
  const wd = (D.wide || [])[0] || {};
  const lo = A.low[0];
  card(s, x, 4.75, w, 1.95);
  text(s, `${lo.category}: AUROC ${f3(lo.AUROC)} 인데 AUPRO ${f3(lo.AUPRO)}. 결함 면적 중앙값 ${lo.area}% (캡슐 전체가 'double cap').\n` +
    `맵이 결함 안을 덮은 비율: 넓은 결함(≥20%) ${pct(wd.cover_big)}, 작은 결함(<5%) ${pct(wd.cover_small)}.\n` +
    "→ 판정·위치는 맞고, 칠한 면적만 좁다. 단, med_04 는 넓은 결함도 99% 덮음 → 같은 이유가 아님",
    { x: x + 0.2, y: 4.8, w: w - 0.4, h: 1.85, fontSize: 11.5, color: C.text2, valign: "middle" });
  s.addNotes("AUPRO가 낮은 카테고리를 보면 모델이 엉뚱한 곳을 봐서일 것 같지만, 그렇지 않았습니다. 카테고리별 AUPRO는 결함 면적과 강하게 반대로 움직이고, 최고점이 결함 안에 있는지와는 거의 관계가 없습니다. med_08이 대표적입니다. AUROC는 1인데 AUPRO는 0.78입니다. 결함이 캡슐 전체라서, 맵은 이음매처럼 가장 이상한 부분만 칠하고 결함의 3분의 1 정도만 덮습니다. 판정과 위치는 맞고 칠한 면적만 좁은 것입니다. 다만 med_04는 넓은 결함도 거의 다 덮어서, 이 설명이 모든 카테고리에 맞지는 않습니다.");
}
{
  const s = content("6. 해석·검증", "검증 1 · 점수를 올린 곳이 결함 위인가: 맵 최고점이 결함 안", 5);
  const p = D.peak_in;
  s.addChart(pres.charts.BAR, [{ name: "baseline", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => p.base[d]) },
    { name: "현재", labels: DOMS.map((d) => DOMKO[d]), values: DOMS.map((d) => p.cur[d]) }],
    { x: M, y: 1.5, w: 7.4, h: 5.1, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1],
      valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, valAxisLabelFormatCode: "0%", showValue: true,
      dataLabelFormatCode: "0%", dataLabelPosition: "outEnd", ...chartText, showLegend: true, legendPos: "t",
      showTitle: true, title: "불량 사진 중 맵 최고점이 정답 결함 안에 있는 비율", titleFontSize: 13, titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.4, w = W - M - x;
  card(s, x, 1.55, w, 1.9);
  text(s, `${pct(p.base_all)} → ${pct(p.cur_all)}`, { x: x + 0.25, y: 1.65, w: w - 0.5, h: 0.8, fontSize: 34, bold: true, color: C.accent1, valign: "middle" });
  text(s, "38개 전체 불량 기준", { x: x + 0.25, y: 2.5, w: w - 0.5, h: 0.4, fontSize: 13 });
  text(s, "점수만 오른 게 아니라 '어디가 이상한지'도 맞아짐. 점수 개선이 우연·지름길이 아니라는 근거.",
    { x, y: 3.7, w, h: 1.2, fontSize: 14, bold: true, color: C.text2 });
  text(s, `그래도 ${pct(1 - p.cur_all)} 는 결함 밖 최고점 → 대부분 작은 결함과 agri·groc`, { x, y: 5.0, w, h: 0.9, fontSize: 13, color: C.accent4 });
  s.addNotes("검증 첫 번째, 점수가 오른 이유가 정말 결함을 보게 돼서인지 확인했습니다. 불량 사진에서 이상 맵의 최고점이 정답 결함 안에 있는 비율이 baseline보다 올랐습니다. 점수만 오른 게 아니라 위치도 맞아졌다는 뜻입니다.");
}
{
  const s = content("6. 해석·검증", "검증 2 · 지우면 점수가 떨어지나 (LIME): 맞힌 불량은 결함이 원인", 5);
  img(s, path.join(FIG1, "lime_tp.png"), M, 1.5, 8.6, 2.15, "left");
  img(s, path.join(FIG1, "lime_fn.png"), M, 4.2, 8.6, 2.15, "left");
  text(s, "맞힌 불량 (mech_01)", { x: M, y: 3.68, w: 6, h: 0.3, fontSize: 11, bold: true, color: C.accent1 });
  text(s, "놓친 불량 (mech_01)", { x: M, y: 6.38, w: 6, h: 0.3, fontSize: 11, bold: true, color: C.accent4 });
  const x = 9.5, w = W - M - x;
  [["93%", "맞힌 불량 71/76 에서\n점수를 가장 올린 영역 = 결함", C.accent1], ["23%", "놓친 불량 13/57 만\n결함 영역이 1위", C.accent4]].forEach(([b, l, col], i) => {
    const y = 1.55 + i * 2.05;
    card(s, x, y, w, 1.85);
    text(s, b, { x: x + 0.25, y: y + 0.12, w: w - 0.5, h: 0.8, fontSize: 36, bold: true, color: col, valign: "middle" });
    text(s, l, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.8, fontSize: 12 });
  });
  text(s, "→ 미탐은 '엉뚱한 곳을 봐서'가 아니라 '결함이 안 보여서'. 원인 5 (작은 결함)와 일치", { x, y: 5.75, w, h: 0.95, fontSize: 13, bold: true, color: C.text2 });
  s.addNotes("두 번째는 LIME입니다. 사진을 40개 조각으로 나누고, 조각을 정상 사진으로 채워 가며 점수가 얼마나 떨어지는지 봤습니다. 맞힌 불량의 93%에서 점수를 가장 많이 올린 조각이 결함이었습니다. 반면 놓친 불량은 23%뿐이었는데, 이건 모델이 엉뚱한 곳을 봐서가 아니라 결함 자체가 거의 신호를 내지 못했다는 뜻입니다.");
}
{
  const s = content("6. 해석·검증", "검증 3 · 백본 교체는 결함을 더 정확히 짚는다, 그리고 재현된다", 5);
  img(s, path.join(FIG1, "bb_anom.png"), M, 1.5, 7.6, 2.4, "left");
  img(s, path.join(FIG1, "bb_fp.png"), M, 4.3, 7.6, 2.4, "left");
  text(s, "med_03 불량 · 왼쪽 ResNet18 / 오른쪽 DINOv2", { x: M, y: 3.95, w: 7.6, h: 0.25, fontSize: 10, color: C.accent3 });
  text(s, "med_03 정상 (오탐 후보) · 같은 순서", { x: M, y: 6.72, w: 7.6, h: 0.25, fontSize: 10, color: C.accent3 });
  const x = 8.5, w = W - M - x;
  const v = [["0.72 → 0.80", "백본 교체 25개의 최고점-결함 일치율 (21/25 개선)"],
    ["10 / 10", "Colab 에서 학습한 모델을 로컬에서 다시 채점: 점수 상관 1.0000"],
    [`${f3(0.9177)} → ${f3(0.9168)}`, "카테고리를 모르고 사진으로 추정해도 (1,222장 중 20장 오분류)"],
    ["55%", "Grad-CAM 최고점이 결함 위 → 보조 근거로만 씀"]];
  v.forEach(([b, l], i) => {
    const y = 1.55 + i * 1.28;
    card(s, x, y, w, 1.15);
    text(s, b, { x: x + 0.2, y: y + 0.08, w: w - 0.4, h: 0.5, fontSize: 20, bold: true, color: i === 3 ? C.accent3 : C.accent1 });
    text(s, l, { x: x + 0.2, y: y + 0.58, w: w - 0.4, h: 0.55, fontSize: 11.5 });
  });
  s.addNotes("세 번째는 백본 교체와 재현성입니다. DINOv2로 바꾸면 결함 위치를 더 정확히 짚습니다. 그리고 Colab에서 학습한 모델을 로컬에서 다시 채점했을 때 10개 모두 완전히 같았고, 카테고리를 모르는 상황을 가정해도 점수 하락은 0.001이었습니다. Grad-CAM은 거리 기반 모델에 잘 맞지 않아 보조 근거로만 썼습니다.");
}

// ================================================================ 결론
pres.addSection({ title: "결론" });
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "결론" });
  s.addText("정리: 오류를 열어 보고, 원인으로 묶고, 숫자로 확인했다", { placeholder: "title" });
  const take = [["원인으로 묶기", "카테고리별 튜닝 대신 7가지 원인. 한 도메인의 처방을 다른 도메인에 옮겨 시험할 수 있었음"],
    ["우연 걸러내기", "50번 fold 재배정 + 채택 기준. 카테고리 최적 임계값 같은 '좋아 보이는 과적합'을 막음"],
    ["남은 오류 해석", "남은 미탐은 가늘고 작은 결함에 몰림 · F1 손실의 절반은 규칙 비용 · 낮은 AUPRO 는 넓은 결함의 부분 칠함"],
    ["결함을 보는지 확인", "최고점 위치 · LIME · 재현성. 남은 미탐은 작은 결함과 agri·groc 의 구조적 한계"]];
  take.forEach(([h, b], i) => {
    const y = 1.5 + i * 0.9;
    dot(s, M, y + 0.12, String(i + 1), C.accent2, 0.5, 16);
    text(s, h, { x: M + 0.75, y, w: 3.2, h: 0.75, fontSize: 18, bold: true, color: C.background1, valign: "middle" });
    text(s, b, { x: M + 4.0, y, w: 8.1, h: 0.75, fontSize: 14, color: C.background2, valign: "middle" });
  });
  text(s, "다음에 해 볼 것", { x: M, y: 5.15, w: 6, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
  text(s, "작은 결함: 2배 해상도를 전 카테고리로 · agri·groc: 비슷한 정상끼리 묶은 은행(방향·색 군집) · 카테고리 추정 오분류(med_04↔med_07) 줄이기",
    { x: M, y: 5.6, w: W - 2 * M, h: 0.9, fontSize: 14, color: C.background2 });
  s.addNotes("정리하면, 오류를 열어 보고 원인으로 묶고 숫자로 확인했습니다. 다음에 해 볼 것은 작은 결함을 위한 고해상도 확대, 농산물과 식료품을 위한 비슷한 정상끼리 묶은 은행, 그리고 카테고리 추정 오류 줄이기입니다. 질문 받겠습니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
