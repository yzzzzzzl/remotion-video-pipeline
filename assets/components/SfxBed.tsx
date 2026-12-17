import React from "react";
import { Audio, Sequence, staticFile } from "remotion";

export type SfxCue = {
  /** 本片绝对帧，对准这句台词的 startFrame */
  frame: number;
  /** public/sfx/ 下的文件名，例如 stamp.wav */
  file: string;
  /** 相对口播的音量，0.12~0.28。不要盖住说话 */
  volume?: number;
};

/**
 * 把短音效放在镜头外面这一层，不跟画面一起被缩放。
 * 音效文件来自 assets/sfx/，落地时拷到工程 public/sfx/。
 */
export const SfxBed: React.FC<{ cues: SfxCue[]; fps?: number }> = ({ cues }) => {
  return (
    <>
      {cues.map((cue, i) => (
        <Sequence key={`${cue.file}-${cue.frame}-${i}`} from={cue.frame} durationInFrames={24}>
          <Audio src={staticFile(`sfx/${cue.file}`)} volume={cue.volume ?? 0.2} />
        </Sequence>
      ))}
    </>
  );
};
