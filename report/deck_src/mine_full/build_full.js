// 내 담당 13개(elec_01–11, med_06, med_07) 상세 발표: 챌린지(실험) + 해석(explain.zip). 본 발표와 같은 테마.
// node build_full.js out.pptx <report/fig_mine> <report/fig2>
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const FM = process.argv[3];
const F2 = process.argv[4];
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "full.json"), "utf-8"));
const CATS = D.cats;

const THEME = {
  name: "Patch Teal", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1F2933", lt1: "FFFFFF", dk2: "15313D", lt2: "EEF3F5", accent1: "0E7C86", accent2: "E39B1B", accent3: "9AA8B2",
    accent4: "C2410C", accent5: "3B6E8F", accent6: "5B7F2A", hlink: "0E7C86", folHlink: "3B6E8F" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "담당 13개 카테고리: 챌린지와 해석";
pres.author = "장서연";
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;
const f3 = (v) => Number(v).toFixed(3);
const pct = (v) => `${Math.round(v * 100)}%`;
const sg = (v, d = 3) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);
const short = (c) => c.replace("elec_", "e").replace("med_", "m");

// ---------------------------------------------------------------- 레이아웃
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.5, w: 8.4, h: 2.5, fontSize: 38, bold: true, align: "left",
        color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.3, w: 8.4, h: 1.6, fontSize: 16, align: "left",
        color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 }, margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: W - 2 * M, h: 0.8, fontSize: 26, bold: true, align: "left",
        color: C.text1, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "담당 13개 카테고리 · 챌린지와 해석 · 장서연", options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.45, w: W - 2 * M, h: 0.9, fontSize: 28, bold: true, align: "left",
        color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});

// ---------------------------------------------------------------- 도우미
let nObj = 0;
const nm = (s) => `${s}_${++nObj}`;
function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nm("card") });
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", objectName: nm("text"), ...o });
}
function dot(s, x, y, label, fill = C.accent1, d = 0.42, fs = 14) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nm("dot") });
  s.addText(label, { isTextBox: true, x, y, w: d, h: d, margin: 0, align: "center", valign: "middle", fontSize: fs, bold: true,
    color: C.background1, objectName: nm("dotlabel") });
}
function pngSize(p) {
  const b = fs.readFileSync(p);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
function img(s, p, x, y, w, h, align = "center") {
  const [pw, ph] = pngSize(p);
  let iw = w, ih = (w * ph) / pw;
  if (ih > h) { ih = h; iw = (h * pw) / ph; }
  const ix = align === "left" ? x : x + (w - iw) / 2;
  s.addImage({ path: p, x: ix, y: y + (h - ih) / 2, w: iw, h: ih, objectName: nm("img"), altText: path.basename(p, ".png") });
  return { x: ix, y: y + (h - ih) / 2, w: iw, h: ih };
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent3, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
  dataLabelFontSize: 9, legendFontSize: 11, dataLabelColor: HEX.dk1, valGridLine: { color: "E3E8EB", size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false };
const mix = (a, b, t) => [0, 2, 4].map((k) => Math.round(parseInt(a.substr(k, 2), 16) * (1 - t) + parseInt(b.substr(k, 2), 16) * t)
  .toString(16).padStart(2, "0")).join("").toUpperCase();
// 값 셀 색: 양수는 청록 진하게, 음수는 주황
function heat(v, scale, opt = {}) {
  if (v === null || v === undefined) return { text: "–", options: { align: "center", color: HEX.accent3, fill: { color: "F6F8F9" } } };
  const t = Math.max(0, Math.min(1, Math.abs(v) / scale));
  const pos = v >= 0;
  const fill = pos ? mix("EEF3F5", HEX.accent1, t) : mix("FBEDE4", HEX.accent4, t * 0.85);
  return { text: (opt.fmt || ((z) => sg(z)))(v), options: { align: "center", bold: t > 0.5, color: t > 0.55 ? "FFFFFF" : HEX.dk1, fill: { color: fill } } };
}
const STEPS = ["담당", "출발점", "챌린지", "해석", "결과"];
function tracker(s, cur) {
  const w = 1.1, h = 0.3, gap = 0.04, x0 = W - M - STEPS.length * (w + gap) + gap;
  STEPS.forEach((t, i) => {
    const on = i === cur;
    s.addShape(pres.shapes.CHEVRON, { x: x0 + i * (w + gap), y: 0.16, w, h, fill: { color: on ? C.accent1 : C.background2 },
      line: { color: on ? C.accent1 : C.background2, width: 0 }, objectName: nm("step") });
    s.addText(t, { isTextBox: true, x: x0 + i * (w + gap) + 0.12, y: 0.16, w: w - 0.24, h, margin: 0, fontSize: 9, bold: on, align: "center",
      valign: "middle", color: on ? C.background1 : C.accent3, objectName: nm("steplabel") });
  });
}
function content(section, title, step) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (step !== undefined) tracker(s, step);
  return s;
}
// 오른쪽 '증상/원인/해결/효과/판단' 줄
function rowsBlock(s, x, y, w, rows) {
  const labels = { 증상: C.accent4, 원인: C.text2, 해결: C.accent1, 효과: C.accent1, 판단: C.accent5, 한계: C.accent4 };
  rows.forEach(([k, v]) => {
    const hh = v.length > 58 ? 0.95 : v.length > 29 ? 0.7 : 0.45;
    text(s, k, { x, y, w: 1.0, h: 0.34, fontSize: 13, bold: true, color: labels[k] || C.text1 });
    text(s, v, { x: x + 1.05, y, w: w - 1.05, h: hh, fontSize: 13 });
    y += hh + 0.14;
  });
  return y;
}
const SC = D.score, MEAN = D.mean;
const BBM = CATS.reduce((a, c) => a + D.ablate[c].backbone, 0) / CATS.length;
const BBSHARE = BBM / (MEAN.cur - MEAN.base);

// ================================================================ 1. 표지
pres.addSection({ title: "도입" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "도입" });
  s.addText("담당 13개 카테고리\n챌린지와 해석", { placeholder: "title" });
  s.addText(`elec_01–11 · med_06 · med_07  |  장서연\nbaseline ${f3(MEAN.base)} → 현재 ${f3(MEAN.cur)} · 무엇을 시도했고, 모델이 무엇을 보고 판단하는가`,
    { placeholder: "body" });
  const n = 6, cell = 0.42, gap = 0.08, x0 = 9.6, y0 = 1.7;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const hot = (i === 2 && j === 3) || (i === 3 && j === 3) || (i === 3 && j === 4);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x0 + j * (cell + gap), y: y0 + i * (cell + gap), w: cell, h: cell, rectRadius: 0.03,
      fill: { color: hot ? C.accent2 : C.accent1, transparency: hot ? 0 : 70 }, line: { color: hot ? C.accent2 : C.accent1, width: 0 }, objectName: nm("patch") });
  }
  s.addNotes("제가 맡은 전자부품 11개와 의료 2개, 모두 13개 카테고리에서 어떤 문제를 만났고 무엇을 시도했는지, 그리고 Colab에서 돌린 해석 결과로 모델이 실제로 무엇을 보고 판단하는지 말씀드리겠습니다.");
}

