import React from "react";
import { interpolate, Easing } from "remotion";

/* ============================================================
   ShotEngine — 台词行索引驱动的镜头页切换引擎（v1.11）

   用法（每章）:
     import { ShotSequence, ShotDef } from "./ShotEngine";
     import { makeSceneShots } from "./SceneKit";
     const CH1_SHOTS: ShotDef[] = makeSceneShots([
       { from: 0, scene: "fullbleed", camera: "dolly-in", asset: "assets/room.jpg", keyword: "开场" },
       { from: 1, scene: "number-impact", camera: "crash-zoom", value: "179" },
       { from: 2, scene: "diagonal-wall", camera: "orbit", lines: ["结构", "材质", "光照"] },
     ]);
     export const Ch1Scene: React.FC<SceneProps> = (p) => (
       <ShotSequence shots={CH1_SHOTS} local={p.local} len={p.len} lines={p.lines} />
     );

   规则见 references/04-shot-design.md、16-scene-composition.md、15-parity-gate.md：
   - from = 本章内的台词行索引（不是帧）；开场帧级快切见 10-first-15s.md
   - v1.10 起默认「硬切」（不再整页淡入淡出）：旧版每页 7 帧淡入 + 6 帧淡出
     把硬切磨成渐变，成片 scene 检测只测到 4 次切换。
   - camera = 镜头层动作。v1.11 把幅度从「1.0→1.06 的礼貌推近」升级到
     dolly-in / crash-zoom / orbit / whip / shatter-out 五种真运镜，
     默认仍 push（向后兼容），但做质感片必须显式写强运镜 + zoom。
   - scene / light / chrome / asset = v1.11 新增的构图维度，
     由 SceneKit.SceneFrame 消费；旧组件不读这些字段也不受影响。
   - 全部确定性，禁 Math.random()
   - v1.13：转场扩充为 7 种（cut / fade / iris / wipe / blinds / zoom / flash），
     新增 TransitionCover 揭示层与可配置的 transitionTone；
     导出 TRANSITION_KINDS / pickTransition() / validateShotRhythm()。
     节奏规范见 references/04b-shot-rhythm.md：一句一屏、相邻转场不重复、全片 ≥3 种。
   ============================================================ */

export type SceneLine = { text: string; relStart: number; dur: number };
export type SceneProps = {
  local: number;    // 本章内帧号
  len: number;      // 本章帧长
  curLine: number;  // 全局行索引（可选使用）
  lines: SceneLine[]; // 本章的行（Video.tsx 已过滤并换算 relStart）
};
export type ShotProps = {
  local: number;
  len: number;
  /**
   * 铁律三：查字幕，不估。
   * at(i) = 本章第 i 句台词在本页内的帧偏移（0 = 本页起始帧）。
   * 禁止在组件里拍常数 delay（除非该页只覆盖一句且已核对）。
   */
  at: (chapterLineIdx: number) => number;
  /** v1.11：当前镜头页的构图 / 光照 / 常驻框 / 素材配置（透传给 SceneFrame）。 */
  scene?: string;
  light?: string;
  chrome?: "full" | "minimal" | "none";
  asset?: string;
  keyword?: string;
  camera?: CameraMove;
  shotIndex?: number;
};

/** 镜头层动作（整页的机位变化），与 motion-lib 的元素动作正交。 */
export type CameraMove =
  | "none" | "push" | "pull"
  | "pan-left" | "pan-right" | "tilt-up" | "tilt-down"
  | "parallax" | "handheld"
  // v1.11 新增：真正能被肉眼看到的运镜
  | "dolly-in" | "crash-zoom" | "orbit" | "whip" | "shatter-out";

/** v1.13：7 种转场。cut / fade 是节奏基线，后 5 种是「不要硬切」时的揭示层。 */
export const TRANSITION_KINDS = [
  "cut", "fade", "iris", "wipe", "blinds", "zoom", "flash",
] as const;
export type TransitionKind = typeof TRANSITION_KINDS[number];
export const FX_TRANSITIONS = ["iris", "wipe", "blinds", "zoom", "flash"] as const;
export type FxTransition = typeof FX_TRANSITIONS[number];

/**
 * 确定性转场轮换：步长 2 与 5 互质，连续 5 次覆盖全部 5 种且相邻不重复。
 * 手写镜头表时用它生成 transition，别整片写死 "wipe"。
 * seed 用来换一条起势（不同章节可换 seed），仍是纯函数、无随机数。
 */
