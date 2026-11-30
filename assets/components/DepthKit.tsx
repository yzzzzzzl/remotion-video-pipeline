import React from "react";
import { AbsoluteFill, Img, staticFile, interpolate, Easing } from "remotion";
import { det, withAlpha, Specular, SoftShadow } from "./LightKit";

/* ============================================================
   DepthKit — 3D / 透视 / 体积 / 破碎效果层（v1.11）

   解决的问题（用户反馈原话）：
     「希望漂浮的 3D 屏幕卡片、粒子柱状图、机械翻牌、3D 挤出立体字」
     「3D 网格透视、卡片翻转位移、碎片化炸开、镜头级缩放」
     「逐段连线就是一条折线，没有任何图像资产」

   全部纯 CSS 3D transform + SVG + Remotion API，零新增 npm 依赖，
   不用 three.js（会显著拖慢逐帧渲染）。所有角度/位移由 det() 派生，
   禁止 Math.random()，逐帧可复现。

   与 LightKit 的分工：DepthKit 做「体积」，LightKit 做「打光」。
   两者叠加才有 3D 感——只有 transform 没有投影和高光，看起来仍是纸片。
   ============================================================ */

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const ease = (x: number) => {
  const p = clamp01(x);
  return p * p * (3 - 2 * p);
};

