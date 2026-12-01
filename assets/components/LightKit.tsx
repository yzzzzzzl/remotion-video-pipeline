import React from "react";
import { AbsoluteFill, useCurrentFrame, interpolate, staticFile } from "remotion";

/* ============================================================
   LightKit — 质感 / 光照层（v1.11）

   解决的问题（用户反馈原话）：
     「零投影层次、零发光、零景深——CSS 平涂没有光照模型」
     「还少高频细节——纹理、噪点、渐变、投影、3D 高光这些让画面有厚度的东西」

   用法：用 <LightStage preset="window"> 包住任意镜头页；
   preset 决定整页的底色 / 主光 / 补光 / 轮廓光 / 暗角 / 颗粒 / 色温，
   切换 preset 就是一次「明暗段落切换」（直接喂给 visual_parity.py 的 lum_std）。

   约束：
   - 纯 React + Remotion + 原生 CSS/SVG，零新增 npm 依赖。
   - 全部确定性：禁止 Math.random()；伪随机一律走 det(i, k) 的 sin hash。
   - 可脱离 StyleKit / Chrome 单独使用；palette 可注入画风色板。
   ============================================================ */

/** 确定性伪随机（0~1）。同一 (i,k) 永远同值，逐帧渲染不抖动。 */
export const det = (i: number, k = 0): number => {
  const x = Math.sin(i * 127.1 + k * 311.7 + 0.137) * 43758.5453123;
  return x - Math.floor(x);
};

/** #RRGGBB + 2 位 alpha → 8 位 hex；已是 8 位则原样返回。 */
export const withAlpha = (hex: string, a: string): string =>
  hex.length === 7 ? `${hex}${a}` : hex;

export type LightPreset =
  | "light"    // 米白亮场：卡片 / 解释 / 排版
  | "dark"     // 深绿暗场：观点 / 冲击 / 数字
  | "black"    // 纯黑场：碎片墙 / 终端 / 章节换气
  | "window"   // 暖调实拍展厅：拱窗、绿植、斜向窗光
  | "gold"     // 深绿 + 金色辉光：结论 / 高光时刻
  | "terminal" // 黑底终端：数据 / 代码 / 拆解
  | "none";    // 不接管底色（由 StyleStage 负责）

export type LightPalette = {
  bg?: string;
  surface?: string;
  text?: string;
  accent?: string;
};

export type LightPresetSpec = {
  label: string;
  bg: string;
  surface: string;
  text: string;
  accent: string;
  key: string;      // 主光颜色
  fill: string;     // 补光颜色
  rim: string;      // 轮廓光颜色
  keyAt: string;    // 主光位置（CSS radial-gradient 的 at）
  vignette: number; // 0~0.9
  grain: number;    // 0~0.3
  glow: number;     // 0~1
  temp: "warm" | "cool" | "neutral";
  chrome: "full" | "minimal" | "none"; // 常驻框显隐，见 SceneKit
};

/** 默认色板取自「深绿 #1B3B2F + 米白 + 橙 + 金 + 纯黑」的混合质感参考。 */
export const LIGHT_PRESETS: Record<LightPreset, LightPresetSpec> = {
  light: {
    label: "米白亮场 · 排版 / 解释", bg: "#F7F3EA", surface: "#FFFDF7",
    text: "#1B3B2F", accent: "#D2691E",
    key: "#FFE7BC", fill: "#E8EFE6", rim: "#FFFFFF", keyAt: "28% 18%",
    vignette: 0.18, grain: 0.09, glow: 0.25, temp: "warm", chrome: "full",
  },
  dark: {
    label: "深绿暗场 · 观点 / 冲击", bg: "#1B3B2F", surface: "#244B3B",
    text: "#F7F3EA", accent: "#E08A3C",
    key: "#C9A227", fill: "#2E6B4F", rim: "#F0C46A", keyAt: "72% 22%",
    vignette: 0.52, grain: 0.12, glow: 0.55, temp: "warm", chrome: "minimal",
  },
  black: {
    label: "纯黑场 · 碎片 / 换气", bg: "#050706", surface: "#101614",
    text: "#F7F3EA", accent: "#E9B44C",
    key: "#E9B44C", fill: "#1B3B2F", rim: "#FFFFFF", keyAt: "50% 42%",
    vignette: 0.72, grain: 0.14, glow: 0.7, temp: "neutral", chrome: "none",
  },
  window: {
    label: "暖调实拍展厅 · 拱窗 / 绿植 / 窗光", bg: "#C9B596", surface: "#EDE0C8",
    text: "#213A2C", accent: "#D2691E",
    key: "#FFE3AF", fill: "#9FB39A", rim: "#FFF4D6", keyAt: "22% 12%",
    vignette: 0.34, grain: 0.15, glow: 0.5, temp: "warm", chrome: "none",
  },
  gold: {
    label: "深绿 + 金辉 · 结论 / 高光", bg: "#122A21", surface: "#1B3B2F",
    text: "#F7F3EA", accent: "#E9B44C",
    key: "#FFD77A", fill: "#3A6B4C", rim: "#FFF0C2", keyAt: "50% 38%",
    vignette: 0.6, grain: 0.11, glow: 0.85, temp: "warm", chrome: "minimal",
  },
  terminal: {
    label: "黑底终端 · 数据 / 代码", bg: "#070B09", surface: "#0E1612",
    text: "#B6E388", accent: "#6FE3D2",
    key: "#6FE3D2", fill: "#123028", rim: "#B6E388", keyAt: "50% 60%",
    vignette: 0.66, grain: 0.12, glow: 0.45, temp: "cool", chrome: "minimal",
  },
  none: {
    label: "不接管底色", bg: "transparent", surface: "transparent",
    text: "inherit", accent: "inherit",
    key: "#FFFFFF", fill: "#FFFFFF", rim: "#FFFFFF", keyAt: "50% 50%",
    vignette: 0, grain: 0, glow: 0, temp: "neutral", chrome: "full",
  },
};

