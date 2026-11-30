import React from "react";
import { AbsoluteFill, Img, staticFile, interpolate } from "remotion";
import type { ShotDef, ShotProps } from "./ShotEngine";
import {
  LightStage, LightPreset, LightPalette, lightVars, det, withAlpha,
  Glow, Bokeh, Specular, DepthBlur, WindowLight,
} from "./LightKit";
import {
  PerspectiveStage, Grid3D, ScreenCard3D, CardWall3D,
  ExtrudeText, Shatter, FloatField, NumberImpact,
} from "./DepthKit";

/* ============================================================
   SceneKit — 构图 / 场景层（v1.11）

   解决的问题（用户反馈原话）：
     「七章共用『左上章标 + 右上圆章 + 中间文字框 + 底部黑字幕条 + 右下帧号』
       的固定框，留白率极高」
     「希望每屏构图都不同（满屏实拍 / 居中立体字 / 三卡横排 / 斜向卡片墙），
       主体占比大」
     「40~60 秒 20 格里换 8~10 种场景」

   核心概念修正：**画风统一 ≠ 构图统一**。
   一支片仍然只有 1 个画风 slug（色板/字体/材质统一），
   但「场景类型」是独立维度，必须逐页轮换。
   v1.9~v1.10 把这两件事混在一起，用「整片不换皮」把构图也锁死了。

   用法：ShotDef 里写 scene / light / chrome，ShotSequence 透传给 SceneFrame。
   ============================================================ */

export type SceneType =
  | "fullbleed"        // 满屏实拍（暖调展厅 / 拱窗 / 绿植 / 窗光）
  | "center-type"      // 居中 3D 挤出立体字
  | "triple-card"      // 三卡横排
  | "diagonal-wall"    // 斜向卡片墙
  | "terminal"         // 黑底终端
  | "fragment-wall"    // 纯黑碎片墙
  | "number-impact"    // 大数字冲击
  | "perspective-grid" // 3D 网格透视
  | "picture-in-picture" // 画中画实拍 + 侧栏关键词
  | "caption-lead";    // 极简留白（唯一允许高留白的场景）

export type ChromeMode = "full" | "minimal" | "none";

export type SceneRecipe = {
  label: string;
  light: LightPreset;
  camera: string;      // 对应 ShotEngine.CameraMove
  chrome: ChromeMode;
  /** 主体在 1920×1080 画面里的最小面积占比（0~1）。 */
  subjectRatio: number;
  /** 建议单页时长上限（秒）。 */
  maxSeconds: number;
  /** 必挂质感层，至少 3 项（17-material-light.md）。 */
  texture: string[];
  /** 需要的资产类型；null = 纯代码。 */
  asset: "photo" | "video" | "none";
  /** 这页的主动作（motion-lib 语义动作）。 */
  motion: string;
};