/** 透视舞台：给子元素一个统一的 3D 观察机位。 */
export const PerspectiveStage: React.FC<{
  children: React.ReactNode;
  rotateX?: number;
  rotateY?: number;
  distance?: number;
  frame?: number;
  /** 机位缓慢摆动幅度（度），0 = 锁死。 */
  sway?: number;
  style?: React.CSSProperties;
}> = ({ children, rotateX = 0, rotateY = 0, distance = 1200, frame = 0, sway = 0, style }) => {
  const dx = sway ? Math.sin(frame / 95) * sway : 0;
  const dy = sway ? Math.cos(frame / 120) * sway * 0.6 : 0;
  return (
    <AbsoluteFill style={{ perspective: distance, perspectiveOrigin: "50% 42%", ...style }}>
      <AbsoluteFill
        style={{
          transformStyle: "preserve-3d",
          transform: `rotateX(${rotateX + dx}deg) rotateY(${rotateY + dy}deg)`,
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** 3D 透视网格（地平面 + 地平线辉光 + 向前流动）。 */
export const Grid3D: React.FC<{
  color?: string;
  frame?: number;
  tilt?: number;
  size?: number;
  glow?: string;
}> = ({ color = "#6FE3D2", frame = 0, tilt = 68, size = 64, glow = "#D2691E" }) => {
  const flow = (frame * 0.9) % size;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          left: "-50%",
          top: "18%",
          width: "200%",
          height: "150%",
          transform: `perspective(700px) rotateX(${tilt}deg) scale(1.25)`,
          transformOrigin: "50% 0%",
          backgroundImage: [
            `linear-gradient(${withAlpha(color, "66")} 1px, transparent 1px)`,
            `linear-gradient(90deg, ${withAlpha(color, "66")} 1px, transparent 1px)`,
          ].join(", "),
          backgroundSize: `${size}px ${size}px, ${size}px ${size}px`,
          backgroundPosition: `0 ${flow}px, ${flow}px 0`,
          maskImage: "linear-gradient(180deg, transparent 0%, #000 34%, #000 78%, transparent 100%)",
          WebkitMaskImage: "linear-gradient(180deg, transparent 0%, #000 34%, #000 78%, transparent 100%)",
          opacity: 0.55,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: "18%",
          height: 3,
          background: `linear-gradient(90deg, transparent, ${withAlpha(glow, "CC")}, transparent)`,
          boxShadow: `0 0 90px 24px ${withAlpha(glow, "55")}`,
        }}
      />
    </AbsoluteFill>
  );
};

export type Card3DProps = {
  local: number;
  delay?: number;
  index?: number;
  title?: string;
  label?: string;
  /** public/assets/ 下的相对路径，如 "assets/showroom.jpg"；不传则渲染色块屏幕。 */
  src?: string;
  accent?: string;
  surface?: string;
  text?: string;
  width?: number;
  height?: number;
  /** 翻转开始帧（相对本页），不传则不翻转只漂浮。 */
  flipAt?: number;
  /** 漂浮幅度（px）。 */
  float?: number;
  style?: React.CSSProperties;
};

/** 漂浮的 3D 屏幕卡片：进场 → 翻转 → 悬浮 → 投影 + 高光。 */
export const ScreenCard3D: React.FC<Card3DProps> = ({
  local,
  delay = 0,
  index = 0,
  title,
  label,
  src,
  accent = "#E9B44C",
  surface = "#122A21",
  text = "#F7F3EA",
  width = 420,
  height = 270,
  flipAt,
  float = 14,
  style,
}) => {
  const t = Math.max(0, local - delay - index * 7);
  const enter = ease(interpolate(t, [0, 22], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  }));
  const flip = flipAt === undefined
    ? 0
    : ease(interpolate(t, [flipAt, flipAt + 26], [0, 1], {
        extrapolateLeft: "clamp", extrapolateRight: "clamp",
      }));
  const bob = Math.sin(local / (46 + index * 9) + index * 1.7) * float;
  const tiltY = -14 + flip * 14 + Math.sin(local / (130 + index * 11) + index) * 4;
  const tiltX = 6 + Math.cos(local / (110 + index * 7)) * 2.5;

  return (
    <div
      style={{
        width,
        height,
        transformStyle: "preserve-3d",
        transform: `translateY(${(bob + (1 - enter) * 60).toFixed(2)}px) translateZ(${(enter * 40).toFixed(2)}px) rotateY(${tiltY.toFixed(2)}deg) rotateX(${tiltX.toFixed(2)}deg) scale(${(0.88 + enter * 0.12).toFixed(3)})`,
        opacity: enter,
        ...style,
      }}
    >
      <SoftShadow depth={1.4} style={{ width, height, borderRadius: 18, overflow: "hidden" }}>
        <div
          style={{
            position: "relative",
            width: "100%",
            height: "100%",
            background: `linear-gradient(150deg, ${surface} 0%, ${withAlpha(accent, "22")} 100%)`,
            border: `1px solid ${withAlpha(accent, "77")}`,
            borderRadius: 18,
            overflow: "hidden",
            color: text,
            fontFamily: '"Microsoft YaHei", "PingFang SC", sans-serif',
          }}
        >
          {src ? (
            <Img
              src={staticFile(src)}
              style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(0.82) contrast(1.06)" }}
            />
          ) : (
            <AbsoluteFill
              style={{
                backgroundImage: [
                  `repeating-linear-gradient(0deg, ${withAlpha(accent, "14")} 0px, ${withAlpha(accent, "14")} 1px, transparent 1px, transparent 7px)`,
                  `radial-gradient(ellipse at 30% 20%, ${withAlpha(accent, "33")} 0%, transparent 70%)`,
                ].join(", "),
              }}
            />
          )}
          {/* 屏幕玻璃高光 */}
          <Specular frame={local} intensity={0.3} period={190 + index * 17} />
          {label ? (
            <div
              style={{
                position: "absolute", left: 22, top: 18,
                fontFamily: '"Consolas", monospace', fontSize: 18,
                letterSpacing: "0.12em", color: accent,
              }}
            >
              {label}
            </div>
          ) : null}
          {title ? (
            <div
              style={{
                position: "absolute", left: 22, bottom: 20, right: 22,
                fontSize: 30, fontWeight: 700,
                textShadow: "0 2px 12px rgba(0,0,0,0.75)",
              }}
            >
              {title}
            </div>
          ) : null}
        </div>
      </SoftShadow>
    </div>
  );
};

/** 斜向卡片墙：多张 ScreenCard3D 按透视网格排布，整体带机位倾角。 */
export const CardWall3D: React.FC<{
  local: number;
  delay?: number;
  items?: { title?: string; label?: string; src?: string }[];
  cols?: number;
  rows?: number;
  accent?: string;
  gap?: number;
  cardWidth?: number;
  cardHeight?: number;
}> = ({
  local, delay = 0, items = [], cols = 3, rows = 2,
  accent = "#E9B44C", gap = 28, cardWidth = 340, cardHeight = 215,
}) => (
  <PerspectiveStage rotateY={-15} rotateX={7} distance={1500} frame={local} sway={2.5}>
    <AbsoluteFill
      style={{
        display: "flex", alignItems: "center", justifyContent: "center",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: `repeat(${cols}, ${cardWidth}px)`,
          gap,
          transform: "translateZ(60px)",
        }}
      >
        {Array.from({ length: cols * rows }, (_, i) => (
          <ScreenCard3D
            key={i}
            local={local}
            delay={delay}
            index={i}
            accent={accent}
            width={cardWidth}
            height={cardHeight}
            flipAt={12 + (i % 3) * 6}
            label={items[i]?.label ?? `CARD / ${String(i + 1).padStart(2, "0")}`}
            title={items[i]?.title}
            src={items[i]?.src}
          />
        ))}
      </div>
    </AbsoluteFill>
  </PerspectiveStage>
);

