# 阶段 5 · 材质、光照与 3D 质感（v1.11）

> 用户原话：「skill 还少高频细节——纹理、噪点、渐变、投影、3D 高光这些让画面『有厚度』的东西」「零投影层次、零发光、零景深——CSS 平涂没有光照模型」。
> 根因：`StyleKit.tsx` 的 12 种底板全是 `linear/radial-gradient` 平涂，最多一层 `inset` 边框和一层暗角，**没有光照模型、没有体积、没有高频细节**。
> `LightKit.tsx` / `DepthKit.tsx` 补的就是这一层。规范写的规则再多，没有可复用组件就等于没写。

## 1. 每屏质感四件套（硬下限：**4 选 3**）

| # | 层 | 组件 | 判据（放大到 200% 看） |
|---|---|---|---|
| ① | **纹理 / 噪点** | `Grain` / `ColorGrade` | 大面积色块里能看到细颗粒，不是纯净色；颗粒随时间微移 |
| ② | **渐变 / 投影** | `KeyLight` / `SoftShadow` | 卡片/文字下方有 2~3 层软阴影，能看出「离地」距离 |
| ③ | **3D 高光** | `Specular` / `ScreenCard3D` | 卡片或立体字边缘有一条斜向扫光 + `inset` 顶部亮边 |
| ④ | **光照 / 暗角** | `LightStage` / `Vignette` / `Bokeh` | 画面有明确主光方向，四角比中心暗，有前后景层次 |

- 一页**至少 3 项**，缺 2 项即判「平」，退回阶段 5 补组件。
- `LightStage` 默认就带 ①④（主/补光 + 颗粒 + 暗角 + 调色），`SceneFrame` 再叠 ③；用 `SoftShadow` 的卡片自动带 ②。**用 `SceneFrame` 的页天然满足 4 选 3**，手写 `AbsoluteFill` 的页才需要逐项核对。
- 自检法：`remotion still` 抽该页第 20 帧 → 放大到 200% → 数得出 3 层以上明暗关系。只有「底色 + 文字」两层就是不合格。

## 2. 光照模型（不是「加个渐变」）

一个页面按这个顺序叠，`LightStage` 已实现：

```
底色 bg
  → 主光 key（radial，明确方向，缓慢漂移）
  → 补光 fill（对角，压暗部）
  → 轮廓光 rim / 辉光 Glow（screen 混合，带呼吸）
  → 窗光 WindowLight（暖调实拍页：斜向光柱 + 拱窗光斑）
  → 散景 Bokeh（blur 光斑，制造景深外）
  → 主体 children
  → 颗粒 Grain（overlay 混合）
  → 暗角 Vignette
  → 调色 ColorGrade（warm / cool / neutral，soft-light）
```

- **主光必须有方向**：`keyAt` 不要写 `50% 50%`，那会退化成平涂光晕。用 `28% 18%`、`72% 22%` 这类偏心位置。
- **主光要动**：`KeyLight` / `WindowLight` / `Glow` 都按帧漂移，这是长页不静止的廉价解法（比给每个元素补动画稳）。
- **景深是分层不是全屏模糊**：`DepthBlur` 只包背景层，主体保持锐利；`Bokeh` 放在主体下层。整页 `filter: blur()` 是错的。
- 禁止 `Math.random()`：颗粒用预生成噪点贴图 + `seed` 决定的固定起始偏移（贴图随 skill 交付在 `assets/media/noise.png`，落地到工程 `public/assets/noise.png`），散景/碎片用 `det(i,k)` 的 sin hash。
- **颗粒必须用贴图，不要用 `feTurbulence`**：SVG 分形噪声在 1920×1080 上逐帧全屏重算，实测约 1.2s/帧，长片无法交付；`Grain` 已改为贴图平铺（`staticFile` + `backgroundRepeat: repeat` + `backgroundPosition` 随帧漂移），视觉一致但快一个数量级。新工程落地时记得 `cp <skill>/assets/media/noise.png <project>/public/assets/noise.png`——漏拷会静默丢颗粒层（背景图加载失败不报错，但质感四件套少一项）。

## 3. 7 种明暗 preset = 全片明暗段落

| preset | 底色 | 用在哪 | 相邻页可否重复 |
|---|---|---|---|
| `light` | 米白 `#F7F3EA` | 排版、解释、三卡横排 | 否 |
| `dark` | 深绿 `#1B3B2F` | 观点、卡片墙、透视网格 | 否 |
| `black` | 纯黑 `#050706` | 碎片墙、数字冲击、换气 | 否 |
| `window` | 暖棕 `#C9B596` | 满屏实拍展厅 | 否 |
| `gold` | 深绿 + 金辉 `#122A21` | 结论、金句、高光时刻 | 否 |
| `terminal` | 黑底荧光绿 `#070B09` | 终端、数据轨 | 否 |
| `none` | 不接管 | 调试 / 交给 `StyleStage` | — |

- **全片 ≥3 种 preset**，`dark` / `black` 类占 25~40%，这是 `lum_std` 的直接来源。
- 换 preset 就是一次「明暗段落切换」，比在同一张底板上叠光有效得多（V3 实测 `lum_std` 9.84 vs 参考片 59.88，差距全在这）。
- **同一个画风 slug 下可以换 preset**：色板仍由 `palette` 注入，只是底板明暗与光照强度变了。这不违反「整片不换皮」。

## 4. 3D 三件套契约（缺一就像纸片）

做「3D 屏幕卡片 / 挤出字 / 透视网格」时，**透视、投影、高光必须同时存在**：