/** 10 种场景配方。明暗 preset 刻意交错，直接产出 lum_std 的段落起伏。 */
export const SCENE_RECIPES: Record<SceneType, SceneRecipe> = {
  fullbleed: {
    label: "满屏实拍 · 暖调展厅", light: "window", camera: "dolly-in", chrome: "none",
    subjectRatio: 0.85, maxSeconds: 3.0, texture: ["窗光", "景深虚化", "颗粒", "暗角"],
    asset: "photo", motion: "遮罩揭示 + 缓推近",
  },
  "center-type": {
    label: "居中 3D 挤出立体字", light: "gold", camera: "crash-zoom", chrome: "none",
    subjectRatio: 0.62, maxSeconds: 2.5, texture: ["挤出厚度", "金色辉光", "扫光高光", "投影"],
    asset: "none", motion: "数字/文字冲屏 + 镜头急推",
  },
  "triple-card": {
    label: "三卡横排 · 悬浮屏幕", light: "light", camera: "parallax", chrome: "minimal",
    subjectRatio: 0.7, maxSeconds: 4.0, texture: ["卡片投影", "玻璃高光", "颗粒", "渐变"],
    asset: "none", motion: "逐项错峰进场 + 卡片翻转",
  },
  "diagonal-wall": {
    label: "斜向 3D 卡片墙", light: "dark", camera: "orbit", chrome: "minimal",
    subjectRatio: 0.82, maxSeconds: 3.5, texture: ["3D 透视", "卡片投影", "辉光", "暗角"],
    asset: "none", motion: "卡片翻转位移 + 机位环绕",
  },
  terminal: {
    label: "黑底终端 / 数据轨", light: "terminal", camera: "push", chrome: "minimal",
    subjectRatio: 0.66, maxSeconds: 4.0, texture: ["扫描线", "荧光辉光", "颗粒", "暗角"],
    asset: "none", motion: "打字机 + 光标闪烁",
  },
  "fragment-wall": {
    label: "纯黑碎片墙", light: "black", camera: "shatter-out", chrome: "none",
    subjectRatio: 0.75, maxSeconds: 2.5, texture: ["碎片投影", "金色边缘光", "颗粒", "强暗角"],
    asset: "none", motion: "碎片化炸开 / 聚拢",
  },
  "number-impact": {
    label: "大数字冲击（179 型）", light: "black", camera: "crash-zoom", chrome: "none",
    subjectRatio: 0.6, maxSeconds: 2.0, texture: ["机械翻牌厚度", "金色辉光", "投影", "颗粒"],
    asset: "none", motion: "翻牌计数 + 镜头急推",
  },
  "perspective-grid": {
    label: "3D 网格透视", light: "dark", camera: "dolly-in", chrome: "minimal",
    subjectRatio: 0.72, maxSeconds: 3.5, texture: ["透视网格", "地平线辉光", "景深虚化", "渐变"],
    asset: "none", motion: "网格流动 + 推近",
  },
  "picture-in-picture": {
    label: "画中画实拍 + 侧栏", light: "light", camera: "pan-right", chrome: "full",
    subjectRatio: 0.68, maxSeconds: 4.5, texture: ["实拍景深", "卡片投影", "颗粒", "细描边"],
    asset: "photo", motion: "示例图缩放 + 关键词点亮",
  },
  "caption-lead": {
    label: "极简留白 / 收束", light: "gold", camera: "pull", chrome: "minimal",
    subjectRatio: 0.45, maxSeconds: 3.0, texture: ["柔和窗光", "金色辉光", "颗粒", "暗角"],
    asset: "none", motion: "金句浮出 + 缓拉",
  },
};

export const SCENE_TYPES = Object.keys(SCENE_RECIPES) as SceneType[];

/**
 * 确定性场景轮换：给 N 个镜头页分配场景类型。
 * 保证相邻页不同、尽量覆盖 minDistinct 种，且明暗 preset 交替。
 * 分镜阶段直接调用，避免 agent 手写镜头表时又退回「一屏一句同一版式」。
 */
export const pickSceneSequence = (
  count: number,
  seed = 1,
  minDistinct = 8,
): SceneType[] => {
  if (count <= 0) return [];
  const want = Math.max(1, Math.min(minDistinct, SCENE_TYPES.length, count));
  // 用 det() 做确定性洗牌，不依赖 Math.random()
  const pool = SCENE_TYPES
    .map((s) => ({ s, k: det(SCENE_TYPES.indexOf(s), seed) }))
    .sort((a, b) => a.k - b.k)
    .map((x) => x.s)
    .slice(0, want);
  const out: SceneType[] = [];
  let prevLight = "";
  for (let i = 0; i < count; i++) {
    let pick = pool[i % pool.length];
    // 相邻页场景不同；若明暗也相同，往后挪一格找互补明暗
    if (i > 0 && pick === out[i - 1]) pick = pool[(i + 1) % pool.length];
    if (prevLight && SCENE_RECIPES[pick].light === prevLight) {
      const alt = pool.find((s) => s !== out[i - 1] && SCENE_RECIPES[s].light !== prevLight);
      if (alt) pick = alt;
    }
    out.push(pick);
    prevLight = SCENE_RECIPES[pick].light;
  }
  return out;
};

