# 扩展 P1 课堂体验（本学期不交付）

## Why

教师在课堂上需要快速签到、投票和收集匿名提问；学生需要在平台内阅读资料并做私有笔记；教师和学生需要公告与截止提醒。初步设计把这些记为 E2 课堂互动、E6 预览与笔记、E7 通知与日程，优先级 P1。

双人小组必须先保证课程底座和 P0 教学闭环可验收，因此 P1 在本学期不交付。保留本 change 是为了固定边界与验收标准，让后续学期或补做时有可直接实施的规约；它不是已完成的工作，tasks.md 中除规约校验外全部未勾选。裁剪决定的记录见 [决定记录](../../../docs/decisions.md)。

## What Changes

如果启动，将新增：

- E2：限时签到与补签、投票抢答与随堂选择题、实时统计与断线补发、匿名提问、出勤统计。
- E6：PDF/PPT/Word 在线预览与目录、按资料版本的阅读进度、私有笔记、引用来源页定位。
- E7：课程公告、站内与邮件提醒、日历事件、可撤销的 iCal 订阅。

## Non-goals

- 本学期不实现本 change 的任何内容，不把它写成"已实现"或"部分实现"。
- 不做 GPS 定位签到，不承诺杜绝代签。
- 不做 Office 协同编辑，不做双向日历同步。
- 不重复实现成绩发布的站内通知：该功能已由 [ux-foundation](../ux-foundation/proposal.md) 的 UX-025 提供，NTF-001 只补公告、邮件和答疑回复提醒。
- 不修改 P0 的成绩、提醒与权限口径；新增模块不得改变 [add-core-teaching-loop](../add-core-teaching-loop/proposal.md) 中站内待办的语义。
- 邮件服务商、域名和发送预算未定，不在本 change 内决定。

## Capabilities

### New Capabilities

- `classroom-interaction`：签到、投票抢答、匿名提问（INT-001 至 INT-003）。
- `preview-notes`：转换预览、阅读进度、私有笔记、来源页定位（PRE-001 至 PRE-003）。
- `notifications-calendar`：公告、消息渠道、日程去重与 iCal 订阅（NTF-001 至 NTF-003）。

### Modified Capabilities

无。依赖的授权与审计沿用底座；P0 的"未答复提醒"保持站内待办，不被 NTF 取代。

## Impact

- 现状：代码中没有签到、投票、阅读进度、笔记、公告、邮件提醒或 iCal 的实现。已有的相关能力只有通用文件预览（`file_views.preview_file`，PDF、图片、docx 文本与文本文件）和成绩发布通知（`notification_*`）。
- 若启动：新增后端模块与迁移、实时通道（SSE 或 WebSocket，实现前选型）、隔离的 Office 转换任务、邮件发送与定时任务，并扩展 `forum-worker` 之外的 worker。
- 依赖：已通过独立验收的底座与 P0、稳定的数据契约、文件服务、定时任务。
- 风险：实时通道与 Office 转换引入新的进程与攻击面，必须与底座同等对待权限和失败路径。
