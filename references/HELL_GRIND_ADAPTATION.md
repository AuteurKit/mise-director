# 长剧资产版本追踪与实片单轴迭代

适用于多集长剧建档（Phase 2）与实片返工（Phase 4 之后）的内部制片执行规范；仅记录于内部台账与返工日志，不向可复制视频提示词新增字段。角色跨场行为基线（`BEHAVIOR_BASELINE`）与伤损后表演细则见 [ACTING_CRAFT.md](ACTING_CRAFT.md)。

## 一、资产版本可追溯

Phase 2 的 `*_lock` 提示词仅用于单卡美术定妆签核；进入 Phase 3/4 后以 `plan.json` 的 `assets{}` 与 `--ledger` 资产映射表作为唯一机检台账，不另建平行副本。长剧需追踪版本时，直接在现有映射行追加：`asset_id / exact_filename / approved_version / role / canonical_descriptor / state_variant / applicable_scenes`。
- `canonical_descriptor` 只写稳定身份、服饰与永久地标；干湿、持有人、伤损与姿态归状态链。
- 区分**实际文件名 / 内部资产 ID / 单单元本地上传槽位**；仅批准新版替代旧版，已有可用资产先接映射不盲目重做。
- 局部修改标清“本次改变什么 / 其余保留什么”，保留原件另存变体；反复换脸或道具漂移先查版本、冲突参考与上传顺序，必要时补状态变体图、反打图或上段定稿末帧参考（HappyWan 若启用首尾帧，须注意其与多参考互斥）。

## 二、按证据单轴定点迭代

收到实片反馈时记录：`unit_id / prompt_version / asset_versions / observed_failure / evidence_time / changed_axis / change_summary / result / next_action`（无素材一律标“文字风险判断”）。
- 每轮只修一个主失败轴（资产/绑定/空间/动作负荷/表演/时序/剪接）；支持时间戳局部编辑的平台优先输出秒段局改指令（`修改a–bs：...`）；若维护双语版本，修中文后同步英文；保留已有效内容，不整段重写。
- 同一失败连修两次无改善即建议简化调度、拆镜或补参考，绝不删剧情或台词；重试次数与费用由用户授权，不自动发起付费生成。