/** 质检：返回场景序列的问题清单（空数组 = 合格）。 */
export const validateSceneSequence = (seq: SceneType[], minDistinct = 8): string[] => {
  const issues: string[] = [];
  const distinct = new Set(seq).size;
  if (distinct < Math.min(minDistinct, seq.length)) {
    issues.push(`场景种类 ${distinct} < ${Math.min(minDistinct, seq.length)}：构图太单一`);
  }
  for (let i = 1; i < seq.length; i++) {
    if (seq[i] === seq[i - 1]) issues.push(`第 ${i} 页与上一页场景相同（${seq[i]}）`);
  }
  const lights = new Set(seq.map((s) => SCENE_RECIPES[s].light));
  if (lights.size < 3) issues.push(`明暗 preset 只有 ${lights.size} 种，lum_std 会挂`);
  const noPhoto = seq.every((s) => SCENE_RECIPES[s].asset === "none");
  if (noPhoto && seq.length >= 4) issues.push("整段无任何实拍/图像资产页");
  const darkScenes = seq.filter((s) =>
    ["dark", "black", "terminal"].includes(SCENE_RECIPES[s].light)).length;
  if (darkScenes / Math.max(1, seq.length) < 0.25) {
    issues.push("暗场页不足 25%，lum_std / dark_ratio 会挂");
  }
  const flat = seq.filter((s) => SCENE_RECIPES[s].subjectRatio < 0.6).length;
  if (flat / Math.max(1, seq.length) > 0.25) issues.push("低主体占比页超过 25%，留白过多");
  return issues;
};

/** 常驻层按场景等级显隐；字幕永远保留（它是唯一时间基准）。 */
export const chromeVisibility = (mode: ChromeMode) => ({
  chapterTag: mode === "full",
  avatar: mode === "full",
  subtitle: true,
  counter: mode !== "none",
  progress: mode === "full",
  background: false, // v1.11 起全局 Background 不再常驻，底色由 LightStage 管
});

export type SceneSlots = {
  chapterTag?: React.ReactNode;
  avatar?: React.ReactNode;
  subtitle?: React.ReactNode;
  counter?: React.ReactNode;
  progress?: React.ReactNode;
};

/**
 * 常驻层通过 Context 从 <Video> 传入，章组件不需要逐层透传 props。
 * Video.example.tsx 用 <SceneSlotsProvider slots={...}> 包住 Scene 即可。
 */
const SceneSlotsContext = React.createContext<SceneSlots>({});

export const SceneSlotsProvider: React.FC<{
  slots: SceneSlots;
  children: React.ReactNode;
}> = ({ slots, children }) => (
  <SceneSlotsContext.Provider value={slots}>{children}</SceneSlotsContext.Provider>
);

export const useSceneSlots = (): SceneSlots => React.useContext(SceneSlotsContext);

export const SceneChrome: React.FC<{ mode: ChromeMode; slots?: SceneSlots }> = ({ mode, slots }) => {
  const ctx = useSceneSlots();
  const s: SceneSlots = { ...ctx, ...(slots ?? {}) };
  const v = chromeVisibility(mode);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {v.chapterTag && s.chapterTag ? <>{s.chapterTag}</> : null}
      {v.avatar && s.avatar ? <>{s.avatar}</> : null}
      {s.subtitle ? <>{s.subtitle}</> : null}
      {v.counter && s.counter ? <>{s.counter}</> : null}
      {v.progress && s.progress ? <>{s.progress}</> : null}
    </AbsoluteFill>
  );
};

export type SceneFrameProps = {
  scene: SceneType;
  local: number;
  len: number;
  /** 台词锚点；透给需要错峰进场的主体。 */
  at?: (chapterLineIdx: number) => number;
  palette?: LightPalette;
  /** public/assets/ 相对路径，如 "assets/showroom.jpg"。 */
  asset?: string;
  /** 主画面关键词（≤12 字）。 */
  keyword?: string;
  /** 数字冲击页的数值，默认 "179"。 */
  value?: string;
  /** 卡片 / 终端行文字。 */
  lines?: string[];
  slots?: SceneSlots;
  /** 覆盖配方里的常驻框等级。 */
  chrome?: ChromeMode;
  /** 覆盖配方里的明暗段落（用于同一场景在不同明暗下复用）。 */
  light?: LightPreset;
  /** 自定义主体，覆盖默认场景内容。 */
  children?: React.ReactNode;
  frame?: number;
};