/**
 * 图层：胶片颗粒 / 噪点。
 *
 * v1.11.1 性能修复：旧版用 SVG feTurbulence 每帧全屏重算分形噪声，
 * 实测 1920×1080 渲染掉到约 1.2s/帧，长片无法交付。
 * 现改为一张预生成的 512×512 灰度噪点贴图平铺，视觉一致、确定性不变、
 * 渲染快一个数量级。贴图随组件一起交付：assets/media/noise.png，
 * 落地时拷到工程 public/assets/noise.png（staticFile 读 public/ 根目录）。
 *
 * 外观：细颗粒 + 缓慢漂移；seed 决定起始偏移，frequency 决定平铺尺度。
 */
export const Grain: React.FC<{
  opacity?: number;
  seed?: number;
  frame?: number;
  frequency?: number;
}> = ({ opacity = 0.1, seed = 7, frame, frequency = 0.82 }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const dx = Math.sin(t / 37) * 3;
  const dy = Math.cos(t / 43) * 3;
  const tile = Math.round(512 * (0.82 / frequency));
  const ox = ((seed * 97) % tile + dx + tile) % tile;
  const oy = ((seed * 53) % tile + dy + tile) % tile;
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        inset: -8,
        opacity,
        mixBlendMode: "overlay",
        backgroundImage: `url(${staticFile("assets/noise.png")})`,
        backgroundRepeat: "repeat",
        backgroundSize: `${tile}px ${tile}px`,
        backgroundPosition: `${ox.toFixed(1)}px ${oy.toFixed(1)}px`,
      }}
    />
  );
};

/** 图层：柔和主光 + 补光，带极缓慢漂移，制造「窗光在动」。 */
export const KeyLight: React.FC<{
  color: string;
  fill: string;
  at?: string;
  frame?: number;
  intensity?: number;
}> = ({ color, fill, at = "28% 18%", frame, intensity = 1 }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const drift = Math.sin(t / 160) * 3;
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        backgroundImage: [
          `radial-gradient(ellipse at calc(${at.split(" ")[0]} + ${drift.toFixed(2)}%) ${at.split(" ")[1] ?? "40%"}, ${withAlpha(color, "66")} 0%, transparent 58%)`,
          `radial-gradient(ellipse at 80% 84%, ${withAlpha(fill, "55")} 0%, transparent 62%)`,
          `linear-gradient(160deg, ${withAlpha(color, "18")} 0%, transparent 46%, ${withAlpha(fill, "22")} 100%)`,
        ].join(", "),
        opacity: intensity,
      }}
    />
  );
};

/** 图层：斜向窗光柱 + 拱窗形光斑（暖调实拍展厅专用）。 */
export const WindowLight: React.FC<{
  color?: string;
  frame?: number;
  intensity?: number;
}> = ({ color = "#FFE3AF", frame, intensity = 1 }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const shift = Math.sin(t / 210) * 18;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: intensity }}>
      {/* 三道斜向体积光 */}
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: `${8 + i * 27 + shift * 0.25}%`,
            top: "-20%",
            width: `${16 + i * 4}%`,
            height: "150%",
            transform: "skewX(-22deg)",
            background: `linear-gradient(90deg, transparent 0%, ${withAlpha(color, i === 0 ? "3A" : "22")} 45%, transparent 100%)`,
            filter: "blur(18px)",
          }}
        />
      ))}
      {/* 拱窗形状的光源 */}
      <div
        style={{
          position: "absolute",
          left: "9%",
          top: "8%",
          width: "26%",
          height: "62%",
          borderRadius: "50% 50% 4px 4px / 26% 26% 4px 4px",
          background: `radial-gradient(ellipse at 50% 24%, ${withAlpha(color, "B0")} 0%, ${withAlpha(color, "44")} 62%, transparent 100%)`,
          filter: "blur(10px)",
          boxShadow: `0 0 160px 60px ${withAlpha(color, "33")}`,
        }}
      />
    </AbsoluteFill>
  );
};

