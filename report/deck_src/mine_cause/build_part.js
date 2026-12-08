// 내 파트 (elec_01–11, med_06, med_07) 원인별 발표. 팀원 PDF 형식(아이보리 바탕, 남색 제목+왼쪽 막대, 주황 소제목, 청록 표)에 맞춤.
// node build_part.js out.pptx <deck4 폴더> <report/fig_mine> <report/fig2>
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const [OUT, DIR, FM, F2] = process.argv.slice(2);
const FG = path.join(DIR, "fig");
const D = JSON.parse(fs.readFileSync(path.join(DIR, "part.json"), "utf-8"));
const CATS = D.cats;

const THEME = {
  name: "Ivory Blue", headFontFace: "Noto Sans KR", bodyFontFace: "Noto Sans KR",
  colors: { dk1: "111111", lt1: "FFFFFF", dk2: "4A6586", lt2: "F6F5F1", accent1: "0D7C7B", accent2: "B75540", accent3: "647078",
    accent4: "4A6586", accent5: "9AA3AB", accent6: "3B82C4", hlink: "0D7C7B", folHlink: "4A6586" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "담당 13개 카테고리: 원인별 진단과 해결";
pres.author = "장서연";
const C = pres.SchemeColor;
const W = 13.333, M = 0.55;
const f3 = (v) => Number(v).toFixed(3);
const f2 = (v) => Number(v).toFixed(2);
const sg = (v, d = 3) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);
const pct = (a, b) => `${Math.round((100 * a) / b)}%`;

// ---------------------------------------------------------------- 레이아웃 (팀원 PDF: 왼쪽 위 남색 막대 + 남색 굵은 제목 + 오른쪽 아래 쪽번호)
pres.defineSlideMaster({
  title: "PART", background: { color: C.background2 }, margin: [0.4, 0.5, 0.5, 0.5],
  objects: [
    { rect: { x: 0, y: 0, w: 0.19, h: 1.16, fill: { color: C.text2 }, line: { color: C.text2, width: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.28, w: W - 2 * M, h: 0.75, fontSize: 28, bold: true, align: "left",
        color: C.text2, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - 0.95, y: 6.78, w: 0.5, h: 0.32, fontSize: 14, color: HEX.dk1, align: "right" },
});

// ---------------------------------------------------------------- 도우미
let nObj = 0;
const nm = (s) => `${s}_${++nObj}`;
// 발표 대본 (script.json) 이 있으면 노트를 그것으로 씀
const SCRIPT = fs.existsSync(path.join(DIR, "script.json")) ? JSON.parse(fs.readFileSync(path.join(DIR, "script.json"), "utf-8")) : null;
let nSlide = 0;
function slide(title, notes) {
  const s = pres.addSlide({ masterName: "PART", sectionTitle: "장서연 파트" });
  s.addText(title, { placeholder: "title" });
  const sc = SCRIPT && SCRIPT[nSlide++];
  if (sc) s.addNotes(`[${sc.time}] ${sc.script}

강조: ${sc.point}`);
  else if (notes) s.addNotes(notes);
  return s;
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top", objectName: nm("text"), ...o });
}
const sub = (s, t, x, y, w, o = {}) => text(s, t, { x, y, w, h: 0.36, fontSize: 15, bold: true, color: C.accent2, valign: "middle", ...o });
const cap = (s, t, x, y, w, o = {}) => text(s, t, { x, y, w, h: 0.3, fontSize: 11.5, color: C.accent3, ...o });
function bullets(s, items, x, y, w, h, fs = 14.5) {
  const runs = items.map((t, i) => {
    const arrow = t.startsWith("→");
    return { text: t, options: { bullet: arrow ? false : { indent: 14 }, indentLevel: arrow ? 1 : 0, breakLine: i < items.length - 1,
      paraSpaceAfter: 7 } };
  });
  s.addText(runs, { isTextBox: true, x, y, w, h, margin: 0, fontSize: fs, color: C.text1, valign: "top", objectName: nm("bullets") });
}
function pngSize(p) {
  const b = fs.readFileSync(p);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
// 흰 바탕 그림 (팀원 PDF 처럼 그림 뒤에 흰 판)
function img(s, p, x, y, w, h, align = "center") {
  const [pw, ph] = pngSize(p);
  let iw = w, ih = (w * ph) / pw;
  if (ih > h) { ih = h; iw = (h * pw) / ph; }
  const ix = align === "left" ? x : align === "right" ? x + w - iw : x + (w - iw) / 2;
  const iy = y + (h - ih) / 2;
  s.addShape(pres.shapes.RECTANGLE, { x: ix - 0.06, y: iy - 0.06, w: iw + 0.12, h: ih + 0.12, fill: { color: C.background1 },
    line: { color: C.background1, width: 0 }, objectName: nm("imgbg") });
  s.addImage({ path: p, x: ix, y: iy, w: iw, h: ih, objectName: nm("img"), altText: path.basename(p, ".png") });
  return { x: ix, y: iy, w: iw, h: ih };
}
// 청록 머리 표 (팀원 PDF 표)
function table(s, rows, x, y, w, colW, o = {}) {
  const fs_ = o.fontSize || 12.5;
  const body = rows.map((r, i) => r.map((v, j) => {
    const cell = typeof v === "object" && v !== null ? v : { text: String(v) };
    const head = i === 0;
    return { text: cell.text, options: { bold: head || cell.bold, color: head ? C.background1 : cell.color || C.text1,
      fill: { color: head ? C.accent1 : i % 2 === 0 ? "F4F5F6" : "FFFFFF" }, align: j === 0 || o.left ? "left" : "center", valign: "middle",
      fontSize: fs_, margin: [3, 6, 3, 6] } };
  }));
  s.addTable(body, { x, y, w, colW, rowH: o.rowH || 0.36, border: { type: "solid", pt: 0.75, color: "E2E2E2" }, objectName: nm("table") });
}
function bignum(s, t, c, x, y, w = 5) {
  text(s, t, { x, y, w, h: 0.75, fontSize: 34, bold: true, color: C.accent1, valign: "middle" });
  text(s, c, { x, y: y + 0.75, w, h: 0.3, fontSize: 11.5, color: C.text1 });
}
const chartText = () => ({ catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent3, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
  dataLabelFontSize: 9, legendFontSize: 11, dataLabelColor: HEX.dk1, valGridLine: { color: "E4E2DC", size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, titleFontSize: 12, titleColor: HEX.accent3, showTitle: true });
function chartBg(s, x, y, w, h) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: C.background1 }, line: { color: C.background1, width: 0 }, objectName: nm("chartbg") });
}

const SC = D.score, MEAN = D.mean, EX = D.explain_tot, EM = D.errmap, ET = D.errmap_tot;
const DN = D.dino, DM = D.dino_mean, TH = D.thr, AB = D.ablate;
const fig = (n) => path.join(FG, n);
const csv1 = (n) => {
  const [h, v] = fs.readFileSync(fig(n), "utf-8").trim().split(/\r?\n/);
  const hs = h.split(","), vs = v.split(",");
  return Object.fromEntries(hs.map((k, i) => [k, isNaN(+vs[i]) ? vs[i] : +vs[i]]));
};

// ================================================================ 00 담당 13개
pres.addSection({ title: "장서연 파트" });
{
  const s = slide("00  담당 13개: elec_01–11 · med_06 · med_07",
    `제가 맡은 건 전자부품 11개와 의약품 2개, 모두 13개 카테고리입니다. 왼쪽은 카테고리마다 정상 한 장과 불량 한 장이고, 하늘색 선이 정답 결함입니다. 결함 대부분이 사진 면적의 몇 퍼센트밖에 안 되는 작은 결함입니다. 오른쪽은 처음 모델과 최종 모델의 최종 점수로, 13개 평균이 ${f3(MEAN.base)}에서 ${f3(MEAN.cur)}이 됐습니다. 이제 무엇을 틀렸는지 진단하고, 원인별로 어떻게 고쳤는지 말씀드리겠습니다.`);
  img(s, path.join(FM, "samples.png"), 0.45, 1.35, 7.5, 5.05, "left");
  cap(s, "카테고리마다 위: 정상, 아래: 불량 (하늘색 = 정답 결함, 결함 종류 · 면적 %)", 0.45, 6.5, 7.5);
  const order = [...CATS].reverse();
  chartBg(s, 8.2, 1.35, 4.6, 4.1);
  s.addChart(pres.charts.BAR, [{ name: "처음 모델", labels: order, values: order.map((c) => SC[c].base) },
    { name: "최종 모델", labels: order, values: order.map((c) => SC[c].cur) }], {
    x: 8.25, y: 1.4, w: 4.5, h: 4.0, barDir: "bar", barGapWidthPct: 45, chartColors: [HEX.accent5, HEX.accent1], ...chartText(),
    title: "최종 점수 (F1 · AUROC · AUPRO 평균)", valAxisMinVal: 0.5, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0",
    catAxisLabelFontSize: 9.5, showLegend: true, legendPos: "b", legendFontSize: 10, objectName: nm("chart") });
  bignum(s, `${f3(MEAN.base)} → ${f3(MEAN.cur)}`, "13개 평균 최종 점수 (처음 모델 → 최종 모델)", 8.3, 5.6, 4.5);
}

// ================================================================ 01 진단 · 오류 지도
{
  const s = slide(`01  진단 · 오류 지도: 미탐 ${EX.FN}장 · 오탐 ${EX.FP}장`,
    `최종 모델이 val에서 틀린 사진을 원인 단서별로 나눴습니다. 미탐 ${EX.FN}장 중 ${ET.FN_tiny}장은 결함 면적이 사진의 0.5%도 안 되는 작은 결함이고, ${ET.FN_out}장은 맵의 최고점이 결함 밖에 찍혔습니다. 오탐 ${EX.FP}장은 거의 전부인 ${ET.FP_none}장이 테두리나 밝기 같은 단서가 없는 정상이었습니다. 즉 미탐은 결함이 작거나 엉뚱한 곳을 본 문제, 오탐은 임계값 바로 위에 걸린 정상의 문제입니다.`);
  const order = [...CATS].reverse();
  const opt = (title) => ({ barDir: "bar", barGrouping: "stacked", barGapWidthPct: 40, ...chartText(), title, showLegend: true, legendPos: "b",
    legendFontSize: 10, catAxisLabelFontSize: 9.5, showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: "0;;;", dataLabelColor: "FFFFFF",
    dataLabelFontSize: 8.5, valAxisLabelFormatCode: "0" });
  chartBg(s, 0.45, 1.35, 4.3, 4.75);
  s.addChart(pres.charts.BAR, [
    { name: "작은 결함 (<0.5%)", labels: order, values: order.map((c) => EM[c].FN_tiny) },
    { name: "최고점이 결함 밖", labels: order, values: order.map((c) => EM[c].FN_out) },
    { name: "기타", labels: order, values: order.map((c) => EM[c].FN_border + EM[c].FN_bright + EM[c].FN_none) },
  ], { x: 0.5, y: 1.4, w: 4.2, h: 4.65, chartColors: [HEX.accent2, "E0A08F", HEX.accent5], ...opt(`미탐 ${EX.FN}장 (불량을 정상으로)`), objectName: nm("chart") });
  chartBg(s, 4.95, 1.35, 4.3, 4.75);
  s.addChart(pres.charts.BAR, [
    { name: "최고점이 테두리", labels: order, values: order.map((c) => EM[c].FP_border) },
    { name: "밝기 이탈", labels: order, values: order.map((c) => EM[c].FP_bright) },
    { name: "단서 없음", labels: order, values: order.map((c) => EM[c].FP_none) },
  ], { x: 5.0, y: 1.4, w: 4.2, h: 4.65, chartColors: [HEX.accent4, HEX.accent6, HEX.accent5], ...opt(`오탐 ${EX.FP}장 (정상을 불량으로)`), objectName: nm("chart") });
  table(s, [["단서", "미탐", "오탐"],
    ["작은 결함 (<0.5%)", { text: String(ET.FN_tiny), bold: true, color: C.accent2 }, "–"],
    ["최고점이 결함 밖", String(ET.FN_out), "–"],
    ["최고점이 테두리", String(ET.FN_border), String(ET.FP_border)],
    ["밝기 이탈", String(ET.FN_bright), String(ET.FP_bright)],
    ["단서 없음", String(ET.FN_none), { text: String(ET.FP_none), bold: true, color: C.accent2 }],
    [{ text: "합계", bold: true }, { text: String(EX.FN), bold: true }, { text: String(EX.FP), bold: true }]],
    9.5, 1.45, 3.35, [1.75, 0.8, 0.8], { fontSize: 11.5, rowH: 0.34 });
  bullets(s, [`미탐의 ${pct(ET.FN_tiny, EX.FN)}가 작은 결함`, `오탐의 ${pct(ET.FP_none, EX.FP)}는 단서 없음`, "→ 임계값 근처의 정상"], 9.5, 4.15, 3.4, 1.4, 13.5);
  cap(s, "val 기준, explain.zip (Colab 에서 CONFIGS 그대로 재학습, 임계값 q=0.92 · elec_10 만 F1 최적). 단서가 여럿이면 표의 위쪽 하나만 셈", 0.45, 6.25, 12.4);
}

// ================================================================ 01 진단 · 미탐
{
  const s = slide("01  진단 · 미탐: 결함이 작거나, 최고점이 결함 밖",
    `놓친 불량 예시입니다. 윗줄은 작은 결함으로, 결함이 32×32 격자의 몇 칸밖에 안 되고 맵에서도 주변보다 크게 튀지 않습니다. 아랫줄은 맵의 최고점, 흰 십자가 결함이 아닌 다른 곳에 찍힌 경우입니다. 이 경우 이미지 점수가 결함이 아니라 다른 정상 부위로 정해지기 때문에 임계값을 넘지 못합니다. 놓친 ${EX.FN}장 중 ${D.fn_bins[0]}장은 점수가 임계값의 0.95배 이상으로 아슬아슬하게 놓쳤습니다.`);
  img(s, fig("fn_gallery.png"), 0.45, 1.3, 12.4, 4.6);
  cap(s, "왼쪽: 사진 + 정답 결함(하늘색) · 오른쪽: 이상 맵 (색 = 맵 ÷ 임계값, 0~1.5) · + = 맵 최고점", 0.45, 5.98, 12.4);
  bullets(s, [`작은 결함: 결함 면적 중앙값 ${D.fn_area_med}% (미탐 전체). 한 칸(8×8px)은 사진의 0.1%`,
    `최고점이 결함 밖: 점수가 결함이 아닌 다른 정상 부위로 정해짐 (${EX.FN_outside}장, 작은 결함과 겹치는 것 포함)`,
    `놓친 ${EX.FN}장 중 ${D.fn_bins[0]}장은 점수/임계값 0.95~1.0 → 아슬아슬하게 놓침`], 0.55, 6.3, 12.3, 0.9, 13.5);
}

// ================================================================ 01 진단 · 오탐
{
  const s = slide("01  진단 · 오탐: 대부분 임계값 바로 위의 정상",
    `13개 카테고리의 val 사진을 점수 ÷ 임계값으로 한 줄에 놓았습니다. 회색이 정상, 파랑이 불량, 주황 테두리가 틀린 사진입니다. 틀린 사진은 거의 다 점선 바로 옆, 0.9에서 1.1 사이에 몰려 있습니다. 오른쪽처럼 오탐 ${EX.FP}장 중 ${D.fp_bins[0]}장은 임계값을 5%도 안 넘었습니다. 그래서 오탐은 맵이 엉뚱한 걸 크게 잡은 게 아니라 정상 점수의 꼬리가 임계값을 살짝 넘은 문제이고, 원인 4 임계값에서 다룹니다.`);
  img(s, fig("strip.png"), 0.45, 1.3, 6.6, 5.45, "left");
  const lab = ["1.00–1.05", "1.05–1.10", "1.10–1.20", "1.20 이상"];
  const fpv = [D.fp_bins[0], D.fp_bins[1], D.fp_bins[2], D.fp_bins[3] + D.fp_bins[4]];
  chartBg(s, 7.35, 1.35, 5.5, 2.75);
  s.addChart(pres.charts.BAR, [{ name: "오탐", labels: lab, values: fpv }], {
    x: 7.4, y: 1.4, w: 5.4, h: 2.65, barDir: "col", barGapWidthPct: 50, chartColors: [HEX.accent2], ...chartText(),
    title: `오탐 ${EX.FP}장의 점수 ÷ 임계값`, showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, showLegend: false,
    valAxisHidden: true, valGridLine: { style: "none" }, objectName: nm("chart") });
  const fnl = ["0.95–1.00", "0.90–0.95", "0.80–0.90", "0.80 미만"];
  chartBg(s, 7.35, 4.25, 5.5, 2.5);
  s.addChart(pres.charts.BAR, [{ name: "미탐", labels: fnl, values: [...D.fn_bins] }], {
    x: 7.4, y: 4.3, w: 5.4, h: 2.4, barDir: "col", barGapWidthPct: 50, chartColors: [HEX.accent6], ...chartText(),
    title: `미탐 ${EX.FN}장의 점수 ÷ 임계값`, showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, showLegend: false,
    valAxisHidden: true, valGridLine: { style: "none" }, objectName: nm("chart") });
  cap(s, "회색 = 정상 · 파랑 = 불량 · 주황 원 = 틀린 판정 · 분홍 띠 = 0.9~1.1", 0.45, 6.82, 6.6);
}

// ================================================================ 02 원인 1: 특징 부족 (백본)
{
  const s = slide("02  원인 1: 특징 부족 - ResNet18 → DINOv2",
    `가장 큰 원인은 특징 자체였습니다. ResNet18은 질감은 보지만 인쇄 글자, 반사, 부품 모양 같은 의미를 구분하지 못해서 정상끼리도 거리가 멀었습니다. 옵션은 그대로 두고 특징 추출기만 DINOv2 ViT-S/14로 바꿨습니다. 8번째 블록은 국소 질감, 12번째 블록은 부품 수준의 의미를 담아서 둘을 이어 붙였고, 입력을 448로 해서 ResNet과 같은 32×32 칸 맵을 얻었습니다. 13개 모두 AUROC가 올랐고 평균 AUROC는 ${f3(DM.a0)}에서 ${f3(DM.a1)}, AUPRO는 ${f3(DM.p0)}에서 ${f3(DM.p1)}이 됐습니다.`);
  chartBg(s, 0.45, 1.35, 7.7, 4.6);
  s.addChart(pres.charts.BAR, [{ name: "ResNet18", labels: CATS, values: CATS.map((c) => DN[c].a0) },
    { name: "DINOv2 (8+12 블록)", labels: CATS, values: CATS.map((c) => DN[c].a1) }], {
    x: 0.5, y: 1.4, w: 7.6, h: 4.5, barDir: "col", barGapWidthPct: 40, chartColors: [HEX.accent5, HEX.accent1], ...chartText(),
    title: "이미지 AUROC (옵션은 같고 특징만 바꿈)", valAxisMinVal: 0.6, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0",
    catAxisLabelFontSize: 9, catAxisLabelRotate: -45, showLegend: true, legendPos: "b", objectName: nm("chart") });
  table(s, [["13개 평균", "ResNet18", "DINOv2"], ["AUROC", f3(DM.a0), { text: f3(DM.a1), bold: true }],
    ["AUPRO", f3(DM.p0), { text: f3(DM.p1), bold: true }], ["AUROC 오른 개수", "", { text: `${CATS.filter((c) => DN[c].a1 > DN[c].a0).length} / 13`, bold: true }]],
    8.5, 1.45, 4.35, [1.75, 1.3, 1.3]);
  bullets(s, ["ResNet18: 질감만 보고 인쇄 글자·반사·부품 모양을 구분 못 함 → 정상끼리도 멂",
    "8번째 블록 = 국소 질감, 12번째 = 부품의 의미 → 이어 붙여 768차원",
    "14px 패치 × 32 = 448 입력 → ResNet 과 같은 32×32 칸 맵",
    `기여도: 백본만 되돌리면 13개 평균 ${sg(-D.bb_mean)} (가장 큰 원인)`], 8.5, 3.15, 4.35, 2.9, 13.5);
  cap(s, "AUROC · AUPRO 는 val 기준. 기여도 = 지금 설정에서 그 옵션만 기본값으로 되돌렸을 때 최종 점수가 떨어지는 양", 0.45, 6.1, 12.4);
}

// ================================================================ 02 원인 1: 맵 (elec_11)
{
  const st = D.cause.bb;
  const s = slide("02  원인 1: 특징 부족 - 맵으로 보면 (elec_11)",
    `가장 크게 바뀐 elec_11에서 같은 사진을 두 백본으로 비교했습니다. 왼쪽은 ResNet18이 놓쳤던 불량인데, DINOv2에서는 결함 위에 점수가 모여 임계값을 넘습니다. 오른쪽은 ResNet18이 오탐하던 정상으로, DINOv2에서는 인쇄 글자와 반사가 정상으로 처리됩니다. elec_11 미탐은 ${st.FN_before}장에서 ${st.FN_after}장으로 줄었고, 백본 기여도는 ${sg(AB.elec_11.backbone)}로 13개 중 가장 큽니다.`);
  sub(s, `놓쳤던 불량 → 잡음 (미탐 ${st.FN_before} → ${st.FN_after})`, 0.45, 1.3, 6.1);
  img(s, path.join(F2, "cause_bb.png"), 0.45, 1.75, 6.1, 4.65);
  sub(s, "오탐이던 정상 → 정상 판정", 6.8, 1.3, 6.1);
  img(s, path.join(F2, "cause_bbfp.png"), 6.8, 1.75, 6.1, 4.65);
  cap(s, `행마다 같은 사진: 사진 · ResNet18 맵 · DINOv2 맵 (색 = 맵 ÷ 임계값). elec_11 불량 ${st.n_bad}장 · 정상 ${st.n_good}장, 오탐 수는 ${st.FP_before} → ${st.FP_after}`, 0.45, 6.5, 12.4, { align: "center" });
}

// ================================================================ 02 원인 2: 전경 마스크 (elec_04)
{
  const st = D.cause.fg;
  const s = slide("02  원인 2: 전경 마스크가 어두운 결함을 지움 - elec_04",
    `백본을 바꿔도 elec_04만 낮게 남았습니다. 놓친 불량의 맵을 보니 결함 자리가 0으로 비어 있었습니다. 검은 인덕터 몸체 위의 어두운 결함이 전경 마스크의 밝기 문턱 20 아래라서 배경으로 잘린 것입니다. 문턱을 12로 낮추자 결함 자리에 다시 점수가 생겼습니다. 마스크를 아예 끄면 배경 잡음이 오탐이 되기 때문에 낮추는 쪽을 택했고, 이어서 드문 정상 보정까지 더해 elec_04는 ${f3(SC.elec_04.base)}에서 ${f3(SC.elec_04.cur)}이 됐습니다.`);
  sub(s, "전경 문턱 20 (전) → 12 (후): 결함 자리의 0 이 사라짐", 0.45, 1.3, 6.8);
  img(s, path.join(F2, "cause_fg.png"), 0.45, 1.75, 6.3, 4.95, "left");
  table(s, [["elec_04", "전 (fg_thr 20)", "후 (fg_thr 12)"], ["미탐", String(st.FN_before), { text: String(st.FN_after), bold: true }],
    ["오탐", String(st.FP_before), String(st.FP_after)], ["기여도 (전경)", "", { text: sg(AB.elec_04.foreground), bold: true }]],
    7.25, 1.45, 5.6, [2.0, 1.8, 1.8]);
  bullets(s, ["원인: 검은 몸체 위의 어두운 결함이 밝기 문턱 아래 → 배경으로 잘려 맵이 0",
    "해결: fg_thr 20 → 12 (elec_04, elec_05)",
    "마스크를 아예 끄면(fg_thr=None) 배경 잡음이 오탐 → 13개 중 11개 하락",
    "→ 끄기가 아니라 '낮추기'"], 7.25, 3.2, 5.6, 2.2, 14);
  bignum(s, `${f3(SC.elec_04.base)} → ${f3(SC.elec_04.cur)}`, "elec_04 최종 점수 (처음 모델 → 최종 모델)", 7.3, 5.45, 5.5);
}

// ================================================================ 02 원인 3: 드문 정상 · 넓은 결함
{
  const dm = csv1("cause_density_elec04b.csv"), tp = csv1("cause_top_elec07.csv");
  const s = slide("02  원인 3: 드문 정상 · 넓은 결함 - density · top",
    `남은 오류 중 두 가지는 카테고리별로 고쳤습니다. 왼쪽 elec_04는 학습 정상에 드물게 나오는 방향과 부위가 메모리와 멀어서 정상 점수의 꼬리가 길었고, 그만큼 임계값이 높아 결함을 놓쳤습니다. 이웃이 드문 정상 칸의 거리를 덜 세게 보는 density 0.5와 view_k 3을 넣자 정상 꼬리가 줄어 미탐이 ${dm.FN_before}장에서 ${dm.FN_after}장이 됐습니다. med_07에도 같은 density를 넣었습니다. 오른쪽 elec_07은 넓은 결함인데 맵 상위 1%만 보면 결함 점수가 충분히 오르지 않아, 상위 5%를 평균하는 top 0.05로 점수를 올렸습니다. 다만 elec_05에서는 top 0.05의 기여도가 음수로 나와 다시 볼 후보입니다.`);
  sub(s, `elec_04 · density: 미탐 ${dm.FN_before} → ${dm.FN_after}`, 0.45, 1.3, 4.3, { fontSize: 14 });
  img(s, fig("cause_density_elec04b.png"), 0.45, 1.72, 4.3, 3.9, "left");
  sub(s, "elec_07 · top 0.05: 넓은 결함 점수 ↑", 4.95, 1.3, 4.3, { fontSize: 14 });
  img(s, fig("cause_top_elec07.png"), 4.95, 1.72, 4.3, 3.9, "left");
  table(s, [["기여도", "옵션", "값"],
    ["elec_04", "density+view_k", { text: sg(AB.elec_04.rare_normal), bold: true }],
    ["med_07", "density", { text: sg(AB.med_07.rare_normal), bold: true }],
    ["elec_07", "top 0.05", { text: sg(AB.elec_07.wide_defect), bold: true }],
    ["elec_05", "top 0.05", { text: sg(AB.elec_05.wide_defect), bold: true, color: C.accent2 }]],
    9.5, 1.75, 3.35, [0.95, 1.45, 0.95], { fontSize: 11.5, rowH: 0.34 });
  table(s, [["옵션", "하는 일"], ["density", "이웃이 드문 정상 칸의 거리를 덜 세게"], ["top", "맵 상위 몇 %를 평균해 이미지 점수로"]],
    9.5, 3.85, 3.35, [0.95, 2.4], { fontSize: 11.5, rowH: 0.4, left: true });
  bullets(s, ["드문 정상: 드물게 나오는 정상이 메모리와 멀어 정상 점수 꼬리 ↑ → 임계값 ↑ → 결함을 놓침. density 로 보정 (elec_04, med_07)",
    `넓은 결함: 상위 1% 만으로는 점수가 덜 오름 → 상위 5% 평균 (top 0.05). elec_07 미탐 ${tp.FN_before} → ${tp.FN_after}`,
    `elec_05 의 top 0.05 는 기여도 ${sg(AB.elec_05.wide_defect)} → 다시 볼 후보 (채택 기준 재검증 전)`], 0.55, 5.9, 12.3, 1.0, 13.5);
}

// ================================================================ 02 원인 4: 임계값
{
  const order = CATS;
  const pass = order.map((c) => (c === "elec_10" ? TH[c].d : 0));
  const fail = order.map((c) => (c === "elec_10" ? 0 : TH[c].d));
  const s = slide("02  원인 4: 임계값 - 카테고리별 최적값은 elec_10 만 통과",
    `오탐 대부분이 임계값 근처였기 때문에, 카테고리마다 F1이 가장 높은 임계값을 따로 정하는 방법을 시험했습니다. 막대는 공통 규칙 q=0.92 대비 fold-out 최종 점수 차이이고, 괄호는 fold를 50번 다시 나눴을 때 이긴 비율입니다. 채택 기준은 +0.01 이상이면서 90% 이상 이기는 것인데, elec_10만 +0.044, 98%로 통과했습니다. med_06은 +0.014지만 86%라 탈락했고, 나머지는 오히려 손해였습니다. val 사진 몇 장에 맞춘 임계값은 새 사진에서 흔들린다는 뜻입니다.`);
  chartBg(s, 0.45, 1.35, 7.9, 4.85);
  s.addChart(pres.charts.BAR, [{ name: "채택 (기준 통과)", labels: order.map((c) => `${c} (${Math.round(TH[c].win * 100)}%)`), values: pass },
    { name: "기준 미달", labels: order.map((c) => `${c} (${Math.round(TH[c].win * 100)}%)`), values: fail }], {
    x: 0.5, y: 1.4, w: 7.8, h: 4.75, barDir: "col", barGrouping: "stacked", barGapWidthPct: 45, chartColors: [HEX.accent1, HEX.accent5], ...chartText(),
    title: "공통 q=0.92 대비 최종 점수 차 (괄호 = 50번 중 이긴 비율)", catAxisLabelFontSize: 8.5,
    catAxisLabelRotate: -45, valAxisLabelFormatCode: "+0.000;-0.000;0", valAxisMinVal: -0.05, valAxisMaxVal: 0.05, valAxisMajorUnit: 0.025,
    catAxisLabelPos: "low", showLegend: true, legendPos: "b", objectName: nm("chart") });
  table(s, [["", "차이", "이긴 비율", "판정"],
    ["elec_10", { text: sg(TH.elec_10.d), bold: true }, "98%", { text: "채택", bold: true, color: C.accent1 }],
    ["med_06", sg(TH.med_06.d), "86%", "탈락"], ["elec_05", sg(TH.elec_05.d), "76%", "탈락"],
    ["elec_06", sg(TH.elec_06.d), "0%", { text: "손해", color: C.accent2 }]], 8.7, 1.45, 4.15, [1.1, 1.0, 1.05, 1.0], { fontSize: 12 });
  bullets(s, [`채택 기준: +0.01 이상 & fold 50번 재배치 중 90% 이상 승`,
    `13개 중 ${CATS.filter((c) => TH[c].d < 0).length}개는 오히려 손해`,
    "→ val 몇 장에 맞춘 임계값은 새 사진에서 흔들림",
    "결론: 공통 q=0.92, elec_10 만 F1 최적"], 8.7, 3.55, 4.15, 2.5, 14);
  cap(s, "fold-out: val 을 둘로 나눠 한쪽에서 정한 임계값을 다른 쪽에 적용한 F1 (team.py 와 같은 계산)", 0.45, 6.3, 12.4);
}

// ================================================================ 02 원인별 해결 요약
{
  const s = slide("02  원인별 해결 요약",
    `원인별로 정리하면, 특징 부족은 13개 전체에 DINOv2를 써서 해결했고 기여도가 가장 큽니다. 전경 마스크는 elec_04와 elec_05, 드문 정상은 elec_04와 med_07, 넓은 결함은 elec_05와 elec_07에만 적용했습니다. 임계값은 공통 규칙을 두고 elec_10만 예외입니다. 칸보다 작은 결함은 끝까지 풀지 못했습니다. 13개 평균 최종 점수는 ${f3(MEAN.base)}에서 ${f3(MEAN.cur)}입니다.`);
  table(s, [["원인", "해결", "적용 범위", "기여도"],
    ["A. 특징 부족 (의미를 못 봄)", "DINOv2 ViT-S/14, 8+12 블록, 448 입력", "13개 전체", { text: `평균 ${sg(D.bb_mean)}`, bold: true }],
    ["B. 전경 마스크가 어두운 결함을 지움", "fg_thr 20 → 12", "elec_04, elec_05", `${sg(AB.elec_04.foreground)} / ${sg(AB.elec_05.foreground)}`],
    ["C. 드문 정상", "density 0.5 (+ view_k 3)", "elec_04, med_07", `${sg(AB.elec_04.rare_normal)} / ${sg(AB.med_07.rare_normal)}`],
    ["D. 넓은 결함", "top 0.05", "elec_05, elec_07", `${sg(AB.elec_05.wide_defect)} / ${sg(AB.elec_07.wide_defect)}`],
    ["E. 임계값 근처의 정상", "공통 q=0.92, elec_10 만 F1 최적", "13개 (예외 1개)", `elec_10 ${sg(TH.elec_10.d)}`],
    [{ text: "F. 칸보다 작은 결함", color: C.accent2 }, { text: "못 풂 (03 에서)", color: C.accent2 }, `미탐 ${ET.FN_tiny}장`, "–"]],
    0.75, 1.5, 11.8, [3.6, 3.7, 2.3, 2.2], { rowH: 0.48, fontSize: 13 });
  bignum(s, `${f3(MEAN.base)} → ${f3(MEAN.cur)}`, "13개 평균 최종 점수 (처음 모델 → 최종 모델)", 0.85, 5.15, 5);
  cap(s, "기여도: 지금 설정에서 그 원인의 옵션만 기본값으로 되돌렸을 때 떨어지는 최종 점수 (음수 = 오히려 손해, 다시 볼 후보)", 6.1, 5.55, 6.5, { h: 0.6 });
}

// ================================================================ 03 시도했지만 안 된 것
{
  const so = D.sweep_opt;
  const keys = ["top=0.05", "sigma=6", "sigma=2", "top=0.005", "aug=True", "top=0.002", "fg_thr=None"];
  const name = { "top=0.05": "top 0.05 (채택 2개)", "sigma=6": "sigma 6", "sigma=2": "sigma 2", "top=0.005": "top 0.005", "aug=True": "증강 aug",
    "top=0.002": "top 0.002", "fg_thr=None": "전경 마스크 끄기" };
  const lab = keys.map((k) => `${name[k]} (${so[k].neg}/${so[k].n} 하락)`).reverse();
  const vals = keys.map((k) => so[k].mean).reverse();
  const s = slide("03  시도했지만 안 된 것",
    `옵션을 하나씩 바꿔 본 실험이 모두 ${D.sweep.n}번이고, 채택 기준을 넘은 건 ${D.sweep.adopted}개뿐입니다. 막대는 13개 평균 최종 점수 변화입니다. 전경 마스크를 끄면 배경 잡음 때문에 13개 중 11개가 떨어졌고, 증강은 5개 중 4개, 상위 비율을 더 작게 하는 top 0.002와 0.005는 12개가 떨어졌습니다. 작은 결함을 집계 방식으로 살리려던 시도였는데, 작은 결함은 점수 집계가 아니라 특징 해상도의 문제라는 걸 알게 됐습니다.`);
  chartBg(s, 0.45, 1.35, 5.9, 4.7);
  s.addChart(pres.charts.BAR, [{ name: "효과", labels: lab, values: vals.map((v) => (v > 0 ? v : 0)) },
    { name: "하락", labels: lab, values: vals.map((v) => (v < 0 ? v : 0)) }], {
    x: 0.5, y: 1.4, w: 5.8, h: 4.6, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 40, chartColors: [HEX.accent1, HEX.accent2], ...chartText(),
    title: `최종 점수 평균 변화 (옵션 탐색 ${D.sweep.n}번 중)`, catAxisLabelFontSize: 10, catAxisLabelPos: "low", showLegend: false,
    valAxisLabelFormatCode: "+0.00;-0.00;0", valAxisMinVal: -0.03, valAxisMaxVal: 0.02, valAxisMajorUnit: 0.01, objectName: nm("chart") });
  table(s, [["시도", "의도", "알게 된 것"],
    ["전경 마스크 끄기", "어두운 결함 살리기", "배경 잡음이 오탐. 13개 중 11개 하락 → 문턱 '낮추기'로"],
    ["top 0.002 / 0.005", "작은 결함 강조", "13개 중 12개 하락. 작은 결함은 집계가 아니라 해상도 문제"],
    ["증강 aug", "정상 다양성 ↑", "시험한 5개 중 4개 하락"],
    ["카테고리별 임계값", "오탐 줄이기", "13개 중 1개(elec_10)만 기준 통과"],
    ["sigma 2 / 6", "맵 평활 조절", "평균 ±0.002, 효과 없음"]], 6.6, 1.45, 6.25, [1.65, 1.5, 3.1], { fontSize: 11.5, rowH: 0.5 });
  cap(s, `채택 기준: 최종 점수 +0.01 이상 & fold 50번 재배치 중 90% 이상 승. 채택은 ${D.sweep.adopted}개`, 0.45, 6.2, 12.4);
  bignum(s, `${D.sweep.n}번 중 ${D.sweep.adopted}개`, "옵션 탐색에서 채택 기준을 넘은 것", 6.7, 4.75, 6);
}

// ================================================================ 03 끝까지 못 푼 문제: 칸보다 작은 결함
{
  const s = slide("03  끝까지 못 푼 문제: 칸보다 작은 결함",
    `끝까지 남은 건 작은 결함입니다. 흰 격자 한 칸이 맵의 한 칸, 8×8 픽셀입니다. 놓친 결함은 한두 칸 크기라서 칸 특징 안에서 주변 정상에 묻힙니다. LIME으로 사진의 어느 조각이 점수를 올렸는지 보면, 맞힌 결함은 ${EX.lime_tp_n}장 중 ${EX.lime_tp_yes}장이 결함 조각을 짚었지만 놓친 결함은 ${EX.lime_fn_n}장 중 ${EX.lime_fn_yes}장뿐입니다. 모델이 그 자리를 아예 보지 않았다는 뜻입니다. 해상도를 더 올리거나 결함을 합성해 학습하는 쪽이 다음 과제입니다.`);
  img(s, fig("tiny_zoom.png"), 0.45, 1.3, 6.2, 5.35, "left");
  chartBg(s, 6.95, 1.35, 5.9, 2.85);
  s.addChart(pres.charts.BAR, [{ name: "결함을 짚음", labels: [`맞힌 결함 (${EX.lime_tp_yes}/${EX.lime_tp_n})`, `놓친 결함 (${EX.lime_fn_yes}/${EX.lime_fn_n})`],
    values: [EX.lime_tp_yes / EX.lime_tp_n, 0] }, { name: "x", labels: [`맞힌 결함 (${EX.lime_tp_yes}/${EX.lime_tp_n})`, `놓친 결함 (${EX.lime_fn_yes}/${EX.lime_fn_n})`],
    values: [0, EX.lime_fn_yes / EX.lime_fn_n] }], {
    x: 7.0, y: 1.4, w: 5.8, h: 2.75, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 45, chartColors: [HEX.accent1, HEX.accent2], ...chartText(),
    title: "LIME: 점수를 가장 올린 조각이 결함 위인 비율", showValue: true, dataLabelPosition: "inEnd", dataLabelFormatCode: "0%;;;", dataLabelColor: "FFFFFF",
    dataLabelFontSize: 12, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0%", valAxisMajorUnit: 0.25, showLegend: false, objectName: nm("chart") });
  bullets(s, [`미탐 ${EX.FN}장 중 ${ET.FN_tiny}장이 면적 0.5% 미만 (한 칸 = 0.1%)`,
    "놓친 결함은 한두 칸 크기 → 칸 특징 안에서 주변 정상에 묻힘",
    `LIME: 놓친 결함은 ${EX.lime_fn_n}장 중 ${EX.lime_fn_yes}장만 결함을 짚음 → 모델이 그 자리를 보지 않음`,
    "집계(top) 를 바꿔도 안 됨 (앞 장) → 특징 해상도의 문제",
    "향후 과제: 더 높은 해상도 · 결함 합성 학습"], 6.95, 4.4, 5.9, 2.4, 13.5);
  cap(s, "흰 격자 = 맵 한 칸 (8×8px) · 하늘색 = 정답 결함 · 아래 = 이상 맵", 0.45, 6.75, 6.2);
}

// ================================================================ 03 끝까지 못 푼 문제: 최고점이 결함 밖 · 테두리
{
  const s = slide("03  끝까지 못 푼 문제: 최고점이 결함 밖 · 테두리",
    `두 번째로 남은 건 맵의 최고점이 결함이 아닌 곳에 찍히는 문제입니다. 왼쪽 elec_04 아래 줄은 놓친 scratch인데, LIME이 짚은 조각도, 맵의 최고점도 결함이 아니라 위쪽 테두리에 있습니다. 오른쪽 윗줄은 최고점이 테두리에 찍힌 오탐입니다. 팀원 카테고리에서는 border 옵션으로 가장자리 칸을 빼서 해결했지만, 제 카테고리에는 아직 적용하지 않았고 다음 후보입니다. elec_05의 전경과 top 설정도 기여도가 음수라 다시 볼 후보로 남겨 두었습니다.`);
  sub(s, "elec_04 · LIME: 위 = 맞힌 결함, 아래 = 놓친 scratch", 0.45, 1.3, 6.3, { fontSize: 14 });
  img(s, path.join(FM, "elec04_lime.png"), 0.45, 1.72, 6.3, 3.05, "left");
  cap(s, "왼쪽부터: 사진 · LIME 채움(가장 닮은 정상) · LIME (빨강 = 점수 ↑) · 이상 맵", 0.45, 4.95, 6.3);
  sub(s, "오탐: 위 = 최고점이 테두리, 아래 = 단서 없음", 6.95, 1.3, 5.9, { fontSize: 14 });
  img(s, fig("fp_gallery.png"), 6.95, 1.72, 5.9, 3.6, "left");
  bullets(s, [`최고점이 결함 밖: 미탐 ${EX.FN_outside}장 · 최고점이 테두리: 오탐 ${ET.FP_border}장 (elec_05, med_06 에 3장씩)`,
    "팀원 카테고리는 border=1 (가장자리 칸 빼기)로 해결 → 내 13개엔 아직 미적용, 다음 후보",
    `elec_05: 전경 ${sg(AB.elec_05.foreground)}, top ${sg(AB.elec_05.wide_defect)} → 다시 볼 후보 (채택 기준 재검증 전)`],
    0.55, 5.5, 12.3, 1.2, 13.5);
}

// ================================================================ 04 검증 · 맞힌 결함
{
  const order = [...CATS];
  const s = slide("04  검증 · 맞힌 결함은 제자리를 짚었나",
    `맞힌 결함이 운이 아니라 결함 자리를 보고 맞힌 건지 확인했습니다. 13개 카테고리에서 맞힌 결함을 한 장씩 골랐는데, 맵의 최고점과 빨간 영역이 정답 결함 위에 있습니다. 불량 사진에서 맵의 최고점이 정답 결함 안에 있는 비율은 제 13개가 ${f3(EX.peak_in)}로 팀원 카테고리 ${f3(D.peak_in_other)}보다 높습니다.`);
  img(s, fig("tp_gallery.png"), 0.45, 1.3, 12.4, 3.8);
  cap(s, "카테고리마다 맞힌 결함 한 장 (면적 0.8~6%, 점수 중간값) · 색 = 맵 ÷ 임계값 · + = 최고점 · 하늘색 = 정답", 0.45, 5.25, 12.4);
  chartBg(s, 0.45, 5.65, 7.9, 1.55);
  s.addChart(pres.charts.BAR, [{ name: "최고점이 결함 안", labels: order, values: order.map((c) => EM[c].peak_in) }], {
    x: 0.5, y: 5.68, w: 7.8, h: 1.5, barDir: "col", barGapWidthPct: 35, chartColors: [HEX.accent1], ...chartText(), showTitle: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 8, catAxisLabelFontSize: 8,
    valAxisHidden: true, valGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 1.15, showLegend: false, objectName: nm("chart") });
  bignum(s, `${f3(EX.peak_in)} vs ${f3(D.peak_in_other)}`, "맵 최고점이 정답 결함 안인 비율 (내 13개 vs 팀원)", 8.6, 5.65, 4.3);
}

// ================================================================ 04 검증 · 다른 방법으로
{
  const nr = D.nearest;
  const s = slide("04  검증 · 최근접 정상 · LIME · 카테고리 라우팅",
    `세 가지로 더 확인했습니다. 첫째, 가장 이상한 칸과 학습 정상 전체에서 가장 가까운 칸을 찾아 보면, 불량 칸은 13개 모두 보통 정상 거리의 2배 이상 떨어져 있고, 오탐 칸은 elec_07을 빼면 그보다 가깝습니다. 즉 정상 중에 비슷한 게 없다는 게 점수의 근거입니다. 둘째, LIME과 Grad-CAM으로 점수를 올린 조각이 결함 위인지 봤고, 셋째로 카테고리 이름을 모르고 사진만으로 카테고리를 골라 넣어도 점수가 거의 같았습니다.`);
  chartBg(s, 0.45, 1.35, 6.3, 3.2);
  s.addChart(pres.charts.BAR, [{ name: "불량의 최고점 칸", labels: nr.map((r) => r.category), values: nr.map((r) => r.bad) },
    { name: "오탐의 최고점 칸", labels: nr.map((r) => r.category), values: nr.map((r) => r.fp || 0) }], {
    x: 0.5, y: 1.4, w: 6.2, h: 3.1, barDir: "col", barGapWidthPct: 40, chartColors: [HEX.accent1, HEX.accent2], ...chartText(),
    title: "가장 가까운 학습 정상 칸까지 거리 (보통 정상 = 1)", catAxisLabelFontSize: 8.5, catAxisLabelRotate: -45, valAxisMinVal: 0,
    valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 10, objectName: nm("chart") });
  img(s, path.join(FM, "elec04_nearest.png"), 7.0, 1.35, 5.85, 2.9, "left");
  cap(s, "elec_04 · 위: 불량(거리 2.2배) · 아래: 오탐(1.0배)", 7.0, 4.3, 5.85);
  const rt = D.routed;
  table(s, [["확인", "결과", "의미"],
    ["최근접 정상", "불량 칸은 13개 모두 보통 정상 거리의 2배 이상. 오탐 칸은 12개 중 11개에서 그보다 가까움", "정상 중에 비슷한 게 없어서 높은 점수"],
    ["LIME", `맞힌 결함 ${EX.lime_tp_yes}/${EX.lime_tp_n} · 놓친 결함 ${EX.lime_fn_yes}/${EX.lime_fn_n} 이 결함을 짚음`, "맞힐 땐 결함을 보고 맞힘"],
    ["Grad-CAM (보조)", `${EX.cam_yes}/${EX.cam_n} 이 결함 위`, "거리 모델이라 참고만"],
    ["카테고리 라우팅", `이름 없이 골라 넣어도 최대 ${sg(rt.elec_03.guess - rt.elec_03.known)} (elec_03)`, "카테고리 오분류에도 견딤"]],
    0.45, 4.75, 12.4, [1.9, 6.3, 4.2], { fontSize: 11.5, rowH: 0.34 });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
