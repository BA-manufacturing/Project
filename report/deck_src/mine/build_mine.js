// 내 담당 13개(elec_01–11, med_06, med_07) 원인별 기여 한 장. 본 발표(build2.js)와 같은 테마·레이아웃이라 그대로 옮겨 붙일 수 있음.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "mine.json"), "utf-8"));
const THEME = {
  name: "Patch Teal", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1F2933", lt1: "FFFFFF", dk2: "15313D", lt2: "EEF3F5", accent1: "0E7C86", accent2: "E39B1B", accent3: "9AA8B2",
    accent4: "C2410C", accent5: "3B6E8F", accent6: "5B7F2A", hlink: "0E7C86", folHlink: "3B6E8F" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "내 담당 13개 · 원인별 기여";
pres.author = "장서연";
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;
const f3 = (v) => Number(v).toFixed(3);
const sg = (v) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(3);

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 }, margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: W - 2 * M, h: 0.8, fontSize: 28, bold: true, align: "left",
        color: C.text1, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "PatchCore 이상탐지 · 원인에서 해결까지", options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent3, align: "right" },
});
let nObj = 0;
const nm = (s) => `${s}_${++nObj}`;
function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nm("card") });
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", objectName: nm("text"), ...o });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent3, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, dataLabelFontSize: 10,
  dataLabelColor: HEX.dk1, valGridLine: { color: "E3E8EB", size: 0.75 }, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false };
const STEPS = ["설계", "baseline", "진단", "원인별 해결", "안 된 것", "해석·검증"];
function tracker(s, cur) {
  const w = 1.02, h = 0.3, gap = 0.04, x0 = W - M - STEPS.length * (w + gap) + gap;
  STEPS.forEach((t, i) => {
    const on = i === cur;
    s.addShape(pres.shapes.CHEVRON, { x: x0 + i * (w + gap), y: 0.16, w, h, fill: { color: on ? C.accent1 : C.background2 },
      line: { color: on ? C.accent1 : C.background2, width: 0 }, objectName: nm("step") });
    s.addText(t, { isTextBox: true, x: x0 + i * (w + gap) + 0.12, y: 0.16, w: w - 0.24, h, margin: 0, fontSize: 9, bold: on, align: "center",
      valign: "middle", color: on ? C.background1 : C.accent3, objectName: nm("steplabel") });
  });
}
const mix = (a, b, t) => [0, 2, 4].map((k) => Math.round(parseInt(a.substr(k, 2), 16) * (1 - t) + parseInt(b.substr(k, 2), 16) * t)
  .toString(16).padStart(2, "0")).join("").toUpperCase();

pres.addSection({ title: "내 담당 원인별 기여" });
const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "내 담당 원인별 기여" });
s.addText("내 담당 13개 · 원인별 기여: 점수를 끌어올린 건 대부분 백본", { placeholder: "title" });
tracker(s, 3);

// 왼쪽: 묶음별 평균 기여
const GK = { backbone: "6 백본", foreground: "1 전경 마스크", rare_normal: "2 드문 정상", wide_defect: "3 넓은 결함 · top" };
const ks = ["backbone", "foreground", "rare_normal", "wide_defect"].filter((k) => D.summ[k]);
s.addChart(pres.charts.BAR, [{ name: "평균 기여", labels: ks.map((k) => `${GK[k]} (${D.summ[k].n}개)`), values: ks.map((k) => D.summ[k].mean) }],
  { x: M - 0.1, y: 1.5, w: 5.1, h: 2.9, barDir: "bar", catAxisOrientation: "maxMin", showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "+0.000;-0.000", invertIfNegative: false, chartColors: [HEX.accent1], ...chartText, catAxisLabelFontSize: 11,
    valAxisHidden: true, catAxisLabelPos: "low", valAxisMinVal: -0.02, valAxisMaxVal: 0.09, showLegend: false, showTitle: true,
    title: "켰을 때 − 껐을 때 최종 점수 (쓰는 카테고리 평균)", titleFontSize: 11, titleColor: HEX.dk1, objectName: nm("chart") });