/** 图层：金色 / 强调色辉光（呼吸式，非闪烁），可直接叠在数字或标题下。 */
export const Glow: React.FC<{
  color?: string;
  frame?: number;
  intensity?: number;
  at?: string;
}> = ({ color = "#E9B44C", frame, intensity = 1, at = "50% 50%" }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const pulse = 0.88 + 0.12 * Math.sin(t / 48);
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        backgroundImage: [
          `radial-gradient(ellipse at ${at}, ${withAlpha(color, "66")} 0%, ${withAlpha(color, "22")} 28%, transparent 62%)`,
          `radial-gradient(ellipse at ${at}, transparent 46%, ${withAlpha(color, "18")} 58%, transparent 76%)`,
        ].join(", "),
        opacity: intensity * pulse,
        mixBlendMode: "screen",
      }}
    />
  );
};

/** 图层：景深外的散景光斑（确定性位置 + 高斯模糊），给实拍/暗场加前后景。 */
export const Bokeh: React.FC<{
  color?: string;
  count?: number;
  frame?: number;
  maxSize?: number;
}> = ({ color = "#FFD77A", count = 14, frame, maxSize = 90 }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", filter: "blur(14px)", opacity: 0.5 }}>
      {Array.from({ length: count }, (_, i) => {
        const x = det(i, 1) * 100;
        const y = det(i, 2) * 100;
        const s = 18 + det(i, 3) * maxSize;
        const drift = Math.sin(t / (90 + i * 7) + i) * 10;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: `${x}%`,
              top: `${y}%`,
              width: s,
              height: s,
              borderRadius: "50%",
              transform: `translateY(${drift.toFixed(2)}px)`,
              background: `radial-gradient(circle at 38% 34%, ${withAlpha(color, "AA")} 0%, ${withAlpha(color, "33")} 58%, transparent 72%)`,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

/** 图层：背景虚化（景深）。放在主体下层，包住需要被虚化的背景内容。 */
export const DepthBlur: React.FC<{
  px?: number;
  scale?: number;
  frame?: number;
  children?: React.ReactNode;
}> = ({ px = 14, scale = 1.12, frame, children }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const push = 1 + (scale - 1) * (0.85 + 0.15 * Math.sin(t / 180));
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        filter: `blur(${px}px) saturate(0.86) brightness(0.9)`,
        transform: `scale(${push.toFixed(4)})`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

/** 图层：暗角。强度 0~1，颜色可换（深绿暗角比纯黑更有质感）。 */
export const Vignette: React.FC<{
  strength?: number;
  color?: string;
}> = ({ strength = 0.4, color = "#000000" }) => (
  <AbsoluteFill
    style={{
      pointerEvents: "none",
      background: `radial-gradient(ellipse at 50% 46%, transparent 34%, ${withAlpha(color, "00")} 48%, ${withAlpha(color, Math.min(255, Math.round(strength * 255)).toString(16).padStart(2, "0"))} 100%)`,
    }}
  />
);

/** 图层：3D 高光 / 斜面。盖在卡片或立体字上，扫光条按帧推进。 */
export const Specular: React.FC<{
  frame?: number;
  color?: string;
  angle?: number;
  intensity?: number;
  period?: number;
}> = ({ frame, color = "#FFFFFF", angle = 115, intensity = 0.28, period = 150 }) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const pos = ((t % period) / period) * 220 - 60;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          inset: "-40%",
          transform: `rotate(${angle}deg) translateX(${pos.toFixed(2)}%)`,
          background: `linear-gradient(90deg, transparent 42%, ${withAlpha(color, "00")} 47%, ${withAlpha(color, "88")} 50%, ${withAlpha(color, "00")} 53%, transparent 58%)`,
          opacity: intensity,
          mixBlendMode: "screen",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          boxShadow: `inset 0 1px 0 ${withAlpha(color, "55")}, inset 0 -18px 34px rgba(0,0,0,0.28)`,
          opacity: intensity * 1.6,
        }}
      />
    </AbsoluteFill>
  );
};

/** 图层：统一调色蒙版。暖调 / 冷调 / 中性，把实拍素材压进同一套色板。 */
export const ColorGrade: React.FC<{ temp?: "warm" | "cool" | "neutral"; strength?: number }> = ({
  temp = "warm",
  strength = 0.12,
}) => {
  const tint = temp === "warm" ? "#D2691E" : temp === "cool" ? "#2A7F9E" : "#808080";
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        backgroundColor: tint,
        opacity: strength,
        mixBlendMode: "soft-light",
      }}
    />
  );
};