const PhotoPlate: React.FC<{ src: string; local: number; blurred?: boolean }> = ({
  src, local, blurred = false,
}) => (
  <AbsoluteFill>
    {blurred ? (
      <DepthBlur px={18} scale={1.16} frame={local}>
        <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </DepthBlur>
    ) : (
      <Img
        src={staticFile(src)}
        style={{
          width: "100%", height: "100%", objectFit: "cover",
          filter: "saturate(0.86) contrast(1.06)",
          transform: `scale(${(1.02 + 0.05 * (local / Math.max(1, 120))).toFixed(4)})`,
        }}
      />
    )}
  </AbsoluteFill>
);

const TerminalBody: React.FC<{ local: number; lines: string[]; accent: string }> = ({
  local, lines, accent,
}) => (
  <div
    style={{
      width: 1420, padding: "38px 46px",
      background: "rgba(6,14,10,0.86)",
      border: `1px solid ${withAlpha(accent, "66")}`,
      borderRadius: 10,
      boxShadow: `0 30px 90px rgba(0,0,0,0.7), 0 0 60px ${withAlpha(accent, "22")}`,
      fontFamily: '"Consolas", "Cascadia Code", monospace',
      fontSize: 34, lineHeight: 1.75, color: accent,
    }}
  >
    {lines.map((l, i) => {
      const p = interpolate(local - i * 12, [0, 16], [0, 1], {
        extrapolateLeft: "clamp", extrapolateRight: "clamp",
      });
      const shown = l.slice(0, Math.round(l.length * p));
      return (
        <div key={i} style={{ whiteSpace: "pre", minHeight: 60 }}>
          <span style={{ opacity: 0.5, marginRight: 20 }}>{String(i + 1).padStart(2, "0")}</span>
          {shown}
          {p > 0 && p < 1 ? <span style={{ opacity: 0.9 }}>▌</span> : null}
        </div>
      );
    })}
    <div
      style={{
        position: "absolute", inset: 0, pointerEvents: "none",
        backgroundImage: `repeating-linear-gradient(0deg, ${withAlpha(accent, "0F")} 0px, ${withAlpha(accent, "0F")} 1px, transparent 1px, transparent 4px)`,
      }}
    />
  </div>
);

