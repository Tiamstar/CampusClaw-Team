# 教学技能调研与选型

写给想知道"内置教学技能从哪来、为什么选这些"的评审者和维护技能目录的开发者：记录 2026-11-04 的来源调查、选型依据，以及当前 18 项技能的清单。技能怎样绑定到课程助手、谁能改，见 [features/assistant-and-skills.md](../features/assistant-and-skills.md)。

## 结论

调查了六个公开仓库，目录合计约 200 个 `SKILL.md`。当前内置目录 `backend/core/teaching_skills/catalog.json` 共 18 项：

- 13 项改编自三个 MIT 许可的仓库，固定到提交号，保留上游原文与许可，正文改写为中文执行流程；
- 5 项为项目自建：`course-guide`、`learning-analytics`、`academic-reading`（2026-11-04 随目录建立），`exam-bank`、`question-bank`（2026-11-17 随试卷识别与题库功能加入）。

数量以 `catalog.json` 为准；增减技能时改目录并同步本文。

```bash
python3 -I -c "import json;d=json.load(open('backend/core/teaching_skills/catalog.json'));print(len(d), sum(x['license']=='MIT' for x in d))"   # 18 13
```

## 调研来源

| 来源 | 侧重与规模 | 处理 |
| --- | --- | --- |
| SkillMedev/educators-toolkit | 6 项教师工作流：课程安排、备课、分层、测验、量规与反馈 | 采用全部 6 项并中文改编 |
| bstellato/ai-teaching-skills | 3 项学习者推理与互教技能 | 采用逐步引导、解答对照、角色互教 3 项 |
| yugash007/edu-agent-skills | 20 项学习技能，另有技能模板 | 采用错因诊断、间隔复习、回忆卡、编程调试辅导 4 项 |
| learning-commons-org/agent-skills | 4 项 K–12 备课、分层、理解检查技能，Apache-2.0 | 仅作对照：面向 K–12，大学课程适配成本高 |
| GarethManning/education-agent-skills | 165 项课程、评价、提问与学习科学技能，CC BY-SA 4.0 | 仅用于方向调研，未复制其材料（许可要求相同方式共享） |
| mprokopov/teaching-skills | 先修技能图与课前诊断，MIT | 作为知识图谱与入学诊断的后续参考，未采用 |

采用的三个仓库固定提交如下，目录项的 `version` 字段形如 `82b4a73c+campus.1`（上游提交前 8 位加本项目改编序号）。

| 仓库 | 固定提交 |
| --- | --- |
| [SkillMedev/educators-toolkit](https://github.com/SkillMedev/educators-toolkit/tree/82b4a73c6b4347cc1ce71dc6a6a050a9a6c37504) | `82b4a73c6b4347cc1ce71dc6a6a050a9a6c37504` |
| [bstellato/ai-teaching-skills](https://github.com/bstellato/ai-teaching-skills/tree/6d3f85726e7b0fedacc8a078e174161293777044) | `6d3f85726e7b0fedacc8a078e174161293777044` |
| [yugash007/edu-agent-skills](https://github.com/yugash007/edu-agent-skills/tree/e75f44303570bb2eae37a8f7536c0358be2502ee) | `e75f44303570bb2eae37a8f7536c0358be2502ee` |

另三个仓库（Learning Commons、Education Agent Skills Library、Course Teaching Skills）的调研版本为 `8b0599c2…`、`135d6275…`、`793b1c69…`，未采用其内容。

## 选型依据

按四条筛选：教学任务是否明确；是否有可执行的步骤和可观察的产物；是否适合中文大学课程；能否在当前平台内完成（不依赖外部工作区、长期记忆或自动提醒）。Learning Commons 因面向 K–12 被排除，Education Agent Skills Library 因许可与规模只作方向参考。

## 当前技能（18 项）

| 方向 | 技能 id | 名称 | 来源 |
| --- | --- | --- | --- |
| 备课设计 | `curriculum-mapper` | 课程目标与教学进度 | SkillMe 教学工具包（改编） |
| 备课设计 | `lesson-plan-builder` | 单课教案设计 | 同上 |
| 备课设计 | `differentiated-instruction` | 分层教学与学习支架 | 同上 |
| 作业测评 | `quiz-generator` | 诊断测验与题目设计 | 同上 |
| 作业测评 | `rubric-builder` | 评分量规设计 | 同上 |
| 作业测评 | `student-feedback-writer` | 作业反馈与改进建议 | 同上 |
| 个别辅导 | `socratic-tutor` | 苏格拉底解题引导 | AI Teaching Skills（改编） |
| 个别辅导 | `worked-solution-review` | 参考解答对照学习 | 同上 |
| 个别辅导 | `teach-back` | 费曼讲解与角色互教 | 同上 |
| 错题复习 | `misconception-detector` | 错因诊断与概念纠偏 | Edu Agent Skills（改编） |
| 错题复习 | `spaced-review` | 间隔复习计划 | 同上 |
| 错题复习 | `flashcards` | 主动回忆学习卡片 | 同上 |
| 编程实验 | `programming-tutor` | 编程实验与调试辅导 | 同上 |
| 资料研读 | `course-guide` | 课程资料循证答疑 | 自建 |
| 资料研读 | `academic-reading` | 论文与学术阅读指导 | 自建 |
| 作业测评 | `learning-analytics` | 学习数据与测验统计解读 | 自建 |
| 作业测评 | `exam-bank` | 试卷图文识别 | 自建 |
| 作业测评 | `question-bank` | 教师题库检索 | 自建 |

目录里没有"作业批改""错题讲解""解题引导"三项课程必做技能：它们是服务端后台任务，不属于可绑定到助手的教学技能，见 [features/coursework.md](../features/coursework.md)。

## 平台适配

- 位置：`backend/core/teaching_skills/<技能 id>/`。改编技能含中文执行流程 `SKILL.md`、固定版本的上游原文 `references/upstream.md`、标明改编的 `ATTRIBUTION.md` 和原许可 `LICENSE`；目录元数据记录仓库、提交、路径与版本。自建技能没有上游文件，其中 `learning-analytics` 带一个脚本。
- 外部依赖改写：涉及外部工作区文件、学习记忆和自动提醒的步骤，改为当前对话里可执行的教学流程或可下载的建议。平台尚未提供的日程、正式题库发布和最终记分，由技能明确说明边界。
- 脚本：只有确实含脚本的技能才注册脚本执行器，脚本在隔离容器里运行，见 [security.md](../security.md)。
- 旧目录：早期的通用开发、部署、设计类技能已从内置目录移除，历史保留在标签 `v0.1.0-baseline`。个人上传的技能按所有者隔离。旧版的 `data-analysis`、`course-retrieval`、`research-reader` 等绑定按相近用途解析到新技能，没有对应项的旧绑定不再执行。

## 已知限制

- 技能的教学效果只验证过加载、代表性对话和脚本执行，没有真实师生反馈；使用者反馈见 [reports/feedback.md](../../reports/feedback.md)。
- 六个来源的筛选是人工完成的，没有定量对比。