/** 接触阴影 + 环境阴影：让卡片 / 数字「离地」，而不是贴在平涂底上。 */
export const SoftShadow: React.FC<{
  children: React.ReactNode;
  depth?: number;
  color?: string;
  style?: React.CSSProperties;
}> = ({ children, depth = 1, color = "#000000", style }) => (
  <div
    style={{
      boxShadow: [
        `0 ${2 * depth}px ${4 * depth}px ${withAlpha(color, "26")}`,
        `0 ${12 * depth}px ${28 * depth}px ${withAlpha(color, "40")}`,
        `0 ${36 * depth}px ${72 * depth}px ${withAlpha(color, "33")}`,
        `inset 0 1px 0 rgba(255,255,255,0.28)`,
      ].join(", "),
      ...style,
    }}
  >
    {children}
  </div>
);

export type LightStageProps = {
  preset?: LightPreset;
  /** 注入 style-lib 的色板，覆盖 preset 的底色与强调色（不改光照模型）。 */
  palette?: LightPalette;
  /** 整体强度倍数 0~2，默认 1。 */
  intensity?: number;
  /** 关掉颗粒层（调试用）。 */
  showGrain?: boolean;
  /** 关掉暗角（调试用）。 */
  showVignette?: boolean;
  /** 额外加散景光斑（实拍 / 暗场推荐）。 */
  bokeh?: boolean;
  /** 手动指定帧号；不传则用 useCurrentFrame()。 */
  frame?: number;
  style?: React.CSSProperties;
  children?: React.ReactNode;
};

/**
 * 一页的光照舞台。结构上就带「前中后景」：
 *   底色 → 主/补光 → 窗光/辉光 → 散景 → children → 颗粒 → 暗角 → 调色
 * 换 preset 即换明暗段落；同一支片允许多个 preset，色板仍由 palette 保持统一。
 */
export const LightStage: React.FC<LightStageProps> = ({
  preset = "light",
  palette,
  intensity = 1,
  showGrain = true,
  showVignette = true,
  bokeh = false,
  frame,
  style,
  children,
}) => {
  const f = useCurrentFrame();
  const t = frame ?? f;
  const s = LIGHT_PRESETS[preset] ?? LIGHT_PRESETS.light;
  const bg = palette?.bg ?? s.bg;
  const accent = palette?.accent ?? s.accent;
  const k = Math.max(0, Math.min(2, intensity));

  return (
    <AbsoluteFill
      style={{
        backgroundColor: bg,
        color: palette?.text ?? s.text,
        overflow: "hidden",
        ...style,
      }}
    >
      {preset !== "none" ? (
        <>
          <KeyLight color={s.key} fill={s.fill} at={s.keyAt} frame={t} intensity={k} />
          {preset === "window" ? <WindowLight color={s.key} frame={t} intensity={k} /> : null}
          <Glow color={accent} frame={t} intensity={s.glow * k} at={s.keyAt} />
          {bokeh ? <Bokeh color={s.rim} frame={t} /> : null}
        </>
      ) : null}

      {children}

      {preset !== "none" && showGrain ? (
        <Grain opacity={s.grain * k} seed={preset.length + 3} frame={t} />
      ) : null}
      {showVignette && s.vignette > 0 ? (
        <Vignette strength={s.vignette * k} />
      ) : null}
      {preset !== "none" ? <ColorGrade temp={s.temp} strength={0.1 * k} /> : null}
    </AbsoluteFill>
  );
};

/** 便捷：把 preset 的色板导出成 CSS 变量，供场景组件与动效组件取色。 */
export const lightVars = (preset: LightPreset, palette?: LightPalette): React.CSSProperties => {
  const s = LIGHT_PRESETS[preset] ?? LIGHT_PRESETS.light;
  return {
    "--light-bg": palette?.bg ?? s.bg,
    "--light-surface": palette?.surface ?? s.surface,
    "--light-text": palette?.text ?? s.text,
    "--light-accent": palette?.accent ?? s.accent,
    "--light-rim": s.rim,
  } as React.CSSProperties;
};

/** 便捷：页内缓慢呼吸的透明度 / 位移，用于「永动小元素」，避免长页静止。 */
export const breathe = (frame: number, period = 90, lo = 0.86, hi = 1): number =>
  interpolate(Math.sin(frame / period), [-1, 1], [lo, hi]);