export const pickTransition = (index: number, seed = 0): FxTransition => {
  const n = FX_TRANSITIONS.length;
  return FX_TRANSITIONS[(((index * 2 + seed) % n) + n) % n];
};

export type RhythmIssue = { code: string; shotIndex: number; message: string };

/**
 * 镜头节奏运行时自检（与 scripts/shot_rhythm_scan.py 的静态门禁同源）。
 * 只查不需要 timeline 的三类：转场连续重复 / 种类不足 / 逐行切屏。
 * 用法：validateShotRhythm(CH1_SHOTS) 返回空数组才进渲染。
 * 纯 cut / fade 的「节奏基线」片不判多样性，见 04b §3 两档裁决。
 */
export const validateShotRhythm = (
  shots: Array<{ from: number; transition?: TransitionKind }>,
  opts: { minVariety?: number; maxDominance?: number } = {},
): RhythmIssue[] => {
  const issues: RhythmIssue[] = [];
  const minVariety = opts.minVariety ?? 3;
  const maxDominance = opts.maxDominance ?? 0.45;
  const fx = shots
    .map((s) => s.transition)
    .filter((t): t is FxTransition => !!t && (FX_TRANSITIONS as readonly string[]).includes(t));
  if (fx.length === 0) return issues;
  for (let i = 1; i < shots.length; i++) {
    const a = shots[i - 1].transition, b = shots[i].transition;
    if (a && a === b && a !== "cut") {
      issues.push({ code: "transition_repeat", shotIndex: i,
        message: `镜头 ${i - 1} 与 ${i} 连续使用同一转场 "${a}"，换 pickTransition() 或手写交替` });
    }
    if (shots[i].from < shots[i - 1].from) {
      issues.push({ code: "from_order", shotIndex: i, message: "from 必须递增" });
    }
  }
  // 连续 3 个镜头 from 每次 +1 = 逐行切屏（碎屏闪烁）
  let run = 1;
  for (let i = 1; i < shots.length; i++) {
    run = shots[i].from === shots[i - 1].from + 1 ? run + 1 : 1;
    if (run >= 3) {
      issues.push({ code: "line_by_line_screens", shotIndex: i,
        message: "连续 3 个镜头各只扛 1 行台词，合并为 1 屏（见 04b §1/§2）" });
      break;
    }
  }
  const kinds = new Set(fx);
  if (kinds.size < minVariety) {
    issues.push({ code: "transition_variety", shotIndex: -1,
      message: `全片只有 ${kinds.size} 种特效转场，至少 ${minVariety} 种` });
  }
  for (const k of kinds) {
    const share = fx.filter((t) => t === k).length / fx.length;
    if (share > maxDominance) {
      issues.push({ code: "transition_dominance", shotIndex: -1,
        message: `转场 "${k}" 占 ${(share * 100).toFixed(0)}%，超过 ${(maxDominance * 100).toFixed(0)}% 上限` });
    }
  }
  return issues;
};

export type ShotDef = {
  from: number;
  Comp: React.FC<ShotProps>;
  /** 镜头动作，默认 "push"；锁死机位要显式写 "none"。 */
  camera?: CameraMove;
  /** 镜头幅度倍数，默认 1；1.5 更明显。 */
  intensity?: number;
  /** 镜头级缩放目标值，如 1.35；dolly-in / crash-zoom 会用到。 */
  zoom?: number;
  /** 转场：默认 "cut"；"fade" 走淡入；iris/wipe/blinds/zoom/flash 为特效揭示转场。
   *  启用特效转场时必须做多样化：相邻不重复、全片 ≥3 种（04b §3）。 */
  transition?: TransitionKind;
  /** 特效转场帘幕颜色，默认暖金 #C9A227；按整片画风 accent 覆盖。 */
  transitionTone?: string;
  /** 首屏页设 true：跳过整页转场，保证 frame 0 有内容。 */
  noFadeIn?: boolean;
  /** v1.11：构图场景类型（SceneKit.SceneType）。 */
  scene?: string;
  /** v1.11：明暗段落（LightKit.LightPreset）；留空则由 scene 配方决定。 */
  light?: string;
  /** v1.11：常驻框等级；"none" 会卸掉章标/圆章/帧号/进度条，只留字幕。 */
  chrome?: "full" | "minimal" | "none";
  /** v1.11：public/assets/ 相对路径，供满屏实拍 / 画中画场景使用。 */
  asset?: string;
  /** v1.11：主画面关键词，≤12 字。 */
  keyword?: string;
};

