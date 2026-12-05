# 现有三维场景内的作品集指引 · V2

用户明确要求所有互动发生在既有 3D 游戏与建模场景内。前一轮独立 2D 网页不符合这一目标；本阶段已切回桌面迁移包的 Unreal 主工程。

## 场景与入口

在原 `ParallelLifeRoomSlice.uproject` 中新增 `/Game/ParallelLife/RoomSliceV1/Maps/Lvl_PortfolioGuideV2`，从既有 `Lvl_StaticRoomV1` 另存。保留既有教室、教学楼、校门、家具、Route-A VRoid 角色和原来的游戏交互，不以网页地图替代它们。

主工程根目录新增 `START_3D_PORTFOLIO_GUIDE.cmd`。它通过 `-PLNativeGuide` 打开该关卡并自动进入编辑器试玩；原来的普通启动入口继续沿用原关卡。仍为 Editor PIE 桥接原型，不是已打包的独立可执行游戏。

## 已实现的游戏内交互

- 原教室黑板、教学楼木牌和校门公告直接使用新的指引材质；原走廊门旁新增小型门规牌。没有替换人物或环境模型。
- 靠近且正对可见展牌按 E 阅读，距离、朝向或遮挡不满足时不会远程读取；坐下、对话和转场中的动作边界保留。
- 阅读界面、广播字幕和随身手账由 Unreal 世界中的可移动模型与材质显示，跟随实际游戏相机，不是网页或录像后期叠字。
- Tab 打开/合上手账，E 收起阅读。阅读时暂停玩家移动，收起后恢复；不暂停整个世界或操纵 NPC。
- 阅读后才给对应站点盖章，墙上挂历材质同步变化。记录只属于本次试玩，不混入 TimelineSave 或 Evidence。
- 到访区触发一次广播，连续到访排队；R 重听当前区域，B 切换声音，字幕保留。沿用原广播铃声资源与场景喇叭。
- 木牌曾被既有路灯遮挡，已在副本里调整木牌组位置；支柱收在文字面下方。原关卡未移动。

## 验证与边界

`python -m unittest discover -s tests -p test_native_portfolio_state.py -v`：6 项合成测试通过，覆盖阅读前提、拒绝理由、广播队列/退出、盖章、静音保留字幕与非法输入。

实际执行 UE 5.8 的构建与 PIE 验收。构建报告 `outputs/native-guide-v2/unreal-build.json` 核对原关卡 SHA-256 未变，导览关卡 365 个 Actor，49 份指引材质；没有改动原人物资产。

PIE 验收报告保存在主工程 `outputs/native-guide-v2/pie-guide-test.json`，实测保留 `vroid_route_a` 模型、拒绝远距阅读、四站读取、手账 4/4 和收起后恢复移动，另核对原广播音频资源加载。测试在四个检查点使用引擎布置临时测试起点，不冒充连续走完全程；不会保存测试位置到关卡。测试进程使用 `-NoSound`，未宣称验收扬声器听感或人声播报。

原生截图由 SceneCapture2D 在 PIE 世界内采集，不经后期合成 UI。实际视觉自审发现并修复了路灯/支柱遮字及手账符号字形问题。

## 修改与回退

接入代码为 `tools/native_portfolio_state.py`、`tools/unreal/native_portfolio_guide.py`、`tools/unreal/native_portfolio_playtest.py`。对原 `room_slice_runtime.py` 和 `Content/Python/init_unreal.py` 只加入原生导览模式的调用与入口；原文件已按字节备份在本工作区 `outputs/native-guide-v2/original-source-backup/`。安装前后检查源码哈希，避免覆盖其他工作。

该阶段只增加展示引导；完整游戏的证据审核、真人重建、独立 NPC 与完整时间分支目标继续保留。本次没有调用 AI Provider 或 FFmpeg，也没有上传原始媒体、模型权重或完整 Unreal 工程。
