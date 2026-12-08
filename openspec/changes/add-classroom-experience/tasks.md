# 任务清单

本 change 本学期不交付，除第 6 节的规约校验外，所有任务保持 `[ ]`。代码库中没有签到、投票、阅读进度、笔记、公告、邮件提醒或 iCal 的实现，因此没有可勾选的证据；每条任务的 `verify:` 命令是实现完成后用来判定的命令（对应的测试模块尚不存在，需随实现新增）。

## 1. 启动条件

- [ ] 1.1 确认底座与 P0 已有独立验收结论，并决定是否启动 P1、范围与顺序
  - verify: `grep -n "P1" docs/decisions.md`
  - 原因：P0 独立验收（[add-core-teaching-loop](../add-core-teaching-loop/tasks.md) 5.3）尚未执行
- [ ] 1.2 冻结实时通道（SSE 或 WebSocket）、Office 转换限制、邮件渠道与提醒时区策略，写入 design.md
  - verify: `sed -n "/

## 2. E2 课堂互动（classroom-interaction）

- [ ] 2.1 INT-001 签到与补签：窗口与码校验、重复签到幂等、补签留理由与审计
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_checkin --noinput`
  - 原因：未实现，`core.test_checkin` 待新增
- [ ] 2.2 INT-002 投票抢答：事件序号、先持久化后推送、断线补发、关闭后 409
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_live_activity --noinput`
  - 原因：未实现，`core.test_live_activity` 待新增
- [ ] 2.3 INT-003 匿名提问与出勤可见性：广播不含真实作者、学生只看自己的出勤
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_live_activity core.test_checkin --noinput`
  - 原因：未实现

## 3. E6 预览与笔记（preview-notes）

- [ ] 3.1 PRE-001 Office 转 PDF 的受限预览与目录：总时限 120 秒、失败仍可下载原件、衍生文件同权限
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_office_preview --noinput`
  - 原因：未实现，`core.test_office_preview` 待新增；现有 `file_views.preview_file` 只支持 PDF、图片、docx 文本与文本文件
- [ ] 3.2 PRE-002 私有笔记与版本化阅读进度：他人读取 403、过期版本 409、旧版本锚点不迁移
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_notes --noinput`
  - 原因：未实现，`core.test_notes` 待新增
- [ ] 3.3 PRE-003 引用跳转到来源页：来源删除与退课后的提示
  - verify: `cd frontend && npm test -- tests/citationJump.test.ts`
  - 原因：未实现，`tests/citationJump.test.ts` 待新增

## 4. E7 通知与日程（notifications-calendar）

- [ ] 4.1 NTF-001 公告与邮件提醒：状态 queued/accepted/failed、失败不回滚业务、非成员收不到
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_announcements --noinput`
  - 原因：未实现，`core.test_announcements` 待新增；成绩发布通知已存在（`core.test_notifications`，属 ux-foundation）
- [ ] 4.2 NTF-002 去重键、偏好与日历一致性：重试不重复、修改后 UID 不变序号加一
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_calendar --noinput`
  - 原因：未实现，`core.test_calendar` 待新增
- [ ] 4.3 NTF-003 iCal 订阅：令牌至少 128 位、撤销与轮换、越权 404
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_calendar --noinput`
  - 原因：未实现

## 5. 交叉验收

- [ ] 5.1 按 docs/acceptance.md 做交叉验收；未纳入的模块在记录中写明裁剪理由
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && make check`
  - 原因：待队友验收，且依赖第 2 至 4 节
- [ ] 5.2 回归 P0 的统计、提醒与权限口径，确认新增模块没有改变
  - verify: `docker compose run --rm --no-deps backend python manage.py test core --noinput`
  - 原因：依赖第 2 至 4 节

## 6. 规约校验

- [x] 6.1 `openspec validate add-classroom-experience --strict` 退出 0
  - evidence: 本地执行退出码 0；CI 步骤见 .github/workflows/baseline.yml
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate add-classroom-experience --strict --no-interactive`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| INT-001 | 2.1 |
| INT-002 | 2.2 |
| INT-003 | 2.3 |
| PRE-001 | 3.1 |
| PRE-002 | 3.2 |
| PRE-003 | 3.3 |
| NTF-001 | 4.1 |
| NTF-002 | 4.2 |
| NTF-003 | 4.3 |
