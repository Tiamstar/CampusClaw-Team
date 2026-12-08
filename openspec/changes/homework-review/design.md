## Context

作业模型为 `Assignment` → `Submission`（学生与作业唯一）→ `SubmissionVersion`（每次提交一个版本，含 `number`、`text_content`、`files`、`score`、`grading_revision`、`published_at`）。评分修订存入 `SubmissionGradeRevision`。文件存储在 `StoredFile`，访问统一经 `file_access.authorized_file`。

## Goals / Non-Goals

- 目标：HW-001 至 HW-003 可由 `core.test_homework` 与 `frontend/tests/homework.test.ts` 判定。
- 非目标：见 `proposal.md` 的 Non-goals。

## Decisions

1. **限制值。** 文字最多 50000 字，文件最多 10 个，合计 50 MB，单文件上限取作业设置（1 至 50 MB）；扩展名白名单取作业设置或全局白名单。校验全部在写入前完成，失败不留版本与文件。备选：先存后校验再删除。放弃原因：失败路径要清理，容易遗漏孤儿文件。
2. **同一学生提交串行化。** 以 `Submission` 行 `select_for_update` 串行化补交、评分和公开；评分与公开另锁 `Course` 行，以便在写入前复查教师资格是否已被撤销。备选：乐观锁加重试。放弃原因：并发补交的版本号需要严格递增，行锁更直接。
3. **提交幂等。** 可选 `Idempotency-Key`（或 `submission_key`），格式 `[A-Za-z0-9_-]{1,64}`，与内容指纹（文字与文件哈希）绑定：同键同内容返回原版本（200，含截止后重放），同键异内容 409。备选：按时间窗去重。放弃原因：学生可能合法地快速补交相同内容。
4. **事务边界。** 版本与文件关联在同一 `transaction.atomic()` 内；文件落盘不在事务内，任何异常时在 `except` 中删除已写入的文件。`test_validation_and_atomic_file_rollback` 断言失败后 `StoredFile` 与媒体目录均无残留。
5. **评分与公开分离。** 保存分数即“已批改”，`published_at` 为空时学生接口不返回分数、评语和修订历史；公开与撤回走独立接口，两者都要求 `expected_revision` 与当前最新版本。备选：保存即公开。放弃原因：教师需要先审后发。
6. **只评最新版本。** 学生补交后，对旧版本的 `review`、`grade`、`publication` 返回 409，旧版本已有的成绩保留且不再变化。
7. **改分留痕。** 已有分数被改成不同值时必须填写 `reason`；分数范围为 0 至作业满分、最多两位小数，拒绝 NaN、Infinity、布尔值与 null。
8. **预览与下载共用授权。** 班级隔离在服务端：`authorized_file` 先查 `Membership`，非成员对讲义返回 404，其余文件返回 403；学生只能访问自己提交的文件，教师可访问本课程全部提交；列表与按 ID 访问走同一函数。预览输出经 HTML 转义，页面用无脚本 iframe 隔离，不调用第三方服务。备选：预览走第三方 Office 在线服务。放弃原因：文件会离开本系统，且需公网可达。
9. **提交返回 202。** 提交接口在写入版本后返回 202 和 `task_id`，由 worker 异步检查文件；异步三判据归 FND-005。

## Risks / Trade-offs

- DOCX 预览只提取正文与表格，含公式或图形的文档会提示下载原件。
- 预览 TXT/MD/CSV 上限 2 MB，超过只能下载。
- 行锁串行化在同一学生高频补交时会排队，但不同学生互不影响。

## Migration Plan

- 迁移 `0008_homework_review`：新增 `SubmissionVersion.files`、`SubmissionGradeRevision`、`submission_key`、`content_hash` 等字段，`RunPython(copy_legacy_attachments)` 把旧 `attachment` 回填到多文件关联；`attachment` 改为可空。
- 回滚：迁移的数据步骤反向为空操作。新文字提交产生的空 `attachment` 版本无法回退到旧结构，回滚须在维护窗口内恢复匹配的数据库与媒体备份，或前向修复，否则会丢失新增提交。
- 先在独立数据库恢复备份并执行迁移，再升级线上服务。

## Open Questions

- 迁移前的备份恢复演练目前没有仓库内记录，见 `tasks.md` 3.2。