// ================================================================ 2. 요약
{
  const s = content("도입", "한 장 요약: 옵션보다 '특징'이 문제였고, 남은 오류는 작은 결함");
  const stats = [
    [`${f3(MEAN.base)} → ${f3(MEAN.cur)}`, `13개 평균 최종 점수 (${sg(MEAN.cur - MEAN.base)})\n팀 38개 평균 ${f3(D.all_mean)} 보다 높음`, C.accent1],
    [`${pct(D.sweep.within)}`, `옵션 탐색 ${D.sweep.n}번 중 AUROC 변화 ±0.02 이내\n→ 옵션이 아니라 특징 문제로 판단`, C.accent2],
    [`${pct(D.explain_tot.peak_in)}`, `불량 사진에서 맵 최고점이 결함 안\n(팀원 카테고리 ${pct(D.peak_in_other)})`, C.accent5],
  ];
  const cw = 3.85, gap = 0.2;
  stats.forEach(([b, l, col], i) => {
    const x = M + i * (cw + gap);
    card(s, x, 1.55, cw, 2.0);
    text(s, b, { x: x + 0.3, y: 1.68, w: cw - 0.6, h: 0.85, fontSize: 32, bold: true, color: col, valign: "middle" });
    text(s, l, { x: x + 0.3, y: 2.6, w: cw - 0.6, h: 0.85, fontSize: 12.5 });
  });
  const flow = [["옵션 탐색", "sigma·top·fg·aug·bank\n114번"], ["백본 교체", "ResNet18 →\nDINOv2 8+12"], ["전경·드문 정상", "elec_04·05\nmed_07"],
    ["임계값", "q=0.92 기본\nelec_10 만 최적"], ["Colab 해석", "RAM 초과 해결\n38개 해석"], ["해석·검증", "LIME·최근접 칸\n최고점 위치"]];
  const fw = 1.9, fg = 0.1, y = 4.0;
  flow.forEach(([h, b], i) => {
    const x = M + i * (fw + fg);
    s.addShape(pres.shapes.CHEVRON, { x, y, w: fw, h: 0.6, fill: { color: i === 1 ? C.accent2 : C.accent1 }, line: { color: i === 1 ? C.accent2 : C.accent1, width: 0 }, objectName: nm("flow") });
    text(s, h, { x: x + 0.25, y, w: fw - 0.5, h: 0.6, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, b, { x, y: y + 0.75, w: fw, h: 0.7, fontSize: 11.5, align: "center" });
  });
  text(s, `핵심 판단: 옵션을 114번 바꿔도 거의 움직이지 않자 '특징이 결함과 정상 변이를 못 가른다'고 보고 백본을 바꿨다. 이 하나가 오른 폭의 약 ${pct(BBSHARE)} 를 설명한다.`,
    { x: M, y: 5.75, w: W - 2 * M, h: 0.8, fontSize: 14, bold: true, color: C.text2 });
  s.addNotes("결론부터 말씀드리면 13개 평균이 0.830에서 0.926까지 올랐습니다. 처음에는 옵션을 바꿔 봤는데 114번 중 70%가 AUROC 0.02 안에서만 움직였습니다. 그래서 문제를 옵션이 아니라 특징으로 보고 백본을 DINOv2로 바꿨고, 이것이 오른 폭의 대부분을 설명합니다. 해석에서는 불량 사진의 81%에서 맵 최고점이 결함 안에 있었습니다.");
}

// ================================================================ 3. 담당 카테고리
pres.addSection({ title: "담당" });
{
  const s = content("담당", "담당 13개: 전자부품 11 + 의료 2, 작고 다양한 결함", 0);
  img(s, path.join(FM, "samples.png"), M - 0.1, 1.35, 8.6, 5.45, "left");
  const x = 9.1, w = W - M - x, dd = D.data;
  [[dd.train.toLocaleString("en-US"), "train 정상 사진 (카테고리당 1,000–1,390)"], [`${dd.bad} / ${dd.good}`, "val 불량 / 정상 (학습에는 안 씀)"],
    [`${dd.area_med}%`, "불량의 결함 면적 중앙값 (사진 대비)"]].forEach(([b, l], i) => {
    const y = 1.45 + i * 1.12;
    card(s, x, y, w, 1.0);
    text(s, b, { x: x + 0.2, y: y + 0.06, w: w - 0.4, h: 0.5, fontSize: 22, bold: true, color: C.accent1 });
    text(s, l, { x: x + 0.2, y: y + 0.58, w: w - 0.4, h: 0.38, fontSize: 11 });
  });
  const ty = Object.entries(dd.types).slice(0, 5).map(([k, v]) => `${k} ${v}`).join(" · ");
  text(s, "결함 유형 (장수)", { x, y: 4.95, w, h: 0.3, fontSize: 12, bold: true, color: C.text2 });
  text(s, ty, { x, y: 5.25, w, h: 0.75, fontSize: 11.5 });
  text(s, "금속 반사·인쇄 글자·투명 플라스틱이 많아 '정상 변이'가 크고, 결함은 대부분 사진의 2% 남짓", { x, y: 6.05, w, h: 0.7, fontSize: 11.5, color: C.accent4, bold: true });
  s.addNotes("제가 맡은 카테고리입니다. 너트, 볼트, 스위치, 인덕터, 기판 같은 전자부품 11개와 알약 2개입니다. 학습에는 정상 사진만 1만 6천 장 가까이 쓰고, val의 불량 405장은 임계값과 평가에만 씁니다. 결함 면적 중앙값이 사진의 2% 정도로 작고, 금속 반사나 인쇄 글자처럼 정상끼리도 차이가 큰 것이 특징입니다.");
}

// ================================================================ 4. 출발점
pres.addSection({ title: "출발점" });
{
  const s = content("출발점", `출발점: baseline 평균 ${f3(MEAN.base)}, F1 이 가장 약하고 elec_04·11 이 바닥`, 1);
  const order = [...CATS].sort((a, b) => SC[a].base - SC[b].base);
  s.addChart(pres.charts.BAR, [{ name: "baseline 최종", labels: order, values: order.map((c) => SC[c].base) }],
    { x: M - 0.1, y: 1.45, w: 7.6, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent3], showValue: true,
      dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd", ...chartText, valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisMajorUnit: 0.1,
      valAxisLabelFormatCode: "0.0", showLegend: false, showTitle: true, title: "baseline 최종 점수 (ResNet18, CONFIGS 없음)", titleFontSize: 12,
      titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.2, w = W - M - x;
  [["F1", MEAN.bF1], ["AUROC", MEAN.bAUROC], ["AUPRO", MEAN.bAUPRO]].forEach(([k, v], i) => {
    const y = 1.5 + i * 0.95;
    card(s, x, y, w, 0.82, i === 0 ? "FBEDE4" : C.background2);
    text(s, k, { x: x + 0.25, y, w: 1.4, h: 0.82, fontSize: 15, bold: true, valign: "middle" });
    text(s, f3(v), { x: x + 1.6, y, w: w - 1.85, h: 0.82, fontSize: 24, bold: true, align: "right", valign: "middle", color: i === 0 ? C.accent4 : C.accent1 });
  });
  text(s, "읽는 법", { x, y: 4.5, w, h: 0.3, fontSize: 12, bold: true, color: C.text2 });
  text(s, [
    { text: "AUROC 0.88 = 점수 순서는 대체로 맞음", options: { bullet: true, breakLine: true } },
    { text: "F1 0.73 = 임계값 근처에서 정상·불량이 겹침", options: { bullet: true, breakLine: true } },
    { text: `바닥 3개: elec_04 ${f3(SC.elec_04.base)} · elec_11 ${f3(SC.elec_11.base)} · med_07 ${f3(SC.med_07.base)}`, options: { bullet: true } },
  ], { x, y: 4.85, w, h: 1.8, fontSize: 12.5, paraSpaceAfter: 6 });
  s.addNotes("출발점입니다. ResNet18 기본값만 쓴 baseline은 13개 평균 0.830이었습니다. 세 지표 중 F1이 가장 낮았는데, 점수 순서는 대체로 맞지만 임계값 근처에서 정상과 불량이 겹친다는 뜻입니다. 가장 낮은 곳은 인덕터인 elec_04, 칩 인덕터 elec_11, 알약 med_07이었습니다.");
}

// ================================================================ 5. 챌린지 1 옵션 탐색
pres.addSection({ title: "챌린지" });
{
  const s = content("챌린지", `챌린지 1 · 옵션 탐색 ${D.sweep.n}번: 대부분 ±0.02, 움직인 건 top 뿐`, 2);
  const OP = D.sweep.opts;
  const lab = { "sigma=2": "sigma 2", "sigma=6": "sigma 6", "top=0.002": "top .002", "top=0.005": "top .005", "top=0.02": "top .02",
    "top=0.05": "top .05", "top=0.1": "top .10", "fg_thr=None": "전경 끔", "aug=True": "aug", "bank_size=40000": "bank 4만" };
  const hdr = [{ text: "ΔAUROC", options: { bold: true, color: HEX.dk1, fill: { color: "FFFFFF" }, fontSize: 9 } }]
    .concat(OP.map((o) => ({ text: lab[o], options: { bold: true, align: "center", color: HEX.dk1, fill: { color: "FFFFFF" }, fontSize: 9 } })));
  const rows = [hdr].concat(CATS.map((c) => [{ text: c, options: { bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } }]
    .concat(OP.map((o) => heat(D.sweep.grid[c][o], 0.06)))));
  s.addTable(rows, { x: M, y: 1.45, w: 8.6, colW: [1.0].concat(OP.map(() => 7.6 / OP.length)), rowH: 0.36, fontSize: 9.5, fontFace: "+mn-lt",
    border: { type: "solid", color: "FFFFFF", pt: 1.5 }, valign: "middle", margin: 0.02, objectName: nm("table") });
  text(s, "11/26 · ResNet18 기준 · 한 번에 옵션 하나 · 칸 = 바꾼 뒤 − 바꾸기 전 val AUROC (– = 안 해 봄)", { x: M, y: 6.55, w: 8.6, h: 0.3, fontSize: 9.5, color: C.accent3 });
  const x = 9.5, w = W - M - x;
  card(s, x, 1.45, w, 1.35);
  text(s, `${D.sweep.n}번 중 ${pct(D.sweep.within)}`, { x: x + 0.2, y: 1.52, w: w - 0.4, h: 0.6, fontSize: 26, bold: true, color: C.accent2 });
  text(s, "AUROC 변화가 ±0.02 이내", { x: x + 0.2, y: 2.15, w: w - 0.4, h: 0.5, fontSize: 12 });
  rowsBlock(s, x, 3.0, w, [
    ["효과", "top 을 키우면 elec_04·05·07·11 이 오름 (넓게 퍼진 결함)"],
    ["역효과", "전경 끔·aug 는 대부분 하락 (배경 잡음, 방향이 정상의 특징)"],
    ["판단", "옵션은 '같은 특징을 다르게 세는 것'일 뿐. 특징 자체가 결함과 정상 변이를 못 가른다"],
  ]);
  s.addNotes("첫 번째 챌린지는 옵션 탐색이었습니다. sigma, top, 전경 마스크, 증강, 은행 크기를 한 번에 하나씩 바꿔 114번 실험했습니다. 표의 색이 거의 다 옅은 것처럼 70%가 AUROC 0.02 안에서만 움직였습니다. top만 일부 카테고리에서 올랐고, 전경 마스크를 끄거나 증강을 넣으면 오히려 떨어졌습니다. 그래서 옵션으로 짜내기보다 특징 자체를 바꿔야 한다고 판단했습니다.");
}

// ================================================================ 6. 챌린지 2 백본 교체 (숫자)
{
  const s = content("챌린지", "챌린지 2 · 백본 교체: DINOv2 8+12 블록, 13개 모두 AUROC 상승", 2);
  const DN = D.dino;
  s.addChart(pres.charts.BAR, [{ name: "ResNet18", labels: CATS.map(short), values: CATS.map((c) => DN[c].a0) },
    { name: "DINOv2 8+12", labels: CATS.map(short), values: CATS.map((c) => DN[c].a1) }],
    { x: M - 0.1, y: 1.45, w: 8.3, h: 2.65, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1], ...chartText,
      catAxisLabelFontSize: 10, valAxisMinVal: 0.6, valAxisMaxVal: 1, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", showLegend: true,
      legendPos: "t", legendFontSize: 10, showTitle: true, title: "image AUROC (val)", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  s.addChart(pres.charts.BAR, [{ name: "ResNet18", labels: CATS.map(short), values: CATS.map((c) => DN[c].p0) },
    { name: "DINOv2 8+12", labels: CATS.map(short), values: CATS.map((c) => DN[c].p1) }],
    { x: M - 0.1, y: 4.15, w: 8.3, h: 2.6, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1], ...chartText,
      catAxisLabelFontSize: 10, valAxisMinVal: 0.6, valAxisMaxVal: 1, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", showLegend: false,
      showTitle: true, title: "pixel AUPRO (val)", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  const avg = (k) => CATS.reduce((a, c) => a + DN[c][k], 0) / CATS.length;
  const x = 8.55, w = W - M - x;
  [["AUROC", avg("a0"), avg("a1")], ["AUPRO", avg("p0"), avg("p1")], ["최종 (추정)", 0.842, 0.914]].forEach(([k, a, b], i) => {
    const y = 1.5 + i * 0.85;
    card(s, x, y, w, 0.74);
    text(s, k, { x: x + 0.2, y, w: 1.5, h: 0.74, fontSize: 13, bold: true, valign: "middle" });
    text(s, `${f3(a)} → ${f3(b)}`, { x: x + 1.6, y, w: w - 1.8, h: 0.74, fontSize: 17, bold: true, color: C.accent1, align: "right", valign: "middle" });
  });
  rowsBlock(s, x, 4.15, w, [
    ["왜 8+12", "8번째 블록 = 국소 질감, 12번째 = 부품의 의미. 둘을 이어 붙여 768차원"],
    ["왜 448", "14px 패치 × 32 = 448 → ResNet 과 같은 32×32 칸 맵"],
    ["판단", "옵션은 그대로 두고 특징만 바꿔 효과를 분리. 지금은 13개 모두 DINOv2"],
  ]);
  s.addNotes("두 번째 챌린지가 가장 컸습니다. 옵션은 그대로 두고 특징 추출기만 ResNet18에서 DINOv2 ViT-S/14로 바꿨습니다. 8번째 블록은 국소 질감을, 12번째 블록은 부품 수준의 의미를 담아서 둘을 이어 붙였고, 입력을 448로 맞춰 ResNet과 같은 32×32 칸 맵을 얻었습니다. 13개 모두 AUROC가 올랐고 평균 AUROC는 0.895에서 0.964, AUPRO는 0.878에서 0.933이 됐습니다.");
}

// ================================================================ 7. 챌린지 2 맵으로
{
  const st = D.cause.bb;
  const s = content("챌린지", `백본 교체를 맵으로 보면: elec_11 미탐 ${st.FN_before} → ${st.FN_after}, 결함 위에 불이 들어온다`, 2);
  img(s, path.join(F2, "cause_bb.png"), M - 0.1, 1.4, 6.2, 5.2);
  img(s, path.join(F2, "cause_bbfp.png"), 6.35, 1.4, 6.2, 5.2);
  text(s, "놓쳤던 불량 → 잡음 (행마다 사진 · ResNet18 · DINOv2)", { x: M - 0.1, y: 6.62, w: 6.2, h: 0.3, fontSize: 10, color: C.accent3, align: "center" });
  text(s, "오탐이던 정상 → 정상 판정 (같은 순서)", { x: 6.35, y: 6.62, w: 6.2, h: 0.3, fontSize: 10, color: C.accent3, align: "center" });
  s.addNotes("elec_11에서 같은 사진을 두 백본으로 비교했습니다. 왼쪽은 ResNet18이 놓쳤던 불량인데, DINOv2에서는 결함 위에 점수가 모입니다. 오른쪽은 ResNet18이 오탐하던 정상인데, DINOv2에서는 인쇄 글자나 반사가 정상으로 처리됩니다. 미탐은 20장에서 6장으로 줄었습니다.");
}

// ================================================================ 8. 챌린지 3 elec_04 전경
{
  const st = D.cause.fg;
  const s = content("챌린지", "챌린지 3 · elec_04: 전경 마스크가 어두운 결함을 배경으로 지웠다", 2);
  img(s, path.join(F2, "cause_fg.png"), M - 0.1, 1.4, 6.4, 5.25);
  text(s, "elec_04 · 전 fg_thr 20 / 후 12 · 색 = 맵 ÷ 임계값, 하늘색 = 정답 결함", { x: M - 0.1, y: 6.65, w: 6.4, h: 0.3, fontSize: 9.5, color: C.accent3, align: "center" });
  const x = 7.2, w = W - M - x;
  rowsBlock(s, x, 1.5, w, [
    ["증상", "백본을 바꿔도 elec_04 F1 0.47 로 13개 중 최하. 미탐 맵의 결함 자리가 0 (구멍)"],
    ["원인", "검은 인덕터 몸체의 어두운 결함이 밝기 문턱(20) 아래 → 배경으로 잘림"],
    ["해결", "fg_thr 20 → 12. 이어서 density 0.5 · view_k 3 (드문 방향 정상 보정)"],
    ["판단", "전경을 아예 끄면 배경 잡음이 오탐 (옵션 탐색에서 확인) → '낮추기'가 답"],
  ]);
  card(s, x, 5.2, w, 1.5);
  text(s, `${f3(SC.elec_04.base)} → ${f3(SC.elec_04.cur)}`, { x: x + 0.25, y: 5.3, w: w - 0.5, h: 0.7, fontSize: 28, bold: true, color: C.accent1, valign: "middle" });
  text(s, `elec_04 최종 (baseline → 현재). fg_thr 만으로 미탐 ${st.FN_before} → ${st.FN_after}, 오탐 ${st.FP_before} → ${st.FP_after}`,
    { x: x + 0.25, y: 6.05, w: w - 0.5, h: 0.55, fontSize: 11.5 });
  s.addNotes("세 번째는 elec_04입니다. 백본을 바꿔도 이 카테고리만 낮게 남았는데, 놓친 불량의 맵을 보니 결함 자리가 0으로 비어 있었습니다. 검은 인덕터 위의 어두운 결함이 전경 마스크 밝기 문턱 아래라서 배경으로 잘린 것입니다. 문턱을 20에서 12로 낮추고, 드문 방향의 정상을 보정하는 density와 view_k를 더했습니다. 마스크를 아예 끄는 건 옵션 탐색에서 이미 배경 잡음 때문에 나빠지는 걸 봤기 때문에 낮추는 쪽을 택했습니다.");
}

// ================================================================ 9. 챌린지 4 옵션 다듬기
{
  const s = content("챌린지", "챌린지 4 · 백본 이후 다듬기: 넣은 것과 되돌린 것", 2);
  const AB = D.ablate;
  const R = [
    ["elec_04", "fg_thr 12 · density 0.5 · view_k 3", "어두운 결함 살리기 + 드문 방향 정상 보정", `전경 ${sg(AB.elec_04.foreground)} · 드문 정상 ${sg(AB.elec_04.rare_normal)}`, "넣음"],
    ["elec_05", "fg_thr 12 · top 0.05", "elec_04 와 같은 어두운 결함 + 넓게 퍼진 결함", `전경 ${sg(AB.elec_05.foreground)} · top ${sg(AB.elec_05.wide_defect)}`, "다시 볼 후보"],
    ["elec_07", "top 0.05", "넓게 퍼진 결함 (옵션 탐색에서 top 효과)", `top ${sg(AB.elec_07.wide_defect)}`, "넣음"],
    ["elec_11", "top 0.10 → 기본 0.01", "ResNet 때 넣은 top 이 DINOv2 에선 오히려 손해", "되돌려서 +0.024", "되돌림"],
    ["med_07", "density 0.5", "알약 테두리·방향의 드문 정상 오탐", `드문 정상 ${sg(AB.med_07.rare_normal)}`, "넣음"],
    ["나머지 8개", "backbone 만", "옵션을 더해도 ±0.005 안", "–", "그대로"],
  ];
  const hd = ["카테고리", "지금 설정", "이유", "기여 (껐을 때 대비)", "결정"];
  const col = { "넣음": HEX.accent1, "되돌림": HEX.accent5, "다시 볼 후보": HEX.accent4, "그대로": HEX.accent3 };
  const rows = [hd.map((h) => ({ text: h, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }))].concat(R.map((r, i) => r.map((v, j) => ({
    text: v, options: { color: j === 4 ? col[v] : HEX.dk1, bold: j === 0 || j === 4, fill: { color: i % 2 ? "FFFFFF" : "F4F7F8" } } }))));
  s.addTable(rows, { x: M, y: 1.5, w: W - 2 * M, colW: [1.25, 2.85, 4.1, 2.6, 1.33], rowH: 0.55, fontSize: 11.5, fontFace: "+mn-lt",
    border: { type: "solid", color: "FFFFFF", pt: 1 }, valign: "middle", margin: 0.08, objectName: nm("table") });
  card(s, M, 5.65, W - 2 * M, 1.0);
  text(s, "원칙: 한 번에 하나, 효과는 '현재 설정에서 그것만 껐을 때'로 다시 확인. 백본이 바뀌면 이전 옵션의 효과도 바뀐다 (elec_11 top).",
    { x: M + 0.25, y: 5.65, w: W - 2 * M - 0.5, h: 1.0, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("네 번째는 백본을 바꾼 뒤의 다듬기입니다. elec_04와 elec_05는 같은 어두운 결함 문제라 전경 문턱을 낮췄고, 넓게 퍼진 결함이 있는 elec_05와 07은 top을 키웠습니다. med_07은 알약 테두리의 드문 정상 때문에 density를 넣었습니다. 반대로 elec_11은 ResNet 때 넣은 top 0.10이 DINOv2에서는 손해라서 기본값으로 되돌렸습니다. 백본이 바뀌면 이전 옵션의 효과도 바뀐다는 걸 배웠습니다. 오른쪽 기여 열은 지금 설정에서 그 옵션만 껐을 때와 비교한 값입니다.");
}

// ================================================================ 10. 원인별 기여
{
  const s = content("챌린지", "원인별 기여: 지금 설정에서 하나씩 끄면, 대부분 백본이 설명한다", 2);
  const AB = D.ablate;
  const G = ["backbone", "foreground", "rare_normal", "wide_defect"];
  const GL = { backbone: "6 백본", foreground: "1 전경 마스크", rare_normal: "2 드문 정상", wide_defect: "3 넓은 결함 · top" };
  const summ = G.map((g) => { const v = CATS.map((c) => AB[c][g]).filter((z) => z !== undefined); return [g, v.length, v.reduce((a, b) => a + b, 0) / v.length]; });
  s.addChart(pres.charts.BAR, [{ name: "평균 기여", labels: summ.map(([g, n]) => `${GL[g]} (${n}개)`), values: summ.map((r) => r[2]) }],
    { x: M - 0.1, y: 1.5, w: 5.1, h: 2.9, barDir: "bar", catAxisOrientation: "maxMin", catAxisLabelPos: "low", showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "+0.000;-0.000", chartColors: [HEX.accent1], ...chartText, valAxisHidden: true, valAxisMinVal: -0.02, valAxisMaxVal: 0.09,
      showLegend: false, showTitle: true, title: "켰을 때 − 껐을 때 최종 점수 (쓰는 카테고리 평균)", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  const bbm = summ[0][2], gain = MEAN.cur - MEAN.base;
  card(s, M, 4.6, 4.85, 2.1);
  text(s, [
    { text: `백본만 되돌려도 평균 ${sg(-bbm)}`, options: { bold: true, fontSize: 15, color: HEX.accent1, breakLine: true } },
    { text: `13개 중 12개에서 하락 (elec_08 만 −0.001). 가장 큰 곳 elec_11 ${sg(-AB.elec_11.backbone)}`, options: { fontSize: 12, breakLine: true } },
    { text: "나머지 옵션은 카테고리 한두 개에서만, 크기도 0.01–0.03", options: { fontSize: 12 } },
  ], { x: M + 0.2, y: 4.7, w: 4.45, h: 1.9, valign: "middle", paraSpaceAfter: 4 });
  const x = 5.75, w = W - M - x;
  const hdr = ["카테고리", "baseline", "현재", "6 백본", "1 전경", "2 드문 정상", "3 넓은·top"];
  const tb = [hdr.map((h, i) => ({ text: h, options: { bold: true, align: i ? "center" : "left", color: HEX.dk1, fill: { color: "FFFFFF" } } }))]
    .concat(CATS.map((c) => [
      { text: c, options: { bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } },
      { text: f3(SC[c].base), options: { align: "center", color: HEX.accent3, fill: { color: "FFFFFF" } } },
      { text: f3(SC[c].cur), options: { align: "center", bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } },
    ].concat(G.map((g) => heat(AB[c][g], 0.15)))));
  s.addTable(tb, { x, y: 1.5, w, colW: [1.12, 0.95, 0.85, 1.0, 1.0, 1.05, w - 5.97], rowH: 0.345, fontSize: 10.5, fontFace: "+mn-lt",
    border: { type: "solid", color: "FFFFFF", pt: 2 }, valign: "middle", margin: 0.04, objectName: nm("table") });
  text(s, "– = 그 카테고리에서 안 쓰는 묶음. 현재 = artifacts 확정 점수, 기여 = 캐시로 다시 잰 값의 차이. 주황 = 끄면 오히려 오름 (elec_05)",
    { x, y: 6.4, w, h: 0.45, fontSize: 9.5, color: C.accent3 });
  s.addNotes("지금 설정에서 원인 묶음 하나씩만 기본값으로 되돌려 봤습니다. 백본만 ResNet18로 되돌려도 평균 0.07이 떨어지고, 13개 중 12개에서 떨어집니다. 다른 옵션은 카테고리 한두 개에서만 0.01에서 0.03 정도였습니다. elec_05는 전경과 top 설정을 끄면 오히려 조금 오르는데, 아직 채택 기준으로 검증하지 않아 그대로 두었습니다.");
}

// ================================================================ 11. 챌린지 5 임계값
{
  const s = content("챌린지", "챌린지 5 · 임계값: 50번 중 90% 이겨야 채택 → elec_10 하나", 2);
  const T = D.thr;
  const order = [...CATS].sort((a, b) => T[b].d - T[a].d);
  s.addChart(pres.charts.BAR, [{ name: "Δ fold밖 F1 (최적 − q)", labels: order.map((c) => `${c} · ${pct(T[c].win)}`), values: order.map((c) => T[c].d) }],
    { x: M - 0.1, y: 1.45, w: 7.4, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin", catAxisLabelPos: "low", chartColors: [HEX.accent1],
      invertIfNegative: false, showValue: true, dataLabelFormatCode: "+0.000;-0.000", dataLabelPosition: "outEnd", ...chartText,
      valAxisHidden: true, valAxisMinVal: -0.06, valAxisMaxVal: 0.06, showLegend: false, showTitle: true,
      title: "카테고리 최적 임계값 − 공통 q=0.92 (fold밖 F1, 50번 평균) · 라벨 = 이긴 비율", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 7.6, w = W - M - x;
  rowsBlock(s, x, 1.5, w, [
    ["증상", "val 전체로 고른 최적 임계값은 F1 이 늘 더 좋아 보임"],
    ["원인", "불량이 17–50장뿐이라 임계값이 val 에 과적합. fold 를 바꾸면 이득이 사라짐"],
    ["해결", "fold 50번 재배정 + 기준 (+0.01 이상, 90% 이상 승리)"],
  ]);
  card(s, x, 4.55, w, 2.15);
  text(s, [
    { text: `채택: elec_10 (${sg(T.elec_10.d)}, ${pct(T.elec_10.win)})`, options: { bold: true, color: HEX.accent1, fontSize: 14, breakLine: true } },
    { text: `아깝게 탈락: med_06 (${sg(T.med_06.d)}, ${pct(T.med_06.win)})`, options: { fontSize: 12.5, breakLine: true } },
    { text: `시험 후 되돌림: elec_05 (${pct(T.elec_05.win)}) · elec_09 (${pct(T.elec_09.win)})`, options: { fontSize: 12.5, breakLine: true } },
    { text: `나머지는 기준 미달, 그중 ${CATS.filter((c) => T[c].d < -0.005).length}개는 최적 임계값이 오히려 손해`, options: { fontSize: 12.5, color: HEX.accent4 } },
  ], { x: x + 0.25, y: 4.6, w: w - 0.5, h: 2.05, valign: "middle", paraSpaceAfter: 4 });
  s.addNotes("다섯 번째는 임계값입니다. val 전체로 카테고리마다 F1이 가장 높은 임계값을 고르면 항상 좋아 보이지만, 불량이 수십 장뿐이라 과적합됩니다. 그래서 fold를 50번 다르게 나눠, 임계값을 정하지 않은 fold에서 잰 F1로 비교했습니다. 0.01 이상 오르고 90% 이상 이겨야 채택하는 기준을 통과한 건 elec_10 하나였고, med_06은 86%로 아깝게 떨어졌습니다. elec_05와 09는 시험했다가 되돌렸고, 나머지 9개는 오히려 손해였습니다.");
}

// ================================================================ 12. 챌린지 6 Colab 해석 파이프라인
{
  const s = content("챌린지", "챌린지 6 · Colab 해석: 'RAM 을 다 써서 세션 다운' 을 세 단계로 풀었다", 2);
  const steps = [
    ["문제", "38개 해석(오류·최근접 칸·LIME·Grad-CAM)을 한 번에 돌리면 RAM 초과로 세션이 죽음. 중간 결과도 날아감", C.accent4],
    ["1차", "특징 캐시 2GB 상한 · 최근접 정상 칸 탐색을 train 을 나눠서 · 카테고리마다 메모리 정리", C.accent2],
    ["2차", "그래도 누적 → 카테고리마다 새 프로세스로 실행. 끝난 카테고리는 건너뛰기 (이어 돌리기)", C.accent1],
    ["결과", "38개 전부 완주 → explain.zip (카테고리마다 오류·점수·최근접·LIME·Grad-CAM 그림 + csv)", C.accent5],
  ];
  steps.forEach(([h, b, col], i) => {
    const y = 1.55 + i * 1.02;
    dot(s, M, y + 0.12, String(i + 1), col, 0.55, 16);
    text(s, h, { x: M + 0.75, y, w: 1.0, h: 0.8, fontSize: 15, bold: true, color: col, valign: "middle" });
    text(s, b, { x: M + 1.75, y, w: 6.0, h: 0.8, fontSize: 12.5, valign: "middle" });
  });
  const x = 8.6, w = W - M - x;
  const R = D.routed;
  const rw = CATS.filter((c) => R[c] && R[c].wrong > 0);
  [["10 / 10", "Colab 에서 학습한 모델을 로컬에서 다시 채점: 점수 상관 1.0000, AUROC·AUPRO 동일"],
    [rw.map((c) => `${c} ${R[c].wrong}장`).join(" · "), "카테고리를 모른다고 가정하고 사진으로 추정했을 때 내 담당 중 잘못 보낸 사진"],
    [`최대 ${sg(Math.min(...rw.map((c) => R[c].guess - R[c].known)))}`, `최종 점수 하락은 elec_03 이 가장 큼. med_07 은 ${R.med_07.wrong}장이 med_04 로 갔지만 ${sg(R.med_07.guess - R.med_07.known, 4)}`]].forEach(([b, l], i) => {
    const y = 1.55 + i * 1.65;
    card(s, x, y, w, 1.5);
    text(s, b, { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: 0.6, fontSize: i === 1 ? 16 : 22, bold: true, color: C.accent1, valign: "middle" });
    text(s, l, { x: x + 0.2, y: y + 0.72, w: w - 0.4, h: 0.72, fontSize: 11 });
  });
  text(s, "통합 담당으로서의 검증: 재현되는가, 카테고리 정보가 없어도 버티는가", { x: M, y: 5.8, w: 7.8, h: 0.8, fontSize: 13, bold: true, color: C.text2 });
  s.addNotes("여섯 번째는 엔지니어링 쪽 챌린지입니다. 38개 카테고리 해석을 Colab에서 한 번에 돌리자 RAM을 다 써서 세션이 계속 죽었습니다. 처음에는 특징 캐시에 2GB 상한을 두고, 최근접 정상 칸 탐색을 나눠서 하고, 카테고리마다 메모리를 정리했습니다. 그래도 누적돼서 결국 카테고리마다 새 프로세스로 돌리고 끝난 건 건너뛰게 만들어 완주했습니다. 그리고 Colab 모델을 로컬에서 다시 채점해 10개 모두 완전히 같은 걸 확인했고, 카테고리를 모르는 상황도 시험했는데 med_07이 med_04로 헷갈리는 경우가 있었지만 점수 하락은 미미했습니다.");
}

// ================================================================ 13. 해석 1 오류 개요
pres.addSection({ title: "해석" });
{
  const E = D.explain, T = D.explain_tot;
  const s = content("해석", `해석 1 · 남은 오류: 미탐 ${T.FN} · 오탐 ${T.FP}, 미탐 절반이 작은 결함`, 3);
  s.addChart(pres.charts.BAR, [{ name: "미탐", labels: CATS.map(short), values: CATS.map((c) => E[c].FN) },
    { name: "오탐", labels: CATS.map(short), values: CATS.map((c) => E[c].FP) }],
    { x: M - 0.1, y: 1.45, w: 7.6, h: 5.3, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent4, HEX.accent3], ...chartText,
      showValue: true, dataLabelPosition: "outEnd", catAxisLabelFontSize: 10, showLegend: true, legendPos: "t", showTitle: true,
      title: `카테고리별 오류 장수 (val ${T.n_anom + T.n_norm}장, 현재 임계값)`, titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.2, w = W - M - x;
  const cues = [["미탐 · 결함 < 0.5%", T.FN_tiny, T.FN], ["미탐 · 최고점이 결함 밖", T.FN_outside, T.FN], ["미탐 · 최고점이 테두리", T.FN_border, T.FN],
    ["오탐 · 최고점이 테두리", T.FP_border, T.FP], ["오탐 · 밝기 이탈", T.FP_bright, T.FP]];
  text(s, "오류 단서 (자동 분류, 겹칠 수 있음)", { x, y: 1.5, w, h: 0.3, fontSize: 12, bold: true, color: C.text2 });
  cues.forEach(([k, v, n], i) => {
    const y = 1.9 + i * 0.6;
    text(s, k, { x, y, w: 2.6, h: 0.45, fontSize: 12, valign: "middle" });
    s.addShape(pres.shapes.RECTANGLE, { x: x + 2.65, y: y + 0.1, w: (w - 3.4) * (v / n), h: 0.26, fill: { color: i < 3 ? HEX.accent4 : HEX.accent3 }, line: { width: 0, color: "FFFFFF" }, objectName: nm("bar") });
    text(s, `${v}/${n}`, { x: x + w - 0.7, y, w: 0.7, h: 0.45, fontSize: 12, bold: true, align: "right", valign: "middle" });
  });
  card(s, x, 5.05, w, 1.65);
  text(s, `오탐 ${T.FP}장은 규칙상 정상의 약 8% (q=0.92) 라 대부분 '구조적'. 밝기·테두리 단서는 ${T.FP_border + T.FP_bright}장뿐 → 줄일 곳은 미탐, 특히 작은 결함`,
    { x: x + 0.2, y: 5.1, w: w - 0.4, h: 1.55, fontSize: 12.5, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("여기부터는 Colab 해석 결과입니다. 현재 모델로 제 13개 val을 보면 미탐 36장, 오탐 66장입니다. 오탐은 임계값 규칙상 정상의 약 8%가 들어가는 구조라 대부분 피할 수 없는 몫이고, 테두리나 밝기처럼 뚜렷한 원인이 있는 건 9장뿐이었습니다. 미탐은 절반이 결함 면적 0.5% 미만인 아주 작은 결함이었습니다.");
}

// ================================================================ 14. 해석 2 놓친 불량
{
  const s = content("해석", "해석 2 · 놓친 불량의 모습: 결함은 작고, 점수는 임계값 바로 아래", 3);
  img(s, path.join(FM, "elec04_errors.png"), M - 0.1, 1.4, 8.5, 3.1, "left");
  text(s, "elec_04 · 윗줄 = 미탐 3장, 아랫줄 = 미탐 1장 + 오탐 2장 · 초록 = 정답 결함, + = 맵 최고점, 색 = 맵 ÷ 임계값", { x: M - 0.1, y: 4.5, w: 8.5, h: 0.3, fontSize: 9.5, color: C.accent3 });
  const ft = Object.entries(D.fn_types);
  s.addChart(pres.charts.BAR, [{ name: "미탐", labels: ft.map((r) => r[0]), values: ft.map((r) => r[1]) }],
    { x: M - 0.1, y: 4.85, w: 8.5, h: 1.9, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent4], showValue: true, dataLabelPosition: "outEnd",
      ...chartText, catAxisLabelFontSize: 10, valAxisHidden: true, showLegend: false, showTitle: true, title: `미탐 ${D.n_fn}장의 결함 유형`, titleFontSize: 10,
      titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.75, w = W - M - x;
  [[`${D.fn_area_med}%`, `미탐 결함 면적 중앙값 (전체 불량 ${D.data.area_med}%)`], [`${f3(D.fn_score_med)}`, "미탐 점수 / 임계값 중앙값"],
    [pct(D.fn_near_thr), "미탐 중 점수가 임계값의 90% 이상 (아깝게 놓침)"]].forEach(([b, l], i) => {
    const y = 1.45 + i * 1.3;
    card(s, x, y, w, 1.15);
    text(s, b, { x: x + 0.2, y: y + 0.06, w: w - 0.4, h: 0.6, fontSize: 26, bold: true, color: C.accent4, valign: "middle" });
    text(s, l, { x: x + 0.2, y: y + 0.66, w: w - 0.4, h: 0.45, fontSize: 11 });
  });
  text(s, "→ 엉뚱한 걸 보는 게 아니라 '신호가 약하다'. 해법은 임계값이 아니라 해상도·작은 결함 감도", { x, y: 5.4, w, h: 1.3, fontSize: 13, bold: true, color: C.text2 });
  s.addNotes("놓친 불량을 직접 보면, 결함 면적 중앙값이 0.53%로 전체 불량의 4분의 1 수준입니다. 점수는 임계값의 0.96 정도로 아깝게 못 넘은 경우가 83%입니다. 유형은 조각남과 긁힘이 많습니다. 즉 모델이 엉뚱한 걸 보는 게 아니라 결함 신호 자체가 약하고, 임계값을 낮추면 오탐이 늘기 때문에 해법은 해상도나 작은 결함 감도 쪽이라고 봅니다.");
}

// ================================================================ 15. 해석 3 점수 분포
{
  const s = content("해석", "해석 3 · 점수 분포: 불량 유형별로 보면 임계값 바로 왼쪽에 미탐이 모인다", 3);
  img(s, path.join(FM, "elec_11_scores.png"), M - 0.1, 1.4, 6.15, 4.0);
  img(s, path.join(FM, "med_07_scores.png"), 6.4, 1.4, 6.15, 4.0);
  text(s, "elec_11", { x: M, y: 5.4, w: 5.9, h: 0.3, fontSize: 12, bold: true, align: "center" });
  text(s, "med_07", { x: 6.4, y: 5.4, w: 6.15, h: 0.3, fontSize: 12, bold: true, align: "center" });
  card(s, M, 5.85, W - 2 * M, 0.85);
  text(s, `점 하나 = 사진 하나, 점선 = 임계값, 검은 테두리 = 틀린 판정. elec_11 F1 ${f3(SC.elec_11.F1)} · AUROC ${f3(SC.elec_11.AUROC)} / med_07 F1 ${f3(SC.med_07.F1)} · AUROC ${f3(SC.med_07.AUROC)}. ` +
    "정상(파랑)의 오른쪽 꼬리와 불량(빨강)의 왼쪽 꼬리가 0.9–1.1 에서 겹친다 → F1 이 AUROC 보다 낮은 이유",
    { x: M + 0.25, y: 5.85, w: W - 2 * M - 0.5, h: 0.85, fontSize: 12, color: C.text2, valign: "middle" });
  s.addNotes("점수 분포를 결함 유형별로 그린 그림입니다. 점선이 임계값인데, 정상의 오른쪽 꼬리와 불량의 왼쪽 꼬리가 0.9에서 1.1 사이에서 겹칩니다. 그래서 AUROC는 0.95 가까이 되는데 F1은 0.8대에 머뭅니다. 특정 유형이 몰려서 틀리기보다는 여러 유형이 임계값 근처에 조금씩 걸려 있습니다.");
}

// ================================================================ 16. 해석 4 최근접 정상 칸
{
  const s = content("해석", "해석 4 · 최근접 정상 칸: 불량은 2–3배, 오탐 정상은 1–2배", 3);
  img(s, path.join(FM, "elec04_nearest.png"), M - 0.1, 1.4, 7.0, 3.75, "left");
  text(s, "elec_04 · 윗줄 = 불량 (거리 2.2배), 아랫줄 = 오탐 정상 (1.0배) · 노란 칸 = 맵 최고점 / train 전체에서 가장 가까운 정상 칸",
    { x: M - 0.1, y: 5.15, w: 7.0, h: 0.5, fontSize: 9.5, color: C.accent3 });
  const N = D.nearest;
  s.addChart(pres.charts.BAR, [{ name: "불량", labels: N.map((r) => short(r.category)), values: N.map((r) => r.bad) },
    { name: "오탐 정상", labels: N.map((r) => short(r.category)), values: N.map((r) => (r.fp === null ? 0 : r.fp)) }],
    { x: 7.2, y: 1.4, w: W - M - 7.1, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent4, HEX.accent3], ...chartText,
      catAxisLabelFontSize: 8, valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "t", legendFontSize: 10, showTitle: true,
      title: "최고점 칸 ↔ 최근접 정상 칸 거리 (정상 평균의 배수, 중앙값)", titleFontSize: 10, titleColor: HEX.dk1, objectName: nm("chart") });
  const e07 = N.find((r) => r.category === "elec_07"), e04 = N.find((r) => r.category === "elec_04");
  card(s, 7.2, 5.45, W - M - 7.2, 1.25);
  text(s, `잘 갈리는 곳: elec_04 ${e04.bad} vs ${e04.fp}. 안 갈리는 곳: elec_07 ${e07.bad} vs ${e07.fp} → 기판 인쇄·부품 배치가 다양해 '처음 보는 정상'도 불량만큼 멀다`,
    { x: 7.4, y: 5.5, w: W - M - 7.6, h: 1.15, fontSize: 11.5, bold: true, color: C.text2, valign: "middle" });
  text(s, "elec_10 은 오탐이 없어 막대 없음", { x: M, y: 5.75, w: 6.5, h: 0.3, fontSize: 10, color: C.accent3 });
  s.addNotes("PatchCore는 칸마다 가장 가까운 정상 칸까지의 거리로 판단하니까, 실제로 train 전체에서 가장 가까운 정상 칸을 찾아 비교했습니다. 불량의 최고점 칸은 정상끼리 보통 거리의 2배에서 3배 떨어져 있었고, 오탐이 된 정상은 1에서 2배였습니다. elec_04는 2.0 대 1.2로 잘 갈리지만, elec_07은 2.1 대 2.1로 거의 같습니다. 기판은 인쇄와 부품 배치가 다양해서 처음 보는 정상도 불량만큼 멀게 보이는 것입니다.");
}

// ================================================================ 17. 해석 5 LIME · Grad-CAM
{
  const T = D.explain_tot;
  const s = content("해석", "해석 5 · LIME: 맞힌 불량은 결함 때문에 점수가 올랐다", 3);
  img(s, path.join(FM, "elec04_lime.png"), M - 0.1, 1.4, 7.6, 3.75, "left");
  text(s, "elec_04 · 사진 · 채운 정상 · LIME (빨강 = 정상으로 바꾸면 점수가 떨어지는 영역) · 모델 맵. 윗줄 맞힌 불량, 아랫줄 놓친 불량",
    { x: M - 0.1, y: 5.15, w: 7.6, h: 0.5, fontSize: 9.5, color: C.accent3 });
  const x = 8.3, w = W - M - x;
  [[`${T.lime_tp_yes}/${T.lime_tp_n}`, "맞힌 불량: 점수를 가장 올린 영역이 결함", C.accent1],
    [`${T.lime_fn_yes}/${T.lime_fn_n}`, "놓친 불량: 결함 영역이 1위인 경우", C.accent4],
    [`${T.cam_yes}/${T.cam_n}`, "Grad-CAM 최고점이 결함 위 → 거리 기반 모델엔 안 맞아 보조로만", C.accent3],
    [`${pct(T.peak_in)}`, `맵 최고점이 결함 안 (팀원 카테고리 ${pct(D.peak_in_other)})`, C.accent5]].forEach(([b, l, col], i) => {
    const y = 1.45 + i * 1.12;
    card(s, x, y, w, 1.0);
    text(s, b, { x: x + 0.2, y, w: 1.45, h: 1.0, fontSize: 22, bold: true, color: col, valign: "middle" });
    text(s, l, { x: x + 1.7, y, w: w - 1.85, h: 1.0, fontSize: 11.5, valign: "middle" });
  });
  card(s, M, 5.75, W - 2 * M, 0.95);
  text(s, "판단: 맞힌 불량은 결함을 보고 맞혔다 (지름길 아님). 놓친 불량은 결함이 신호를 거의 못 냄 → 해석 1·2 의 '작은 결함'과 같은 결론",
    { x: M + 0.25, y: 5.75, w: W - 2 * M - 0.5, h: 0.95, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
  s.addNotes("마지막 해석은 LIME입니다. 사진을 40개 정도 조각으로 나누고, 조각을 정상 사진으로 바꿔 가며 점수가 얼마나 떨어지는지 봤습니다. 맞힌 불량은 26장 중 24장에서 점수를 가장 올린 조각이 결함이었습니다. 놓친 불량은 17장 중 6장뿐이어서, 결함 신호 자체가 약했다는 앞의 결론과 같습니다. Grad-CAM은 거리 기반 모델에 잘 맞지 않아 51%로 보조 근거로만 썼고, 맵 최고점이 결함 안에 있는 비율은 81%로 팀원 카테고리보다 높았습니다.");
}

// ================================================================ 18. 결과
pres.addSection({ title: "결과" });
{
  const s = content("결과", `결과: ${f3(MEAN.base)} → ${f3(MEAN.cur)}, 바닥이던 elec_04·11·med_07 이 가장 많이 올랐다`, 4);
  s.addChart(pres.charts.BAR, [{ name: "baseline", labels: CATS.map(short), values: CATS.map((c) => SC[c].base) },
    { name: "현재", labels: CATS.map(short), values: CATS.map((c) => SC[c].cur) }],
    { x: M - 0.1, y: 1.45, w: 7.7, h: 5.3, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent3, HEX.accent1], ...chartText,
      catAxisLabelFontSize: 10, valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", showValue: true,
      dataLabelFormatCode: "0.00", dataLabelFontSize: 7, dataLabelPosition: "outEnd", showLegend: true, legendPos: "t", showTitle: true,
      title: "최종 점수 = mean(fold밖 F1, AUROC, AUPRO)", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
  const x = 8.4, w = W - M - x;
  [["F1", MEAN.bF1, MEAN.F1], ["AUROC", MEAN.bAUROC, MEAN.AUROC], ["AUPRO", MEAN.bAUPRO, MEAN.AUPRO], ["최종", MEAN.base, MEAN.cur]].forEach(([k, a, b], i) => {
    const y = 1.5 + i * 0.9;
    card(s, x, y, w, 0.78, i === 3 ? C.text2 : C.background2);
    const col = i === 3 ? C.background1 : C.text1;
    text(s, k, { x: x + 0.2, y, w: 1.0, h: 0.78, fontSize: 14, bold: true, valign: "middle", color: col });
    text(s, `${f3(a)} → ${f3(b)}`, { x: x + 1.1, y, w: 1.9, h: 0.78, fontSize: 14, valign: "middle", color: col });
    text(s, sg(b - a), { x: x + 2.95, y, w: w - 3.15, h: 0.78, fontSize: 16, bold: true, align: "right", valign: "middle", color: i === 3 ? C.accent2 : C.accent1 });
  });
  const up = [...CATS].sort((a, b) => (SC[b].cur - SC[b].base) - (SC[a].cur - SC[a].base)).slice(0, 3);
  text(s, `많이 오른 곳: ${up.map((c) => `${c} ${sg(SC[c].cur - SC[c].base)}`).join(" · ")}. 가장 많이 오른 지표는 F1 = 정상·불량 꼬리 겹침이 줄었다`,
    { x, y: 5.35, w, h: 1.35, fontSize: 12.5, bold: true, color: C.text2 });
  s.addNotes("결과입니다. 13개 평균이 0.830에서 0.926으로 올랐고, 세 지표 중 F1이 가장 많이 올랐습니다. 가장 낮았던 elec_04, elec_11, med_07이 가장 많이 올라서 카테고리 간 차이도 줄었습니다.");
}

// ================================================================ 19. 정리
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "결과" });
  s.addText("정리: 옵션보다 특징, 숫자보다 근거, 그리고 남은 건 작은 결함", { placeholder: "title" });
  const take = [
    ["옵션보다 특징", "114번의 옵션 탐색이 움직이지 않을 때 '특징이 문제'로 판단을 바꿨고, 백본 교체가 오른 폭의 대부분을 설명"],
    ["원인을 보고 고치기", "elec_04 의 맵에 뚫린 구멍에서 전경 마스크를 찾음. 백본이 바뀌면 옛 옵션도 다시 확인 (elec_11 top 되돌림)"],
    ["우연 걸러내기", "임계값은 50번 재배정 + 기준으로 elec_10 하나만. med_06 (86%) 처럼 아까워도 기준을 지킴"],
    ["근거 확인", "LIME 24/26, 최고점 81%: 결함을 보고 맞힘. 미탐은 면적 0.5% 안팎의 작은 결함, 점수는 임계값 바로 아래"],
  ];
  take.forEach(([h, b], i) => {
    const y = 1.5 + i * 0.95;
    dot(s, M, y + 0.1, String(i + 1), C.accent2, 0.5, 16);
    text(s, h, { x: M + 0.75, y, w: 3.0, h: 0.7, fontSize: 17, bold: true, color: C.background1, valign: "middle" });
    text(s, b, { x: M + 3.8, y, w: 8.3, h: 0.7, fontSize: 13, color: C.background2, valign: "middle" });
  });
  text(s, "다음에 해 볼 것", { x: M, y: 5.4, w: 6, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
  text(s, "작은 결함: 2배 해상도(hires)를 elec 에 · elec_05 전경·top 설정을 채택 기준으로 다시 검증 · elec_07 처럼 정상 다양성이 큰 곳은 비슷한 정상끼리 묶은 은행 · med_07↔med_04 라우팅 혼동 줄이기",
    { x: M, y: 5.85, w: W - 2 * M, h: 0.9, fontSize: 13, color: C.background2 });
  s.addNotes("정리하면, 옵션보다 특징이 중요했고, 맵을 직접 열어 원인을 찾았고, 임계값처럼 좋아 보이는 개선은 반복 검증으로 걸렀고, 마지막으로 LIME과 최근접 칸으로 모델이 결함을 보고 판단한다는 근거를 확인했습니다. 남은 과제는 작은 결함입니다. 고해상도 옵션을 전자부품에 적용해 보고, elec_05 설정도 다시 검증할 계획입니다. 질문 받겠습니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
