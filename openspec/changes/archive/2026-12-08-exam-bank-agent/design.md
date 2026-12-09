## Context

题库原有 `Question`，导入限固定模板。本 change 在其上增加来源 `ExamSource`（原文件、识别单元、草稿、题目映射、`revision`、租约）、题组 `QuestionGroup`（共享材料）、图像 `QuestionAsset` 与整卷索引 `ExamPaperEntry`。识别由独立 worker 容器执行，与 Web 进程分开。

## Goals / Non-Goals

- 目标：EB-001 至 EB-006 可由 `core.test_exam_bank`、`core.test_quiz_ai` 与前端 `examWorkspace.test.ts`、`paperImageCropper.test.ts` 判定。
- 非目标：见 `proposal.md` 的 Non-goals。

## Decisions

1. **班级与所有者隔离在服务端数据访问层。** 每个入口先 `teacher(user, course_id)` 校验任课教师身份，再 `own_source` 校验来源所有者；列表只返回 `owner=request.user` 的来源，按 ID 访问同样校验，同课程的其他教师得到 403。备选：同课程教师共享来源。放弃原因：原卷含答案与解析，教师之间默认私有。
2. **识别作为持久任务，不在请求内同步执行。** 上传只写 `ExamSource(status='queued')` 并返回 201；`exam-worker` 以 `select_for_update(skip_locked=True)` 领取，写入 `lease_token` 与 8 分钟 `lease_until`；写结果时校验 token 与租约，晚到结果不会覆盖。租约过期的任务被置为 `failed`，不会隐式恢复，由教师显式重试或转人工整理。备选：请求内同步调用模型。放弃原因：扫描件识别可达数分钟，会占满 Web 进程并随请求超时丢失。
3. **上传幂等键。** `request_key`（16 至 64 位 `[A-Za-z0-9_-]`）与 `(course, owner)` 唯一约束绑定文件摘要：同键同文件返回原来源，同键异文件 409。上传在课程行锁与同一事务内完成幂等判断、来源记录与审计；同一教师在同一课程同时排队或运行的任务最多 3 个，超出返回 429。
4. **多张照片合成同一来源。** 最多 12 张、合计 20 MiB，单张不超过 2000 万像素，按选择顺序合成 PDF，摘要由各照片摘要有序拼接，所以同一批照片重试幂等。
5. **模型输出不可信。** `clean_draft` 校验结构、类型、来源单元引用与资产标记；识别结果中的答案、解析与分值一律清除（只保留教师填写的内容），错误信息只用受控文案，不保存模型原文。备选：保留模型给出的参考答案。放弃原因：模型编造答案会被教师误认为已校对。
6. **确认入库是单个事务。** 先全量校验（题组标题、资产归属、题目规则），再创建题组、题目与 `ExamPaperEntry`；任一项失败不留部分数据；重复确认返回原映射。备选：边校验边入库。放弃原因：失败会留下残缺题组。
7. **整卷编辑用版本校验。** 来源 `revision`、题目 `revision`、题组 `revision` 三层，保存时必须与读取时一致，否则 409，前端保留本地编辑；被移除的题目只停用不删除，保证已有答卷快照可回溯。
8. **分值只在组卷时设置。** 题库的 `score` 允许为空；组卷请求必须逐题给 `question_scores`；开考时把材料、题目、分值写入答卷快照，之后题库修改不影响已开考答卷。题组必须整组入卷，否则组卷失败。
9. **资源授权。** 题库图像仅所有者与持有含该图的本人冻结答卷的学生可读；解析图在 `answers_at` 之前对学生 403；整页原图对学生始终 403，防止泄露答案。
10. **AI 评阅建议。** 建议写入 `QuizSuggestion`，不写 `QuizAttempt.scores`；生成前在答卷行锁内读取 `grade_revision`，完成时若版本已变化则标记失败；同一答卷已有运行中建议返回 409，超过 5 分钟的运行中记录视为中断。

## Risks / Trade-offs

- 模型可能漏题或错分题组，只能由教师校对发现；没有自动召回率指标。
- 租约内的 worker 崩溃要等 8 分钟才会被标记为失败。
- 照片合成 PDF 会降采样到 2000 像素宽，小字可能不清。
- 单 worker 串行处理，多个教师同时上传时排队时间增加。

## Migration Plan

- `0026_exam_bank_agent`：新增 `ExamSource`、`QuestionGroup`、`QuestionAsset` 及 `Question` 的来源与分组字段。
- `0027_bank_optional_answers_exam_scores`：`Question.score` 改为可空，`Quiz` 新增 `question_scores`；题库答案允许为空由校验规则实现，无结构变更。
- `0028_editable_paper_index`：新增 `ExamPaperEntry`、编辑历史并回填已入库来源（`RunPython` 反向为空操作）。
- `0029_original_exam_filename`：新增原文件名并回填。
- 回滚：新增表可删除，回填不可逆；已入库的题组与答卷快照在回滚后会失去来源索引，生产回滚须先备份数据库与媒体并恢复整套。

## Open Questions

- 题库规模增大后组卷预览逐页查找所选题的开销，是否需要改为按题 ID 批量读取。
