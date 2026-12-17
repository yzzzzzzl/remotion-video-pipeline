import React from "react";
import { useCurrentFrame, AbsoluteFill, Audio, staticFile } from "remotion";
import timeline from "../data/timeline.json";
import {
  ChapterTag,
  WaveAvatar,
  SubtitleBar,
  FrameCounter,
  ProgressBar,
} from "./components/Chrome";
import { SceneSlotsProvider, SceneSlots } from "./components/SceneKit";
import {
  HookScene,
  Ch1Scene,
  Ch2Scene,
  Ch3Scene,
  Ch4Scene,
  EndScene,
  SceneProps,
} from "./scenes/Scenes";

const tl: any = timeline;

// 第 0 章（开头 15 秒）：默认走正片式 HookScene。
// 要做帧级快切开场时，用 SceneKit.OPENING_SEQUENCE 做 6~7 种场景的镜头表
// （或把 Opening.tech.tsx 的 Ch0Scene 指到这里），规范见 10-first-15s.md。
const SCENE_COMPONENTS: React.FC<SceneProps>[] = [
  HookScene,
  Ch1Scene,
  Ch2Scene,
  Ch3Scene,
  Ch4Scene,
  EndScene,
];

/**
 * v1.11 关键改动（修「七章共用一个固定框」）：
 *
 * 旧版把 Background / ChapterTag / WaveAvatar / SubtitleBar / FrameCounter /
 * ProgressBar 六个组件写在 <Video> 顶层，且用 sceneOpacity 给每个 Scene 套整页
 * 淡入 —— 于是每一帧都有同一个框，硬切也被磨成渐变（scene 检测只测到 4 次切）。
 *
 * 现在：
 *  - 底色交给每页的 LightStage（7 种明暗 preset），全局只留一个纯黑兜底；
 *  - 其余 5 个组件作为 slots 装进 SceneSlotsProvider，由 SceneKit.SceneChrome
 *    按 ShotDef.chrome 的 full / minimal / none 等级显隐（字幕永远保留）；
 *  - 不再套 sceneOpacity；转场由 ShotEngine 的 transition 控制，默认硬切。
 */
export const Video: React.FC = () => {
  const frame = useCurrentFrame();

  const chapters = tl.chapters as any[];
  const chIdx = chapters.findIndex(
    (c) => frame >= c.startFrame && frame < c.endFrame
  );
  const active = chIdx >= 0 ? chapters[chIdx] : null;

  const lines = tl.lines as any[];
  const sub = lines.find(
    (l) => frame >= l.startFrame && frame < l.startFrame + l.durationFrames
  ) ?? null;

  let curLine = 0;
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].startFrame <= frame) curLine = i;
  }

  const fadeOut = frame > tl.durationInFrames - 24
    ? (frame - (tl.durationInFrames - 24)) / 24
    : 0;

  const Scene = chIdx >= 0 ? SCENE_COMPONENTS[chIdx] : null;

  const sceneProps: SceneProps | null =
    active && Scene
      ? {
          local: frame - active.startFrame,
          len: active.endFrame - active.startFrame,
          curLine,
          lines: (lines as any[])
            .filter((l) => l.chapter === active.id)
            .map((l) => ({
              text: l.text,
              relStart: l.startFrame - active.startFrame,
              dur: l.durationFrames,
            })),
        }
      : null;

  // 常驻层只在这里组装一次，显隐交给场景层。
  // 暗场 / 满屏场景请把 SubtitleBar 换成浮动胶囊样式（黑条会破坏构图），
  // 实现见 references/05-visual-system.md 的字幕小节。
  const slots: SceneSlots = {
    chapterTag: active && active.tag
      ? <ChapterTag tag={active.tag} title={active.title} startFrame={active.startFrame} />
      : null,
    avatar: <WaveAvatar />,
    // 字幕不进 slots。SceneChrome 画在镜头缩放层里面，zoom≥1.25 会把字幕推出画面。
    subtitle: null,
    counter: <FrameCounter />,
    progress: <ProgressBar />,
  };

  return (
    // 纯黑兜底：每页 LightStage 都会铺满，用黑底切章不会闪出旧主题的深蓝。
    <AbsoluteFill style={{ background: "#050706", fontFamily: '"Microsoft YaHei", sans-serif' }}>
      <Audio src={staticFile("voiceover.mp3")} />

      <SceneSlotsProvider slots={slots}>
        {sceneProps && Scene ? <Scene {...sceneProps} /> : null}
      </SceneSlotsProvider>
      <SubtitleBar
        line={sub ? {
          text: sub.text,
          startFrame: sub.startFrame,
          durationFrames: sub.durationFrames,
        } : null}
      />

      {fadeOut > 0 ? (
        <AbsoluteFill style={{ background: "#000", opacity: Math.min(1, fadeOut) }} />
      ) : null}
    </AbsoluteFill>
  );
};
