import React from "react";

/**
 * 舞台上的物件。一支片只用一个舞台里的这几件，换页改状态，不换一套图形。
 * 颜色由调用方从画风色板传入。规范见 references/20-stage-and-props.md。
 */

export type PropPalette = {
  ink: string;
  paper: string;
  accent: string;
  line: string;
};

const font = '"Songti SC", "SimSun", Georgia, serif';

export const StageDesk: React.FC<{
  palette: PropPalette;
  local: number;
  children: React.ReactNode;
}> = ({ palette, local, children }) => {
  const drift = Math.sin(local / 48) * 10;
  return (
    <div style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          left: "-4%",
          right: "-4%",
          top: "62%",
          bottom: "-8%",
          background: `linear-gradient(180deg, ${palette.line} 0%, ${palette.ink} 55%)`,
          transform: `translateX(${drift.toFixed(2)}px)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: "18%",
          right: "18%",
          top: "8%",
          height: "58%",
          background: `radial-gradient(ellipse at 50% 70%, ${palette.paper}33 0%, transparent 72%)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          paddingBottom: 80,
        }}
      >
        {children}
      </div>
    </div>
  );
};

export const PaperSheet: React.FC<{
  palette: PropPalette;
  label: string;
  lines: string[];
  filled: number;
}> = ({ palette, label, lines, filled }) => (
  <div
    style={{
      width: 640,
      minHeight: 420,
      background: palette.paper,
      color: palette.ink,
      boxShadow: "0 28px 60px rgba(0,0,0,0.35)",
      padding: "36px 40px",
      transform: "rotate(-1.5deg)",
    }}
  >
    <div style={{ fontFamily: font, fontSize: 22, letterSpacing: 4, opacity: 0.6 }}>{label}</div>
    <div style={{ marginTop: 18, height: 2, background: palette.accent }} />
    {lines.map((text, i) => (
      <div
        key={text}
        style={{
          marginTop: 22,
          fontFamily: font,
          fontSize: 36,
          lineHeight: 1.3,
          opacity: i < filled ? 1 : 0.18,
          borderBottom: `1px solid ${palette.line}`,
          paddingBottom: 8,
        }}
      >
        {text}
      </div>
    ))}
  </div>
);

export const WaxStamp: React.FC<{
  palette: PropPalette;
  text: string;
  /** 0 未落，1 已经砸在纸上 */
  hit: number;
}> = ({ palette, text, hit }) => {
  const p = Math.max(0, Math.min(1, hit));
  return (
    <div
      style={{
        width: 220,
        height: 220,
        borderRadius: "50%",
        border: `10px solid ${palette.accent}`,
        color: palette.accent,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: font,
        fontSize: 42,
        letterSpacing: 4,
        transform: `scale(${(1.35 - 0.35 * p).toFixed(3)}) rotate(${(-18 + 18 * p).toFixed(2)}deg)`,
        opacity: 0.35 + 0.65 * p,
        boxShadow: p > 0.8 ? `0 12px 0 ${palette.ink}` : "none",
      }}
    >
      {text}
    </div>
  );
};

export const Balance: React.FC<{
  palette: PropPalette;
  left: string;
  right: string;
  /** -1 左沉，0 平，1 右沉 */
  tilt: number;
}> = ({ palette, left, right, tilt }) => {
  const t = Math.max(-1, Math.min(1, tilt));
  return (
    <div style={{ width: 860, color: palette.paper }}>
      <div
        style={{
          height: 8,
          background: palette.accent,
          transform: `rotate(${(t * -8).toFixed(2)}deg)`,
          transformOrigin: "center center",
        }}
      />
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 18 }}>
        <Pan palette={palette} text={left} hot={t < -0.2} />
        <Pan palette={palette} text={right} hot={t > 0.2} />
      </div>
    </div>
  );
};

const Pan: React.FC<{ palette: PropPalette; text: string; hot: boolean }> = ({ palette, text, hot }) => (
  <div
    style={{
      width: 300,
      padding: "28px 16px",
      textAlign: "center",
      background: hot ? palette.paper : "transparent",
      color: hot ? palette.ink : palette.paper,
      border: `2px solid ${palette.accent}`,
      fontFamily: font,
      fontSize: 40,
    }}
  >
    {text}
  </div>
);

export const Footpath: React.FC<{
  palette: PropPalette;
  steps: string[];
  lit: number;
}> = ({ palette, steps, lit }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 0 }}>
    {steps.map((text, i) => (
      <React.Fragment key={text}>
        {i > 0 ? (
          <div
            style={{
              width: 72,
              height: 4,
              background: i < lit ? palette.accent : palette.line,
            }}
          />
        ) : null}
        <div style={{ textAlign: "center", width: 180 }}>
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: "50%",
              margin: "0 auto 12px",
              background: i < lit ? palette.accent : "transparent",
              border: `3px solid ${palette.accent}`,
            }}
          />
          <div style={{ fontFamily: font, fontSize: 28, color: palette.paper }}>{text}</div>
        </div>
      </React.Fragment>
    ))}
  </div>
);

export const SourceTrays: React.FC<{
  palette: PropPalette;
  labels: string[];
  open: number;
}> = ({ palette, labels, open }) => (
  <div style={{ display: "flex", gap: 28 }}>
    {labels.map((text, i) => {
      const on = i === open;
      return (
        <div
          key={text}
          style={{
            width: 280,
            height: on ? 360 : 300,
            marginTop: on ? 0 : 60,
            background: palette.paper,
            color: palette.ink,
            borderTop: `8px solid ${palette.accent}`,
            boxShadow: "0 24px 40px rgba(0,0,0,0.28)",
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "center",
            padding: 24,
            fontFamily: font,
            fontSize: 40,
          }}
        >
          {text}
        </div>
      );
    })}
  </div>
);

export const KeptPile: React.FC<{
  palette: PropPalette;
  dropped: string;
  kept: string;
}> = ({ palette, dropped, kept }) => (
  <div style={{ display: "flex", gap: 48 }}>
    <div style={{ position: "relative" }}>
      <PaperSheet palette={palette} label="带不走" lines={[dropped]} filled={1} />
      <div
        style={{
          position: "absolute",
          left: 48,
          right: 48,
          top: "58%",
          height: 8,
          background: "#C83A2E",
        }}
      />
    </div>
    <PaperSheet palette={palette} label="留下" lines={[kept]} filled={1} />
  </div>
);

export const OpenFolder: React.FC<{
  palette: PropPalette;
  title: string;
  steps: string[];
  current: number;
}> = ({ palette, title, steps, current }) => (
  <div style={{ width: 760 }}>
    <div style={{ height: 36, background: palette.accent, borderRadius: "12px 12px 0 0" }} />
    <div style={{ background: palette.paper, padding: "28px 32px 36px", color: palette.ink }}>
      <div style={{ fontFamily: font, fontSize: 22, letterSpacing: 3 }}>{title}</div>
      {steps.map((text, i) => (
        <div
          key={text}
          style={{
            marginTop: 16,
            padding: "14px 18px",
            fontFamily: font,
            fontSize: 32,
            background: i === current ? palette.accent : "transparent",
            color: i === current ? palette.ink : palette.ink,
            opacity: i <= current ? 1 : 0.35,
          }}
        >
          {text}
        </div>
      ))}
    </div>
  </div>
);
