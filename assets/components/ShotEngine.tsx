import React from "react";
import { interpolate, Easing } from "remotion";

/* ============================================================
   ShotEngine — 台词行索引驱动的镜头页切换引擎（v1.10）

   用法（每章）:
     import { ShotSequence, ShotDef } from "./ShotEngine";
     const CH1_SHOTS: ShotDef[] = [
       { from: 0, Comp: (p) => <Overview {...p} hl={-1} />, camera: "push", noFadeIn: true },
       { from: 1, Comp: (p) => <Overview {...p} hl={0} />, camera: "pan-right" },
       { from: 2, Comp: ExplCode, camera: "parallax", transition: "cut" },
     ];
     export const Ch1Scene: React.FC<SceneProps> = (p) => (
       <ShotSequence shots={CH1_SHOTS} local={p.local} len={p.len} lines={p.lines} />
     );

   规则见 references/04-shot-design.md 与 references/15-parity-gate.md：
   - from = 本章内的台词行索引（不是帧）
   - 页时长 = 相邻两页 from 行的 relStart 之差
   - v1.10 起默认「硬切」（不再整页淡入淡出）：旧版每页 7 帧淡入 + 6 帧淡出
     把硬切磨成渐变，成片 scene 检测只测到 4 次切换，是节奏差距的直接原因。
     要柔和转场必须显式写 transition: "fade"
   - camera = 镜头层动作（推/拉/摇/视差/手持），默认缓推近 1.0→1.06。
     元素动作仍由 motion-lib/ 负责，两者正交；全部确定性，禁 Math.random()
   - noFadeIn = 首屏页专用：frame 0 必须已有可见内容（修开场首帧空白）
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
   * 用法: <div style={popIn(local, at(3) + 4)}>…</div>
   * 禁止在组件里拍常数 delay（除非该页只覆盖一句且已核对）。
   */
  at: (chapterLineIdx: number) => number;
};

/** 镜头层动作（整页的机位变化），与 motion-lib 的元素动作正交。 */
export type CameraMove =
  | "none" | "push" | "pull"
  | "pan-left" | "pan-right" | "tilt-up" | "tilt-down"
  | "parallax" | "handheld";

export type ShotDef = {
  from: number;
  Comp: React.FC<ShotProps>;
  /** 镜头动作，默认 "push"（缓推近 1.0→1.06）；锁死机位要显式写 "none"。 */
  camera?: CameraMove;
  /** 镜头幅度倍数，默认 1；0.5 更克制，1.5 更明显。 */
  intensity?: number;
  /** 转场，默认 "cut"（硬切）；"fade" 才走 7 帧淡入 + 36px 上滑。 */
  transition?: "cut" | "fade";
  /** 首屏页设 true：跳过整页转场，保证 frame 0 有内容。 */
  noFadeIn?: boolean;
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

/** 确定性镜头变换：只用 local 与固定周期正弦，逐帧可复现、无随机数。 */
const cameraTransform = (sl: number, slLen: number,
                         move: CameraMove, k: number): string => {
  const p = Math.min(1, Math.max(0, sl / Math.max(1, slLen)));
  const e = p * p * (3 - 2 * p); // smoothstep，页内匀速起止
  let x = 0, y = 0, scale = 1, rot = 0;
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
    case "none":
    default: break;
  }
  return `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) ` +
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

  const tr = (shot.transition === "fade" && !shot.noFadeIn)
    ? shotTransition(sl, slLen)
    : { opacity: 1, ty: 0 };
  const cam = cameraTransform(sl, slLen, shot.camera ?? "push", shot.intensity ?? 1);

  return (
    <Fill style={{ opacity: tr.opacity, transform: `translateY(${tr.ty}px)` }}>
      <Fill style={{ transform: cam, transformOrigin: "center center" }}>
        <Comp local={sl} len={slLen} at={at} />
      </Fill>
    </Fill>
  );
};