| 缺什么 | 观感 | 补什么 |
|---|---|---|
| 缺透视 | 卡片像贴纸 | `PerspectiveStage` / `Grid3D` / `rotateY` + `perspective()` |
| 缺投影 | 卡片浮在真空里 | `SoftShadow`（3 层 boxShadow） |
| 缺高光 | 塑料感、没有玻璃/金属 | `Specular` 扫光条 + `inset 0 1px 0` 亮边 |

`DepthKit` 里可直接用的效果：

| 组件 | 对应需求 |
|---|---|
| `ScreenCard3D` / `CardWall3D` | 漂浮 3D 屏幕卡片、卡片翻转位移、斜向卡片墙 |
| `ParticleBars` | 粒子柱状图（带顶面/侧面挤出 + 上浮粒子） |
| `FlipBoard` | 机械翻牌（split-flap，上下半页 `rotateX`） |
| `ExtrudeText` | 3D 挤出立体字（多层 `text-shadow` + 机位摆动） |
| `Shatter` / `FloatField` | 碎片化炸开 / 聚拢、漂浮碎片墙 |
| `Grid3D` | 3D 网格透视 + 地平线辉光 + 向前流动 |

**不要用 three.js**：Remotion 逐帧渲染会把 WebGL 上下文反复重建，实测极易掉帧/黑屏。纯 CSS 3D transform 足够，且确定性可复现。

## 5. 色彩能量（别再收敛成三色）

参考片是「深绿 + 米白 + 橙 + 金 + 纯黑交替」，V3 收敛成「墨黑 / 砖红 / 深蓝灰」三色、饱和度只剩 31%。硬规则：

- 至少 **5 个色相锚点**在片内轮换出现：深绿、米白、橙、金、纯黑（见 `LIGHT_PRESETS`）。
- 强调色 **橙 `#D2691E` / 金 `#E9B44C`** 在主体区的可见覆盖 ≥8% 的画面面积（辉光、柱体、翻牌、描边都算），不能只用在几个字上。
- **纯黑页必须真的黑**（`#050706`，不是深灰），亮场必须真的亮（`#F7F3EA`），明暗落差才测得到。
- `chroma` 不达标时按 `15` §5 换 `energy=high` 画风或提高强调色覆盖，**不要加第二个同等权重的强调色**（违反画风不变量）。

## 6. 图像资产：先生成，再检索，最后才代码

`12-asset-sourcing.md` §0 已解禁「背景板型」素材。取得渠道按此优先级：

1. **AI 生成（首选）**：用户给的「暖调实拍展厅（拱窗 / 绿植 / 窗光）」这类画面，检索几乎不可能找到构图、色温、光向都匹配的图，直接生成更稳、且无版权风险。提示词模板见 `12` §3.0。
2. 用户自有 / 自录屏
3. CC0 / 可商用图库（Wikimedia / Openverse / Unsplash / Pexels）
4. 代码近似示意（**只在抽象概念页**用，实拍页不许退回代码）

生成或下载后一律过 `12` §5 的**统一画风预处理**（降饱和、压主题色、统一亮度、长边 ≥1920），再用 `staticFile('assets/xxx.jpg')` 引用。`fullbleed` / `picture-in-picture` 允许铺满，**其余场景素材仍是元素**。

## 7. 抽帧验收（阶段 5↔6）

每个场景类型至少抽 3 帧（起点前 1 / 起点后 2 / 停稳帧），放大检查：

- [ ] 大面积色块里有颗粒，不是纯净色（①）
- [ ] 卡片 / 数字下方有 2~3 层软阴影，能看出离地距离（②）
- [ ] 斜向扫光条在 3 帧里位置不同（③，也证明「一直在动」）
- [ ] 四角比中心暗，主光方向可辨（④）
- [ ] 3D 页同时有透视、投影、高光（三件套）
- [ ] 背景虚化而主体锐利（不是整页糊）
- [ ] 相邻页明暗 preset 不同，`visual_parity.py` 的 `dark_ratio` / `texture` / `composition` PASS

## 8. 常见坑

| 症状 | 病因 |
|---|---|
| 加了 Glow 还是像平涂 | 主光写成了 `50% 50%` 对称径向，没有方向 |
| 颗粒看不见 | ① `public/assets/noise.png` 没拷（贴图方案下静默失效，不报错）；② `Grain` opacity <0.05；③ 用了 `mixBlendMode: normal` 盖成灰层 |
| 暗角压住字幕 | `Vignette` 强度 >0.8；`light` 场应 ≤0.2 |
| 卡片像纸片 | 只写了 `rotateY`，没加 `SoftShadow` + `Specular` |
| 立体字发虚 | `text-shadow` 层数 >20 + 又叠了 blur；层数 ≤16，辉光单独用 `Glow` |
| 碎片每帧乱跳 | 用了 `Math.random()`；改 `det(i,k)` |
| 换了 preset 但 `lum_std` 不动 | 全片仍以 `light` 为主，`dark`/`black` 占比不足 25% |
| 实拍和动画割裂 | 跳过 §6 的统一画风预处理，直接用了原图 |
| 整页发糊 | 把 `DepthBlur` 包在 `children` 外层而不是背景层 |
| 渲染慢到 1s/帧以上 | 若 `LightKit.tsx` 的 `Grain` 仍是 `feTurbulence`（旧版 skill），说明组件过期：用 `assets/media/noise.png` 平铺方案替换（v1.11.1 已内置）。注意 Remotion 无 GPU 加速，4 核机器 4668 帧 1080p 即使优化后仍需约 1 小时，属硬件下限 |