/** 粒子柱状图：每根柱带顶面 / 侧面（挤出感）+ 上浮粒子 + 底部辉光。 */
export const ParticleBars: React.FC<{
  local: number;
  delay?: number;
  values?: number[];
  accent?: string;
  accent2?: string;
  width?: number;
  height?: number;
  /** 每根柱的粒子数。 */
  particles?: number;
}> = ({
  local, delay = 0, values = [0.32, 0.58, 0.44, 0.86, 0.66, 0.95, 0.72],
  accent = "#E9B44C", accent2 = "#D2691E", width = 1180, height = 480, particles = 7,
}) => {
  const n = values.length;
  const barW = Math.min(96, (width / n) * 0.52);
  const step = width / n;
  return (
    <div style={{ position: "relative", width, height }}>
      {values.map((v, i) => {
        const t = Math.max(0, local - delay - i * 5);
        const grow = ease(interpolate(t, [0, 34], [0, 1], {
          extrapolateLeft: "clamp", extrapolateRight: "clamp",
        }));
        const breathe = 1 + 0.035 * Math.sin(local / (36 + i * 5) + i);
        const h = v * height * 0.82 * grow * breathe;
        const c = i % 2 === 0 ? accent : accent2;
        const x = i * step + (step - barW) / 2;
        return (
          <div key={i}>
            {/* 侧面（挤出） */}
            <div
              style={{
                position: "absolute", left: x + barW, bottom: 40,
                width: 18, height: h,
                transform: "skewY(38deg)", transformOrigin: "left bottom",
                background: `linear-gradient(180deg, ${withAlpha(c, "55")}, ${withAlpha(c, "18")})`,
                filter: "brightness(0.6)",
              }}
            />
            {/* 顶面 */}
            <div
              style={{
                position: "absolute", left: x, bottom: 40 + h,
                width: barW, height: 18,
                transform: "skewX(-42deg)", transformOrigin: "left bottom",
                background: withAlpha(c, "CC"),
              }}
            />
            {/* 正面 */}
            <div
              style={{
                position: "absolute", left: x, bottom: 40,
                width: barW, height: h,
                background: `linear-gradient(180deg, ${withAlpha(c, "F2")} 0%, ${withAlpha(c, "77")} 62%, ${withAlpha(c, "33")} 100%)`,
                border: `1px solid ${withAlpha(c, "CC")}`,
                boxShadow: `0 0 42px ${withAlpha(c, "66")}, inset 0 2px 0 rgba(255,255,255,0.5)`,
              }}
            />
            {/* 上浮粒子 */}
            {Array.from({ length: particles }, (_, j) => {
              const phase = det(i * 31 + j, 4);
              const y = ((local * (0.8 + phase * 1.4) + phase * 260) % 170);
              const px = x + det(i * 17 + j, 8) * barW;
              return (
                <div
                  key={j}
                  style={{
                    position: "absolute", left: px, bottom: 40 + h + y,
                    width: 3 + det(j, i) * 5, height: 3 + det(j, i) * 5,
                    borderRadius: "50%",
                    background: withAlpha(c, "CC"),
                    boxShadow: `0 0 10px ${withAlpha(c, "AA")}`,
                    opacity: (1 - y / 170) * 0.85,
                  }}
                />
              );
            })}
          </div>
        );
      })}
      {/* 地面辉光 */}
      <div
        style={{
          position: "absolute", left: 0, right: 0, bottom: 34, height: 4,
          background: `linear-gradient(90deg, transparent, ${withAlpha(accent, "AA")}, transparent)`,
          boxShadow: `0 0 60px 12px ${withAlpha(accent, "44")}`,
        }}
      />
    </div>
  );
};

const FLIP_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";

