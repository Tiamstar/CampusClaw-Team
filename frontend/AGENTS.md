# 前端模块规则

写给修改 `frontend/`（Vue 3、TypeScript、Vite、Vitest）的成员和 AI 工具。通用流程、门禁和证据规则见 [根 AGENTS.md](../AGENTS.md)，这里只写前端特有的约束。

## 结构

- 保留现有 Vue 结构：`src/*.vue` 是各工作区，`src/api.ts` 是唯一的请求入口，`src/router.ts` 是路由，`src/*.ts` 放可测试的纯逻辑。新功能先把逻辑抽到 `.ts` 再写测试，避免继续扩大单个 `.vue` 文件。
- 前端不做权限裁决：按钮隐藏只是体验，权限与班级隔离由后端校验（见 [backend/AGENTS.md](../backend/AGENTS.md)）。
- 令牌只保存刷新令牌到 `sessionStorage`（`src/auth.ts`），不写 `localStorage`，不在日志和错误提示里输出令牌。

## 四种状态

每个用户可见的页面或面板覆盖加载、正常、空、错误四种状态，并各有测试：

| 状态 | 现有组件 |
| --- | --- |
| 加载 | `WorkspaceSkeleton.vue` |
| 错误 | `WorkspaceLoadError.vue`（整页）、`RequestErrorPanel.vue`（请求失败，显示请求号） |
| 空 | 写明下一步操作的空状态文案，不留空白 |
| 提交结果 | `ToastStack.vue` / `useToasts.ts` |

## 转义与净化

- 用户和模型产生的文本只经 Vue 插值输出（自动转义）；`v-html` 只接收 `src/htmlArtifacts.ts` 的 `renderMarkdown`（marked 加 DOMPurify）的返回值或 highlight.js 的输出，不自建净化逻辑，不把原始字符串直接放进 `v-html`。
- HTML 预览使用隔离的 `<iframe>`：`HtmlPreview.vue` 为 `sandbox="allow-scripts"` 且 `referrerpolicy="no-referrer"`，`FilePreview.vue` 为 `sandbox=""`。不要给 sandbox 加 `allow-same-origin`。
- 改动净化或预览逻辑时，先往 `backend/core/html_cases.json`（`frontend/tests/htmlArtifacts.test.ts` 逐条读取）补一条能复现问题的输入。

## 路由与未保存拦截

- 路由使用 hash 模式（`/#/courses/{id}/{module}`、`/#/courses/{id}/forum/posts/{id}`、`/#/notifications`）。新增模块要同时改 `router.ts` 的 `courseModules` 与 `tests/routing.test.ts`，保证刷新和分享链接可用。
- 有未保存内容的工作区（测验作答、评分草稿、复习备注、论坛草稿、组卷草稿）必须在离开时拦截：向 App 暴露 `canLeave()`，路由守卫 `router.beforeEach` 会调用它；关闭页面用 `beforeunload`。复习备注用 `unsavedReviewNotes.ts`。
- 倒计时以服务端时间为准，不信任本机时钟。

## 题库与试卷识别

- 模型识别存在漏题和裁图缺陷，界面不得提示“自动入库无误”；必须保留教师校对步骤。
- 模拟照片只能当作单元测试夹具，不记为实拍证据；模型输出结构合法不等于裁图或语义正确。

## 测试、构建与依赖

- 测试在 `frontend/tests/`，文件名与功能对应；先写能复现问题的用例。组件测试用 jsdom 与 `@vue/test-utils`，请求用 `vi.mock('../src/api')`。
- 升级工具链（Node、Vite、Vitest、vue-tsc）后，要重新确认 Node 22 容器构建、类型检查、全部前端测试和 `npm audit --audit-level=high`。
- 依赖只经 `package-lock.json` 变更；`make check-security` 对高危及以上依赖阻断。

```sh
cd frontend && npm ci && npm test            # 全部前端测试
cd frontend && npx vitest run tests/routing.test.ts   # 单个文件
cd frontend && npm run build                 # vue-tsc 类型检查与生产构建
cd frontend && npm run dev                   # 开发服务器，代理到后端 8001 端口
```
