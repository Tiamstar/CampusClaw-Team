# homework Specification

## Purpose
规定作业提交、人工批改与文件预览的行为：学生可用文字与多个附件提交并保留历史版本，重试不产生重复版本；教师批改后由教师决定何时向学生公开成绩，并发修改与越权被拒绝；课程文件可在页面预览且与下载使用同一授权；教师发布作业时截止时间必须在未来，作业带有服务端计算的截止状态与明确的格式提示，教师可删除没有提交的作业和未被占用的课程资料。目的是让教师先审后发，学生在截止前能可靠提交，且不会看到未公开的成绩，也不会因误建的作业或资料残留而困扰。

## Requirements

### Requirement: HW-001 文字与多附件版本提交

系统 SHALL 接受仅文字、仅附件或混合的提交，每次提交生成新版本并保留历史版本；提交 MUST 在写入前完成校验，失败时不留下版本或文件；同一提交标识重放 MUST NOT 产生重复版本。

#### Scenario: 混合提交与幂等重试
- **GIVEN** 本班学生，作业未截止
- **WHEN** 提交文字与两个附件，再用同一 `submission_key` 重试相同内容
- **THEN** 首次返回 202 且版本号递增，重试返回 200 与原版本，`SubmissionVersion` 只增加一条
- **AND** 本人与任课教师可预览和下载全部文件，同班其他学生返回 403（同课程但非所有者）

#### Scenario: 同键不同内容
- **GIVEN** 已用 `submission_key` 提交过一次
- **WHEN** 以同一 `submission_key` 提交不同文字
- **THEN** 返回 409，原版本内容不变

#### Scenario: 非法输入被拒绝且无残留
- **GIVEN** 本班学生，作业未截止
- **WHEN** 提交内容为空、文字超过 50000 字、附件超过 10 个、扩展名不在白名单（如 `.exe`），或写入版本时发生异常
- **THEN** 前四种返回 400，最后一种异常向上传播；`StoredFile` 数量不变，媒体目录无新增文件

#### Scenario: 截止后与非学生
- **GIVEN** 作业不允许迟交且已过截止时间，或调用者是教师、非本课程成员
- **WHEN** 提交新内容
- **THEN** 截止后与教师提交返回 403，非本课程成员返回 404（响应与不存在的作业相同），均不生成版本；截止后用原 `submission_key` 重放原内容仍返回 200，历史文件仍可下载

### Requirement: HW-002 教师批改与可控公开

系统 SHALL 提供未提交、已提交、待批改、已批改四种提交状态；仅任课教师可评分，评分 MUST 携带期望修订号，改分 MUST 填写原因；学生 MUST 仅在教师公开后看到分数与评语，公开可撤回。

#### Scenario: 保存、公开与撤回
- **GIVEN** 学生已提交，教师已开始批改
- **WHEN** 教师保存分数 85.50 与评语，随后公开，再撤回
- **THEN** 保存后学生的提交状态为 `graded`，但 `grade` 为空且响应不含评语；公开后学生可见 85.50；撤回后 `grade` 再次为空

#### Scenario: 他人与越权
- **GIVEN** 同班另一学生，或学生角色调用教师接口
- **WHEN** 读取他人成绩，或调用 `review`、`grade`、`publication`
- **THEN** 读取不到成绩；教师接口返回 403，并写入 `grade.write.denied` 审计

#### Scenario: 非法分数
- **GIVEN** 教师已登录且持有当前修订号
- **WHEN** 提交分数 `NaN`、`Infinity`、`-1`、超过满分、三位小数、布尔值或 null
- **THEN** 全部返回 400，版本分数不变

#### Scenario: 过期修订、缺少改分原因与补交
- **GIVEN** 版本已评分
- **WHEN** 教师改分但不填 `reason`，或使用过期 `expected_revision`，或学生补交后对旧版本评分、公开
- **THEN** 缺原因返回 400，过期修订与旧版本返回 409，均不改变已保存的成绩
- **AND** 学生补交后提交状态回到 `submitted`，旧版本已有成绩保留

### Requirement: HW-003 文件大窗预览与下载

系统 SHALL 为课程资料、题目附件与提交文件提供下载与页面预览，预览与下载 MUST 使用同一授权函数；PDF、PNG/JPEG/WebP、DOCX、2 MB 以内 TXT/MD/CSV SHALL 可预览，其他格式 MUST 返回明确的不可预览状态并保留下载。

#### Scenario: 支持的格式
- **GIVEN** 本人的 PDF、DOCX、PNG 与含 `<script>` 文本的 TXT 提交文件
- **WHEN** 请求各文件的预览地址
- **THEN** 均返回 200；DOCX 与 TXT 的响应中 `<script>` 被转义为 `&lt;script&gt;`，不含可执行标签

#### Scenario: 不支持与损坏的文件
- **GIVEN** 一个 `.zip` 提交文件与两个内容损坏的 `.pdf`、`.docx`
- **WHEN** 请求预览
- **THEN** `.zip` 返回 415，损坏文件返回 422，三者的下载地址仍返回 200

#### Scenario: 同班他人与非成员
- **GIVEN** 同班另一学生，或不属于该课程的用户
- **WHEN** 请求他人提交文件的预览或下载
- **THEN** 同班学生返回 403；非本课程成员对提交文件与课程资料均返回 404，响应体固定为 `{"error": "资源不存在或无权访问"}`，与不存在的文件相同

