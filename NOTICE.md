# 来源与素材边界

本仓库由用户授权整理发布，仅收录展示所需内容。

- `assets/native-ja/` 是日文版实际 Unreal PIE 录制的视频和截图。视频按章节编辑、淡化衔接，开场及自我介绍使用同次实录的稳定帧以消除初始材质闪屏，全屏文字做对比度校正。场景和角色来自现有工程。未读取或发布用户原始照片、视频、语音；日文字形在本地栅格化，不分发字体文件。

- `assets/native-3d/` 为本次在用户既有 Unreal 场景和 Route-A VRoid 通用角色中直接采集的 PIE 画面。UI 是当时引擎世界中的模型与材质，不是后期叠加。这里只发布渲染截图，不发布原人物模型、工程资产或原始参考；原素材授权未在本次重新审计。

- Python 导览控制器、展牌绘制、两套初始清单与合成铃声承接 Gemini / Antigravity 留下的未完成阶段。续作修复区域退出与广播覆盖，并增加独立浏览器互动入口和回归检查。
- 地图、人物图标、树木、建筑和 UI 是程序绘制的示意图，不使用真人照片，也不是 AI 现实重建。
- 黑板、日历、木牌和公告由 `tools/build_boards.py` 从当前 JSON 生成。Windows 上优先使用系统中文字体；不分发字体文件。
- `assets/chime.wav` 为前阶段程序合成的四音铃声，不包含人声。
- `assets/media/unreal-existing-demo.mp4` 与 `campus-preview.png` 为用户已有的 Unreal 编辑器阶段展示产物；源包声明 `private_media_used=false`。视频中人物为通用资产，不代表真人身份重建。视频包含编辑器桥接流程与静态贴图板，不能视为完成游戏的验收。
- 原阶段的资产出处声明保留于 `docs/original-asset-credits.json`：KayKit / Poly Haven / Quaternius 的 CC0 素材、Microsoft Rocketbox 的 MIT 素材，以及 Epic 引擎模板内容。这里只有渲染后展示媒体，不分发其 3D 原始资产或引擎项目。原声明仅作为来源记录，不等同本次重新审计或运行验证。

本仓库没有擅自添加 MIT 等覆盖整个项目的开源许可。代码复用和再分发应先获得权利人的许可，并分别遵守第三方资产条款。