/** 按场景类型渲染主体。所有布局都留足字幕安全区（底部 ≥150px）。 */
const SceneBody: React.FC<{
  scene: SceneType; local: number; asset?: string; keyword?: string;
  value?: string; lines: string[]; accent: string; len: number;
}> = ({ scene, local, asset, keyword = "关键词", value = "179", lines, accent, len }) => {
  const photo = asset ? <PhotoPlate src={asset} local={local} /> : null;
  switch (scene) {
    case "fullbleed":
      return (
        <>
          {photo}
          <WindowLight frame={local} />
          <Bokeh color="#FFE3AF" count={12} frame={local} />
          <AbsoluteFill
            style={{
              background: "linear-gradient(0deg, rgba(8,18,12,0.72) 0%, transparent 46%)",
            }}
          />
          <AbsoluteFill style={{ alignItems: "flex-start", justifyContent: "flex-end", padding: "0 110px 170px" }}>
            <ExtrudeText local={local} size={116} depth={9} color="#FFF6E2" side="#6B4A22" accent={accent}>
              {keyword}
            </ExtrudeText>
          </AbsoluteFill>
        </>
      );
    case "center-type":
      return (
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
          <Glow color={accent} intensity={0.9} frame={local} />
          <ExtrudeText local={local} size={190} depth={16} color="#FFF3D8" side="#7A4A1E" accent={accent}>
            {keyword}
          </ExtrudeText>
        </AbsoluteFill>
      );
    case "triple-card":
      return (
        <PerspectiveStage rotateY={-6} rotateX={3} frame={local} sway={1.8}>
          <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
            <div style={{ display: "flex", gap: 46 }}>
              {[0, 1, 2].map((i) => (
                <ScreenCard3D
                  key={i} local={local} delay={4} index={i}
                  width={470} height={330} accent={accent}
                  flipAt={20 + i * 8}
                  label={`0${i + 1} / STEP`}
                  title={lines[i] ?? keyword}
                />
              ))}
            </div>
          </AbsoluteFill>
        </PerspectiveStage>
      );
    case "diagonal-wall":
      return (
        <CardWall3D
          local={local} delay={2} cols={3} rows={2} accent={accent}
          cardWidth={390} cardHeight={250}
          items={lines.slice(0, 6).map((t) => ({ title: t }))}
        />
      );
    case "terminal":
      return (
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
          <TerminalBody
            local={local} accent={accent}
            lines={lines.length ? lines : [
              "$ analyze --reference motion.json",
              "> style: dark | depth: 3d | light: warm",
              "> loading assets ... ok",
              `$ ${keyword}`,
            ]}
          />
        </AbsoluteFill>
      );
    case "fragment-wall":
      return (
        <>
          <Shatter local={local} duration={26} assemble={local > len * 0.55}>
            <AbsoluteFill
              style={{
                backgroundImage: [
                  `linear-gradient(135deg, ${withAlpha(accent, "44")}, transparent 60%)`,
                  `repeating-linear-gradient(90deg, rgba(255,255,255,0.06) 0px, rgba(255,255,255,0.06) 1px, transparent 1px, transparent 90px)`,
                ].join(", "),
                backgroundColor: "#050706",
              }}
            />
          </Shatter>
          <FloatField local={local} count={30} accent={accent} shape="square" />
          <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
            <div
              style={{
                fontFamily: '"Microsoft YaHei", sans-serif', fontSize: 92, fontWeight: 900,
                color: "#F7F3EA", letterSpacing: "0.08em",
                textShadow: `0 0 60px ${withAlpha(accent, "AA")}`,
              }}
            >
              {keyword}
            </div>
          </AbsoluteFill>
        </>
      );
    case "number-impact":
      return (
        <>
          <Glow color={accent} intensity={1} frame={local} />
          <NumberImpact value={value} local={local} accent={accent} label={keyword} />
        </>
      );
    case "perspective-grid":
      return (
        <>
          <Grid3D frame={local} color="#6FE3D2" glow={accent} />
          <PerspectiveStage rotateY={-4} frame={local} sway={2}>
            <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", paddingBottom: 90 }}>
              <ExtrudeText local={local} size={126} depth={11} color="#FFF3D8" side="#1C5A3E" accent={accent}>
                {keyword}
              </ExtrudeText>
            </AbsoluteFill>
          </PerspectiveStage>
        </>
      );
    case "picture-in-picture":
      return (
        <AbsoluteFill
          style={{ flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 64, paddingBottom: 120 }}
        >
          <div
            style={{
              position: "relative", width: 1160, height: 660, borderRadius: 14, overflow: "hidden",
              boxShadow: "0 34px 90px rgba(0,0,0,0.55), 0 0 0 1px rgba(255,255,255,0.18)",
            }}
          >
            {photo ?? (
              <DepthBlur px={10} frame={local}>
                <AbsoluteFill style={{ background: `linear-gradient(135deg, ${withAlpha(accent, "55")}, #1B3B2F)` }} />
              </DepthBlur>
            )}
            <Specular frame={local} intensity={0.18} />
          </div>
          <div style={{ width: 420 }}>
            {lines.slice(0, 3).map((l, i) => (
              <div
                key={i}
                style={{
                  fontFamily: '"Microsoft YaHei", sans-serif', fontSize: 40, fontWeight: 700,
                  color: "#1B3B2F", marginBottom: 26,
                  opacity: interpolate(local - i * 8, [0, 12], [0, 1], {
                    extrapolateLeft: "clamp", extrapolateRight: "clamp",
                  }),
                }}
              >
                {l}
              </div>
            ))}
          </div>
        </AbsoluteFill>
      );
    case "caption-lead":
    default:
      return (
        <>
          <WindowLight frame={local} intensity={0.5} />
          <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
            <div
              style={{
                fontFamily: '"Microsoft YaHei", sans-serif', fontSize: 96, fontWeight: 800,
                color: "#F7F3EA", letterSpacing: "0.06em",
                textShadow: `0 12px 50px rgba(0,0,0,0.6), 0 0 70px ${withAlpha(accent, "77")}`,
              }}
            >
              {keyword}
            </div>
          </AbsoluteFill>
        </>
      );
  }
};