/** 机械翻牌（split-flap）：字符逐格翻到位，带上下半页与中缝。 */
export const FlipBoard: React.FC<{
  text: string;
  local: number;
  delay?: number;
  accent?: string;
  surface?: string;
  cell?: number;
}> = ({
  text, local, delay = 0, accent = "#E9B44C", surface = "#101A14", cell = 86,
}) => (
  <div style={{ display: "flex", gap: 10 }}>
    {text.split("").map((ch, i) => {
      const t = Math.max(0, local - delay - i * 6);
      const p = clamp01(interpolate(t, [0, 18], [0, 1], {
        extrapolateLeft: "clamp", extrapolateRight: "clamp",
      }));
      const fromCh = FLIP_CHARS[(i * 7 + 3) % FLIP_CHARS.length];
      const shown = p >= 0.5 ? ch : fromCh;
      const topRot = p < 0.5 ? -90 * (p / 0.5) : 0;
      const bottomRot = p < 0.5 ? 90 : 90 * (1 - (p - 0.5) / 0.5);
      const face: React.CSSProperties = {
        position: "absolute", left: 0, width: cell, height: cell / 2,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: '"Consolas", monospace', fontSize: cell * 0.62, fontWeight: 800,
        color: accent, background: surface,
        backfaceVisibility: "hidden", overflow: "hidden",
      };
      return (
        <div
          key={i}
          style={{
            position: "relative", width: cell, height: cell,
            background: surface, borderRadius: 6,
            boxShadow: `0 10px 26px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.16)`,
            border: `1px solid ${withAlpha(accent, "44")}`,
            perspective: 420,
          }}
        >
          {/* 上半：静止底 + 翻下的面 */}
          <div style={{ ...face, top: 0, alignItems: "flex-start", paddingTop: 8, borderBottom: "1px solid rgba(0,0,0,0.6)" }}>
            {shown}
          </div>
          <div
            style={{
              ...face, top: 0, alignItems: "flex-start", paddingTop: 8,
              transformOrigin: "bottom center", transform: `rotateX(${topRot}deg)`,
              background: `linear-gradient(180deg, ${surface}, ${withAlpha(accent, "22")})`,
            }}
          >
            {fromCh}
          </div>
          {/* 下半：翻起的面 */}
          <div style={{ ...face, bottom: 0, alignItems: "flex-end", paddingBottom: 8 }}>
            {shown}
          </div>
          <div
            style={{
              ...face, bottom: 0, alignItems: "flex-end", paddingBottom: 8,
              transformOrigin: "top center", transform: `rotateX(${bottomRot}deg)`,
              background: `linear-gradient(0deg, ${surface}, ${withAlpha(accent, "18")})`,
            }}
          >
            {shown}
          </div>
          {/* 中缝 */}
          <div style={{ position: "absolute", left: 0, right: 0, top: cell / 2 - 1, height: 2, background: "rgba(0,0,0,0.8)" }} />
        </div>
      );
    })}
  </div>
);

/** 3D 挤出立体字：多层 text-shadow 造厚度 + 机位摆动 + 扫光。 */
export const ExtrudeText: React.FC<{
  children: string;
  local?: number;
  size?: number;
  depth?: number;
  color?: string;
  side?: string;
  accent?: string;
  sway?: number;
}> = ({
  children, local = 0, size = 190, depth = 14,
  color = "#F7F3EA", side = "#7A4A1E", accent = "#E9B44C", sway = 6,
}) => {
  const layers = Array.from({ length: depth }, (_, i) =>
    `${i + 1}px ${i + 1}px 0 ${side}`
  ).join(", ");
  const rotY = Math.sin(local / 110) * sway;
  const rotX = Math.cos(local / 140) * sway * 0.35;
  return (
    <div style={{ perspective: 900, position: "relative" }}>
      <div
        style={{
          transform: `rotateY(${rotY.toFixed(2)}deg) rotateX(${rotX.toFixed(2)}deg)`,
          fontFamily: '"Microsoft YaHei", "PingFang SC", sans-serif',
          fontSize: size, fontWeight: 900, letterSpacing: "0.02em",
          color,
          textShadow: `${layers}, 0 ${depth + 8}px ${depth * 2}px rgba(0,0,0,0.55), 0 0 64px ${withAlpha(accent, "88")}`,
          WebkitTextStroke: `1px ${withAlpha(accent, "66")}`,
        }}
      >
        {children}
      </div>
      <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
        <Specular frame={local} intensity={0.22} period={160} />
      </div>
    </div>
  );
};

