// Static fallback of the hero cutaway: shown only when WebGL is unavailable or the context is lost (LANDING §7).
// Same composition as the 3D scene: the north-east quarter cut away, five wells, the water table in the cut.
const B: [number, number] = [400, 70];
const R: [number, number] = [700, 205];
const F: [number, number] = [400, 340];
const L: [number, number] = [100, 205];
const C: [number, number] = [400, 205];
const MR: [number, number] = [550, 272.5];
const ML: [number, number] = [250, 272.5];
const BANDS: [number, number, string][] = [
  [0, 8, "#5A4A3A"],
  [8, 58, "#C9A27A"],
  [58, 118, "#7FA88C"],
  [118, 175, "#857A6C"],
];
const WT = 36;

const pt = (p: [number, number], d = 0) => `${p[0]},${p[1] + d}`;
const face = (a: [number, number], b: [number, number], d0: number, d1: number) => `${pt(a, d0)} ${pt(b, d0)} ${pt(b, d1)} ${pt(a, d1)}`;

export function Poster({ className = "" }: { className?: string }) {
  const faces: { a: [number, number]; b: [number, number]; shade: number }[] = [
    { a: L, b: ML, shade: 0 },
    { a: MR, b: R, shade: 0.28 },
    { a: C, b: ML, shade: 0.12 },
    { a: C, b: MR, shade: 0.2 },
  ];
  return (
    <svg
      viewBox="0 0 800 560"
      className={className}
      role="img"
      aria-label="Static cutaway of the CALC-01 software-test benchmark cluster: soil, weathered saprolite, fissured layer and basement, the water table in the cut-away quarter and five borewells"
    >
      <polygon points={`${pt(B)} ${pt(R)} ${pt(MR)} ${pt(C)} ${pt(ML)} ${pt(L)}`} fill="#4F5A43" />
      {faces.map((f, i) => (
        <g key={i}>
          {BANDS.map(([d0, d1, fill]) => (
            <polygon key={d0} points={face(f.a, f.b, d0, d1)} fill={fill} />
          ))}
          <polygon points={face(f.a, f.b, 0, 175)} fill="#0B0E11" opacity={f.shade} />
          <line x1={f.a[0]} y1={f.a[1] + WT} x2={f.b[0]} y2={f.b[1] + WT} stroke="#7FD1C7" strokeWidth="2.5" />
        </g>
      ))}
      <polygon points={`${pt(C, WT)} ${pt(MR, WT)} ${pt(F, WT)} ${pt(ML, WT)}`} fill="#45B8AC" opacity="0.42" />
      <ellipse cx="452" cy={292 + WT} rx="46" ry="18" fill="#2E9E93" opacity="0.55" />
      {[
        [300, 245, 330, 252],
        [270, 262, 300, 258],
        [430, 248, 470, 262],
        [500, 268, 528, 281],
        [350, 285, 380, 276],
      ].map(([x1, y1, x2, y2], i) => (
        <line key={i} x1={x1} y1={y1! + 38} x2={x2} y2={y2! + 38} stroke="#0B0E11" strokeWidth="1.4" opacity="0.7" />
      ))}
      {[
        [190, 190, false],
        [330, 128, false],
        [598, 214, false],
        [418, 240, true],
        [452, 292, true],
      ].map(([x, y, exposed], i) => (
        <g key={i}>
          {exposed ? <line x1={x as number} y1={y as number} x2={x as number} y2={(y as number) + 150} stroke="#EDEAE2" strokeWidth="4" /> : null}
          <rect x={(x as number) - 8} y={(y as number) - 12} width="16" height="12" fill="#EDEAE2" />
        </g>
      ))}
    </svg>
  );
}