/**
 * 一页 = 光照舞台 + 场景主体 + 质感层 + 按等级显隐的常驻层。
 * 镜头表只要写 scene / light，构图就自动不同；不再需要每章手写一版 Scenes.tsx。
 */
export const SceneFrame: React.FC<SceneFrameProps> = ({
  scene, local, len, palette, asset, keyword, value, lines = [],
  slots = {}, chrome, light, children, frame,
}) => {
  const recipe = SCENE_RECIPES[scene] ?? SCENE_RECIPES["triple-card"];
  const preset = light ?? recipe.light;
  const accent = palette?.accent ?? "#E9B44C";
  const mode = chrome ?? recipe.chrome;

  return (
    <LightStage
      preset={preset}
      palette={palette}
      frame={frame ?? local}
      bokeh={preset === "window" || preset === "gold"}
      style={lightVars(preset, palette)}
    >
      {children ?? (
        <SceneBody
          scene={scene} local={local} len={len} asset={asset}
          keyword={keyword} value={value} lines={lines} accent={accent}
        />
      )}

      {/* 颗粒已由 LightStage 提供（避免两层 feTurbulence 拖慢逐帧渲染）；
          这里补 3D 扫光高光，凑齐质感四件套的第 ③ 项 */}
      <Specular frame={frame ?? local} intensity={preset === "light" ? 0.1 : 0.2} period={210} />

      <SceneChrome mode={mode} slots={slots} />
    </LightStage>
  );
};

/** 开场 15 秒推荐序列（用户给的参考片节奏：实拍 → 卡片墙 → 碎片墙 → 数字 → 终端）。 */
export const OPENING_SEQUENCE: SceneType[] = [
  "fullbleed",
  "number-impact",
  "diagonal-wall",
  "fragment-wall",
  "picture-in-picture",
  "center-type",
  "terminal",
];

/** 40~60 秒正片：20 格覆盖 9 种场景的确定性排布，可直接抄进镜头表。 */
export const bodySequence = (grids = 20, seed = 3): SceneType[] =>
  pickSceneSequence(grids, seed, 9);

/**
 * 镜头表工厂：只写「场景 / 运镜 / 明暗 / 素材」，不用为每个镜头手写组件。
 * 这是把「20 格换 8~10 种场景」真正落地的最短路径——
 * 旧写法每章都要手写 Scenes.tsx，agent 自然就退回一套版式复用到底。
 *
 * const CH1_SHOTS = makeSceneShots([
 *   { from: 0, scene: "fullbleed", camera: "dolly-in", asset: "assets/room.jpg", keyword: "开场" },
 *   { from: 1, scene: "number-impact", camera: "crash-zoom", value: "179", keyword: "次迭代" },
 *   { from: 2, scene: "diagonal-wall", camera: "orbit", lines: ["结构", "材质", "光照"] },
 * ], slots, palette);
 */
export type SceneShotSpec = Omit<ShotDef, "Comp"> & {
  scene: SceneType;
  /** 数字冲击页的数值。 */
  value?: string;
  /** 卡片 / 终端 / 侧栏文字。 */
  lines?: string[];
};

export const makeSceneShots = (
  defs: SceneShotSpec[],
  slots?: SceneSlots,
  palette?: LightPalette,
): ShotDef[] =>
  defs.map((d) => ({
    ...d,
    Comp: (p: ShotProps) => (
      <SceneFrame
        {...p}
        scene={d.scene}
        light={d.light as LightPreset | undefined}
        chrome={d.chrome}
        asset={d.asset}
        keyword={d.keyword}
        value={d.value}
        lines={d.lines ?? []}
        palette={palette}
        slots={slots}
      />
    ),
  }));