const shotTransition = (local: number, len: number) => {
  const fadeIn = interpolate(local, [0, 7], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(local, [len - 6, len], [1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });
  return {
    opacity: Math.min(fadeIn, fadeOut),
    ty: interpolate(local, [0, 10], [36, 0], {
      extrapolateLeft: "clamp", extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    }),
  };
};

const CL = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/**
 * 特效转场覆盖层：新镜头入场的头 FRAMES 帧，一层「暖金帘幕」从满屏退去，
 * 露出新页。确定性 clipPath / transform，无随机、无 SVG 滤镜，渲染开销可忽略。
 * 转场时长仅 15 帧（0.5s），全屏揭开包括字幕——这是标准转场行为。
 */
const FX_FRAMES = 15;
const TransitionCover: React.FC<{
  kind: FxTransition;
  local: number;
  tone: string;
}> = ({ kind, local, tone }) => {
  if (local < 0 || local >= FX_FRAMES) return null;
  const p = interpolate(local, [0, FX_FRAMES], [0, 1], CL);
  const cover: React.CSSProperties = {
    position: "absolute", inset: 0, pointerEvents: "none",
    background: tone, zIndex: 5,
  };
  let style: React.CSSProperties;
  if (kind === "iris") {
    style = { ...cover, clipPath: `circle(${(100 - p * 118).toFixed(2)}% at 50% 46%)` };
  } else if (kind === "wipe") {
    style = { ...cover, clipPath: `inset(0 0 0 ${(p * 100).toFixed(2)}%)`,
      borderRight: `8px solid ${tone}` };
  } else if (kind === "blinds") {
    const bands = 6;
    return (
      <div style={{ ...cover, background: "transparent", display: "flex", flexDirection: "column" }}>
        {Array.from({ length: bands }, (_, i) => {
          const bp = interpolate(local, [i * 1.6, i * 1.6 + 9], [0, 1], CL);
          return <div key={i} style={{
            flex: 1, background: tone,
            transform: `scaleX(${1 - bp})`, transformOrigin: "left",
            borderBottom: "2px solid rgba(0,0,0,0.25)",
          }} />;
        })}
      </div>
    );
  } else if (kind === "zoom") {
    style = { ...cover, transform: `scale(${(1 + p * 2.6).toFixed(3)})`, opacity: 1 - p };
  } else {
    style = { ...cover, opacity: (1 - p) * 0.92 };
  }
  return <div style={style} />;
};

/** 确定性镜头变换：只用 local 与固定周期正弦，逐帧可复现、无随机数。 */
const cameraTransform = (
  sl: number, slLen: number, move: CameraMove, k: number, zoom: number
): string => {
  const p = Math.min(1, Math.max(0, sl / Math.max(1, slLen)));
  const e = p * p * (3 - 2 * p); // smoothstep，页内匀速起止
  let x = 0, y = 0, scale = 1, rot = 0;
  let perspective = "";
  let ry = 0, rx = 0;
  switch (move) {
    case "push":      scale = 1 + 0.06 * k * e; break;
    case "pull":      scale = 1.06 - 0.06 * k * e; break;
    case "pan-left":  x = -72 * k * e; break;
    case "pan-right": x = 72 * k * e; break;
    case "tilt-up":   y = -42 * k * e; break;
    case "tilt-down": y = 42 * k * e; break;
    case "parallax":
      x = Math.sin(sl / 45) * 14 * k;
      y = Math.cos(sl / 60) * 8 * k;
      scale = 1.02 + 0.012 * Math.sin(sl / 50) * k;
      break;
    case "handheld":
      x = (Math.sin(sl / 17) * 3 + Math.sin(sl / 7) * 1.2) * k;
      y = Math.cos(sl / 23) * 2.5 * k;
      rot = Math.sin(sl / 31) * 0.35 * k;
      break;
    /* ---- v1.11：镜头级运镜 ---- */
    case "dolly-in":
      // 真实推轨：明显缩放 + 轻微视差位移，不是 1.0→1.06 的礼貌动作
      scale = 1 + (zoom - 1) * k * e;
      x = -26 * k * e;
      y = 12 * k * e;
      break;
    case "crash-zoom": {
      // 急推：前 35% 冲到目标，后段轻微回落，带一点手持抖动
      const q = Math.min(1, p / 0.35);
      const hit = 1 - Math.pow(1 - q, 3);
      scale = 1 + (zoom - 1) * k * (hit * 0.92 + 0.08);
      rot = Math.sin(sl / 9) * 0.5 * k * (1 - e);
      x = Math.sin(sl / 13) * 5 * k;
      break;
    }
    case "orbit":
      perspective = "perspective(1400px) ";
      ry = -12 + 20 * e;
      rx = 6 - 5 * e;
      scale = 1.04 + 0.05 * e;
      x = Math.sin(e * Math.PI) * 34 * k;
      break;
    case "whip": {
      // 甩镜：前 8 帧快速横移 + 倾斜，之后稳住
      const q = Math.min(1, sl / 8);
      x = (1 - q) * -150 * k;
      rot = (1 - q) * -4 * k;
      scale = 1.02 + 0.04 * e;
      break;
    }
    case "shatter-out":
      // 碎片场收尾：后半段整体前冲 + 微旋转，配合 DepthKit.Shatter
      scale = 1 + 0.16 * k * Math.max(0, (p - 0.4) / 0.6);
      rot = Math.sin(sl / 11) * 0.8 * k * Math.max(0, (p - 0.5) / 0.5);
      break;
    case "none":
    default: break;
  }
  return `${perspective}translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) ` +
         `rotateY(${ry.toFixed(2)}deg) rotateX(${rx.toFixed(2)}deg) ` +
         `scale(${scale.toFixed(4)}) rotate(${rot.toFixed(3)}deg)`;
};

const Fill: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({
  children, style,
}) => (
  <div style={{ position: "absolute", inset: 0, ...style }}>{children}</div>
);

export const ShotSequence: React.FC<{
  shots: ShotDef[];
  local: number;
  len: number;
  lines: SceneLine[];
}> = ({ shots, local, len, lines }) => {
  // 当前说到本章第几行
  let relLine = 0;
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].relStart <= local) relLine = i;
  }
  // 选镜头（from <= 当前行 的最后一个）
  let idx = 0;
  for (let i = 0; i < shots.length; i++) {
    if (shots[i].from <= relLine) idx = i;
  }
  const shot = shots[idx];
  const shotStart = lines[Math.min(shot.from, lines.length - 1)]?.relStart ?? 0;
  const nextFrom = shots[idx + 1]?.from;
  const shotEnd =
    nextFrom !== undefined
      ? lines[Math.min(nextFrom, lines.length - 1)]?.relStart ?? len
      : len;
  const Comp = shot.Comp;
  const sl = local - shotStart;
  const slLen = Math.max(1, shotEnd - shotStart);

  // 铁律三：把「本章第 i 句」映射到「本页内帧偏移」
  const at = (i: number) => {
    const idxLine = Math.min(Math.max(0, i), Math.max(0, lines.length - 1));
    const rel = lines[idxLine]?.relStart ?? 0;
    return Math.max(0, rel - shotStart);
  };

  const isFX = !!shot.transition && (FX_TRANSITIONS as readonly string[]).includes(shot.transition);
  const tr = (shot.transition === "fade" && !shot.noFadeIn)
    ? shotTransition(sl, slLen)
    : { opacity: 1, ty: 0 };
  const move = shot.camera ?? "push";
  const zoom = shot.zoom ?? (move === "crash-zoom" ? 1.42 : 1.3);
  const cam = cameraTransform(sl, slLen, move, shot.intensity ?? 1, zoom);

  return (
    <Fill style={{ opacity: tr.opacity, transform: `translateY(${tr.ty}px)` }}>
      <Fill style={{ transform: cam, transformOrigin: "center center" }}>
        <Comp
          local={sl}
          len={slLen}
          at={at}
          scene={shot.scene}
          light={shot.light}
          chrome={shot.chrome}
          asset={shot.asset}
          keyword={shot.keyword}
          camera={move}
          shotIndex={idx}
        />
      </Fill>
      {isFX && !shot.noFadeIn && (
        <TransitionCover kind={shot.transition as FxTransition}
          local={sl} tone={shot.transitionTone ?? "#C9A227"} />
      )}
    </Fill>
  );
};
