import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { RankReorder } from "../../core/MotionKit";

/* rank-reorder — Rank Reorder / 榜单换名次
   最小可运行示例：local 取当前帧，at(i) 为本页台词锚点（示例按 20 帧一句）。
   真正做片时把 delay 换成 from timeline.json 换算的 at(i)。 */
export const RankReorderDemo: React.FC = () => {
  const local = useCurrentFrame();
  const at = (i: number) => i * 20;
  return (
    <AbsoluteFill style={{ background: "#0A0D09", color: "#fff", padding: 80, justifyContent: "center" }}>
      <RankReorder items={['方案 A','方案 B','方案 C']} order={[2,0,1]} local={local} delay={at(0)} />
    </AbsoluteFill>
  );
};