### Requirement: HW-004 作业截止校验、截止状态与格式提示

系统 SHALL 拒绝截止时间不晚于当前时间的作业创建；作业列表与详情 MUST 返回由服务端时钟计算的 `is_past_due` 与 `is_closed`（已过截止且不允许迟交）以及 `effective_extensions`、`extensions_restricted`；附件格式被拒绝时，错误文案 MUST 列出该作业或系统实际支持的格式。

#### Scenario: 截止时间必须在未来
- **GIVEN** 任课教师
- **WHEN** `POST /api/courses/{id}/assignments/` 提交已过去 1 分钟的 `due_at`（含 `allow_late` 为 true 的情形）
- **THEN** 均返回 400，`error` 含“截止时间必须晚于当前时间”，`Assignment` 表无新增记录；提交未来的 `due_at` 返回 201

#### Scenario: 缺少或不带时区的截止时间
- **GIVEN** 任课教师
- **WHEN** 提交的 `due_at` 为不带时区的 `2099-01-01T00:00:00`，或缺失
- **THEN** 返回 400，`error` 含“带时区”，不创建作业

#### Scenario: 列表与详情的截止状态
- **GIVEN** 三份作业：截止时间在未来；已过截止且不允许迟交；已过截止但允许迟交
- **WHEN** 教师与学生分别读取课程作业列表与每份作业详情
- **THEN** 三份作业的 `(is_past_due, is_closed)` 依次为 `(false, false)`、`(true, true)`、`(true, false)`，列表与详情一致
- **AND** 对 `is_closed` 为 true 的作业提交新内容返回 403，不生成版本；前端据 `is_closed` 显示“已截止”并禁用文字框、文件选择与提交按钮，允许迟交的作业保持可提交

#### Scenario: 附件格式被拒时列出支持格式
- **GIVEN** 学生向限定了格式（`allowed_extensions` 为 `pdf`、`docx`）的作业提交 `bad.exe`，或向未限定格式的作业提交 `bad.exe`，或教师上传 `bad.exe` 为课程资料
- **WHEN** 提交与上传
- **THEN** 三者均返回 400，`error` 分别列出该作业的 `pdf`、`docx`（不含 `png`）、系统支持的全部格式（含 `pdf`、`docx`、`png`）、“不支持此文件格式”与支持格式（含 `md`）；`SubmissionVersion` 与 `Material` 无新增

#### Scenario: 详情报告生效格式且不改写设置
- **GIVEN** 一份未限定格式的作业与一份限定为 `pdf` 的作业
- **WHEN** 学生读取两者详情与列表
- **THEN** 未限定者的 `allowed_extensions` 为空、`extensions_restricted` 为 false、`effective_extensions` 为系统全部格式；限定者为 `['pdf']`、true、`['pdf']`

### Requirement: HW-005 教师删除作业与课程资料

系统 SHALL 允许任课教师删除本课程的作业和课程资料，成功返回 204 并写入审计；删除 MUST 在服务端按行锁校验教师身份：学生返回 403，非本课程成员返回 404，未登录返回 401；已有学生提交的作业 MUST 返回 409 且不删除任何数据；存在排队或运行中索引任务的资料、被知识图谱引用的资料 MUST 返回 409 且保留全部数据；落盘文件 MUST 仅在数据库提交成功后删除。

#### Scenario: 教师删除没有提交的作业
- **GIVEN** 任课教师，作业带一个附件且无任何提交
- **WHEN** `DELETE /api/assignments/{id}/`
- **THEN** 返回 204，作业与附件记录消失，附件文件从存储中删除，`AuditEvent` 含 `assignment.delete`（操作人、课程、`assignment:{id}`）；再次读取与删除均返回 404

#### Scenario: 作业删除的越权与冲突
- **GIVEN** 同课程学生、外班教师、未登录请求，或已有学生提交的作业，或角色已被改为学生的原教师
- **WHEN** `DELETE /api/assignments/{id}/`
- **THEN** 学生与被降为学生的原教师返回 403，外班教师返回 404，未登录返回 401，均不写 `assignment.delete` 审计且作业仍在
- **AND** 已有提交的作业返回 409，`error` 含“提交”，作业、附件文件与全部版本保持不变

#### Scenario: 教师删除课程资料及其索引
- **GIVEN** 任课教师，资料已建索引（知识条目、片段、向量、已成功的索引任务）
- **WHEN** `DELETE /api/materials/{id}/`
- **THEN** 返回 204，资料、知识条目、片段、向量、索引任务与附件记录全部消失，存储中的文件被删除，课程资料列表为空，`AuditEvent` 含 `material.delete`；再次删除返回 404

#### Scenario: 资料删除的越权
- **GIVEN** 同课程学生、外班教师、未登录请求
- **WHEN** `DELETE /api/materials/{id}/`
- **THEN** 分别返回 403、404、401，资料、文件与索引保持不变，不写 `material.delete` 审计

#### Scenario: 资料被占用时拒绝删除
- **GIVEN** 资料存在状态为 `running` 的索引任务，或被知识图谱资源引用
- **WHEN** 教师 `DELETE /api/materials/{id}/`
- **THEN** 前者返回 409 且 `error` 含“索引”，后者返回 409 且 `error` 含“知识图谱”，不返回 500；资料、片段与文件均保留
