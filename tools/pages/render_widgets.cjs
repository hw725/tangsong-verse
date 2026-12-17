// 아티팩트 위젯(tools/artifact/widgets/*.jsx, 게시본 코드 그대로)을 정적 SVG로 그려 docs/figures/widgets/에 쓴다.
// 위젯은 상태·동작이 없는 SVG라 서버 렌더링 결과가 화면과 같다. 색 토큰은 var(--cds-*, 기본값)으로 남겨
// Pages에서는 페이지 CSS의 값을, 저장소 화면(<img>)에서는 기본값을 쓴다.
// 사용: (tools/pages에서 npm ci 뒤) node tools/pages/render_widgets.cjs
const fs = require("fs"), path = require("path");
const esbuild = require("esbuild"), React = require("react"), { renderToStaticMarkup } = require("react-dom/server");
const REPO = path.resolve(__dirname, "..", "..");
const SRC = path.join(REPO, "tools", "artifact", "widgets"), OUT = path.join(REPO, "docs", "figures", "widgets");
// Claude 문서 밝은 테마에 맞춘 근삿값(화면에서 직접 잰 값이 아님)
const TOKENS = {
  "--cds-text-primary": "#141413", "--cds-text-secondary": "#5e5d59", "--cds-chart-axis": "#8f8d86",
  "--cds-chart-grid": "#e5e3da", "--cds-chart-reference-tint": "#f0eee6", "--cds-chart-categorical-1": "#c96442",
};
fs.mkdirSync(OUT, { recursive: true });
for (const f of fs.readdirSync(SRC).filter((x) => x.endsWith(".jsx")).sort()) {
  const code = fs.readFileSync(path.join(SRC, f), "utf8");
  const js = esbuild.transformSync(code, { loader: "jsx", format: "cjs", jsx: "transform" }).code;
  const mod = { exports: {} };
  new Function("module", "exports", "React", js)(mod, mod.exports, React);
  let svg = renderToStaticMarkup(React.createElement(mod.exports.default));
  svg = svg.replace(/ data-claude-[a-z-]+="[^"]*"/g, "");
  svg = svg.replace(/var\((--cds-[a-z0-9-]+)\)/g, (m, k) => {
    if (!TOKENS[k]) throw new Error(`${f}: 모르는 토큰 ${k}`);
    return `var(${k}, ${TOKENS[k]})`;
  });
  svg = svg.replace(/^<svg /, '<svg xmlns="http://www.w3.org/2000/svg" style="font-family:\'Pretendard GOV Variable\',\'Noto Sans KR\',sans-serif" ');
  const out = path.join(OUT, f.replace(/\.jsx$/, ".svg"));
  fs.writeFileSync(out, svg + "\n", "utf8");
  console.log(f, "→", path.relative(REPO, out), svg.length, "자");
}