const bb = D.summ.backbone, gain = D.cur_mean - D.base_mean;
card(s, M, 4.6, 4.85, 2.1);
text(s, [
  { text: `baseline ${f3(D.base_mean)} → 현재 ${f3(D.cur_mean)} (${sg(gain)})`, options: { bold: true, fontSize: 14, color: HEX.accent1, breakLine: true } },
  { text: `백본만 되돌려도 평균 ${sg(-bb.mean)}, 올린 폭의 약 ${Math.round((bb.mean / gain) * 100)}%. 13개 중 ${bb.pos}개에서 기여`, options: { fontSize: 12, breakLine: true } },
  { text: "나머지 옵션은 카테고리 한두 개에서만 작게 작동", options: { fontSize: 12 } },
], { x: M + 0.2, y: 4.7, w: 4.45, h: 1.9, valign: "middle", paraSpaceAfter: 4 });

// 오른쪽: 카테고리 x 묶음 표
const x = 5.75, w = W - M - x;
const hdr = ["카테고리", "baseline", "현재", "6 백본", "1 전경", "2 드문 정상", "3 넓은·top"];
const cell = (v) => {
  if (v === undefined) return { text: "–", options: { align: "center", color: HEX.accent3, fill: { color: "F6F8F9" } } };
  const t = Math.max(0, Math.min(1, v / 0.15));
  return { text: sg(v), options: { align: "center", bold: t > 0.5 || v < -0.005, color: t > 0.55 ? "FFFFFF" : (v < -0.005 ? HEX.accent4 : HEX.dk1),
    fill: { color: v < -0.005 ? "F8DCCB" : mix("EEF3F5", HEX.accent1, t) } } };
};
const tb = [hdr.map((h, i) => ({ text: h, options: { bold: true, align: i ? "center" : "left", color: HEX.dk1, fill: { color: "FFFFFF" } } }))]
  .concat(D.rows.map((r) => [
    { text: r.category, options: { bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } },
    { text: f3(r.base), options: { align: "center", color: HEX.accent3, fill: { color: "FFFFFF" } } },
    { text: f3(r.cur), options: { align: "center", bold: true, color: HEX.dk1, fill: { color: "FFFFFF" } } },
    cell(r.backbone), cell(r.foreground), cell(r.rare_normal), cell(r.wide_defect)]));
s.addTable(tb, { x, y: 1.5, w, colW: [1.12, 0.95, 0.85, 1.0, 1.0, 1.05, w - 5.97], rowH: 0.345, fontSize: 10.5, fontFace: "+mn-lt",
  border: { type: "solid", color: "FFFFFF", pt: 2 }, valign: "middle", margin: 0.04, objectName: nm("table") });
const neg = D.rows.filter((r) => ["foreground", "wide_defect", "rare_normal", "backbone"].some((k) => r[k] < -0.005));
text(s, `– = 그 카테고리에서 안 쓰는 묶음. 현재 = CONFIGS 를 캐시로 다시 잰 값. ` +
  (neg.length ? `주황 = 끄면 오히려 오름 (${neg.map((r) => r.category).join(", ")}): 채택 기준(+0.01, 50번 중 90%)으로 다시 볼 후보` : ""),
  { x, y: 6.4, w, h: 0.45, fontSize: 9.5, color: C.accent3 });
s.addNotes("제가 맡은 전자 11개와 의료 2개만 따로 보면, baseline에서 현재까지 오른 폭의 대부분을 백본 교체가 설명합니다. 백본만 ResNet18로 되돌리면 평균 0.07 떨어지고, 13개 중 12개에서 떨어집니다. elec_11처럼 0.18이 떨어지는 곳도 있습니다. 전경 마스크, 드문 정상, 넓은 결함 옵션은 elec_04, elec_05, elec_07, med_07 같은 일부 카테고리에서만 작게 작동했습니다. elec_05는 전경과 top 설정을 끄면 오히려 조금 오르는데, 아직 채택 기준으로 검증하지 않아서 그대로 두었습니다.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
