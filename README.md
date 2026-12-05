# 平行人生 · 现有 3D 游戏内导览

正式交互已接回原 Unreal 工程，在既有教室、校园、黑板、木牌与 Route-A 角色模型中运行。此前独立的 2D 网页偏离了目标，现保留在 `prototype-2d.html` 供历史参考，不是游戏实现。

![现有三维教室与角色](assets/native-3d/existing_3d_classroom.png)

## 本机运行

已在原工程根目录安装 `START_3D_PORTFOLIO_GUIDE.cmd`。运行后自动进入 `Lvl_PortfolioGuideV2` 编辑器试玩，保留现有模型、移动与其他游戏交互。仍是 Unreal Editor PIE 桥接原型，不是打包成品。

- WASD / 鼠标移动和观察，V 切换第一 / 第三人称。
- 走近、正对且看得到展牌时按 E 阅读，再按 E 收起。
- Tab 查看随身手账；阅读后盖章，墙上挂历同步变化。
- 区域广播排队、去重；R 重听，B 声音开关，字幕保留。
- 阅读时暂停玩家移动，收起后继续；不替玩家传送或改写游戏存档。

## 展示与接续

本仓库只含展示媒体、指引代码差异与验证记录，不含完整 Unreal 工程、模型原件、权重、私人证据或凭据。网页只展示真实引擎截图，不在浏览器运行 3D 游戏。

在具有原工程的环境，可检查并应用 [原工程补丁](docs/native-3d-guide.patch)，再运行 `python tools/build_native_portfolio_assets.py`。随后用已安装的 Unreal 对原工程执行补丁中的 `tools/unreal/install_native_portfolio.py`，导入材质并另存导览关卡，最后运行启动入口。纹理生成需要 Pillow，引擎内导览不依赖 Pillow。补丁依赖原关卡和模型，不会从零生成替代游戏。

详见 [3D 实现与验收](docs/NATIVE_3D_PORTFOLIO_GUIDE_V2.md)。

## 实际验证

- 6 项合成状态测试通过，覆盖阅读前提、拒绝理由、广播和手账状态。
- 9 项实际 Unreal PIE 检查通过，包含保留原模型、远距拒绝、四站读取、原广播资源加载、4/4 手账与恢复移动。
- 原关卡文件哈希不变；截图直接由 PIE 世界采集，未在后期叠加 UI。

PIE 检查使用四个临时测试起点，不声称已连续走完全程；自动测试使用 `-NoSound`，未验收扬声器听感。本次没有运行 AI Provider、FFmpeg 或真人重建。

Evidence、Claims/CaseGraph、GeneratedWorldPackage、TimelineSave 仍独立。参观手账只属于当前试玩，不是游戏时间线。历史 2D 说明见 [旧版说明](docs/PROTOTYPE_2D_README.md)，素材出处见 [NOTICE.md](NOTICE.md)。