/** 碎片化炸开：把整页内容切成 rows×cols 块，各块按确定性方向飞散。 */
export const Shatter: React.FC<{
  local: number;
  delay?: number;
  rows?: number;
  cols?: number;
  /** 炸开持续帧数。 */
  duration?: number;
  /** true = 反向（碎片聚拢成画面）。 */
  assemble?: boolean;
  children: React.ReactNode;
}> = ({ local, delay = 0, rows = 4, cols = 6, duration = 30, assemble = false, children }) => {
  const raw = interpolate(local - delay, [0, duration], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const p = assemble ? 1 - raw : raw;
  return (
    <AbsoluteFill>
      {Array.from({ length: rows * cols }, (_, idx) => {
        const r = Math.floor(idx / cols);
        const c = idx % cols;
        const top = (r / rows) * 100;
        const left = (c / cols) * 100;
        const bottom = 100 - ((r + 1) / rows) * 100;
        const right = 100 - ((c + 1) / cols) * 100;
        const ang = det(idx, 1) * Math.PI * 2;
        const dist = 120 + det(idx, 2) * 520;
        const dx = Math.cos(ang) * dist * p;
        const dy = Math.sin(ang) * dist * p;
        const rot = (det(idx, 3) - 0.5) * 80 * p;
        return (
          <div
            key={idx}
            style={{
              position: "absolute", inset: 0,
              clipPath: `inset(${top}% ${right}% ${bottom}% ${left}%)`,
              transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) rotate(${rot.toFixed(1)}deg)`,
              opacity: 1 - p * 0.85,
              boxShadow: p > 0.05 ? "0 18px 40px rgba(0,0,0,0.6)" : "none",
            }}
          >
            <AbsoluteFill>{children}</AbsoluteFill>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/** 漂浮碎片 / 光尘场：给实拍或黑场加「有东西在飘」的体积感。 */
export const FloatField: React.FC<{
  local: number;
  count?: number;
  color?: string;
  accent?: string;
  /** 碎片形态：square 方片 / dot 光点。 */
  shape?: "square" | "dot";
}> = ({ local, count = 26, color = "#F7F3EA", accent = "#E9B44C", shape = "square" }) => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {Array.from({ length: count }, (_, i) => {
      const x = det(i, 11) * 100;
      const y = ((det(i, 12) * 100 + local * (0.12 + det(i, 13) * 0.28)) % 110) - 5;
      const w = 6 + det(i, 14) * (shape === "square" ? 42 : 14);
      const rot = det(i, 15) * 90 + local * (det(i, 16) - 0.5) * 0.8;
      const c = i % 4 === 0 ? accent : color;
      return (
        <div
          key={i}
          style={{
            position: "absolute", left: `${x}%`, top: `${y}%`,
            width: w, height: shape === "square" ? w * (0.5 + det(i, 17)) : w,
            borderRadius: shape === "dot" ? "50%" : 2,
            transform: `rotate(${rot.toFixed(1)}deg) translateZ(${(det(i, 18) * 120).toFixed(0)}px)`,
            background: shape === "dot"
              ? `radial-gradient(circle, ${withAlpha(c, "CC")} 0%, transparent 70%)`
              : `linear-gradient(135deg, ${withAlpha(c, "AA")}, ${withAlpha(c, "22")})`,
            border: shape === "square" ? `1px solid ${withAlpha(c, "55")}` : "none",
            boxShadow: `0 8px 22px rgba(0,0,0,0.35)`,
            opacity: 0.25 + det(i, 19) * 0.6,
          }}
        />
      );
    })}
  </AbsoluteFill>
);

/** 数字冲击页：翻牌 + 挤出字 + 辉光的组合，开场 15 秒第 1 拍可直接用。 */
export const NumberImpact: React.FC<{
  value: string;
  local: number;
  delay?: number;
  accent?: string;
  label?: string;
}> = ({ value, local, delay = 0, accent = "#E9B44C", label }) => (
  <AbsoluteFill
    style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 28 }}
  >
    <FlipBoard text={value} local={local} delay={delay} accent={accent} />
    {label ? (
      <div
        style={{
          fontFamily: '"Microsoft YaHei", sans-serif', fontSize: 34,
          letterSpacing: "0.3em", color: withAlpha(accent, "CC"),
          textShadow: `0 0 30px ${withAlpha(accent, "88")}`,
        }}
      >
        {label}
      </div>
    ) : null}
  </AbsoluteFill>
);
