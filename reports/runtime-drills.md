# 运行环境验证记录

2026-12-08，在 `make up` 启动的整套服务上执行，基于分支 `li-feifan/final-report-restructure`（基于 `c506b3f`）。每条都可用文中的命令复跑。

## 1 停止 worker 后提交（FND-005 整机演练）

命令（学生须是该作业所在课程的学生，会短暂停止并重启 `coursework-worker`）：

```sh
DRILL_PASSWORD=<学生密码> python3 scripts/drill_worker_outage.py --email <学生邮箱> --assignment-id <作业 ID>
```

输出：

```text
16:13:45 coursework-worker 已停止
PASS  worker 停止时提交返回 202 与任务标识  status=202 task_id=6 用时 40 ms
PASS  停止 20 秒后任务仍为 pending  status=200 task=pending
16:14:06 coursework-worker 已恢复
PASS  恢复后任务无需重新提交即变为 succeeded  task=succeeded
```

## 2 nginx 层错误返回 JSON 且不带版本号（SEC-005）

```sh
python3 scripts/verify_nginx_errors.py --outage   # --outage 会停止 backend 约 15 秒
```

```text
PASS  Server 头不带版本号  Server: nginx
PASS  414 超长地址返回 JSON  414 {"error":"请求地址过长"}
PASS  413 请求体过大返回 JSON  413 {"error":"上传内容过大，请压缩后重试"}
PASS  400 非法请求返回 JSON  HTTP/1.1 400 Bad Request
PASS  /api/ 下的 404 返回 JSON  404 {"error": "资源不存在或无权访问"}
PASS  后端停止时 /api/ 返回 JSON（502/503/504）  504 {"error":"服务暂时不可用，请稍后重试"}
```

## 3 镜像不含密钥、缺 .env 拒绝启动、前端只含静态产物（DLV-004）

```sh
./scripts/verify_images.sh
```

```text
PASS  缺少 .env 时 Compose 拒绝启动，提示：Run python scripts/setup_local.py
PASS  campusclaw-team-backend：无 .env 文件，环境变量无密钥
PASS  campusclaw-team-campus-tools：无 .env 文件，环境变量无密钥
PASS  campusclaw-team-sandbox-runner：无 .env 文件，环境变量无密钥
PASS  campusclaw-team-frontend：无 .env 文件，环境变量无密钥
PASS  前端镜像只含静态产物：50x.html assets index.html
```

后端镜像包含源码和测试（运行需要源码），单阶段构建、以 root 运行；这一点已从规约移出，见 [docs/security.md](../docs/security.md)。

## 4 exam-worker 健康检查（EB-001）

```sh
docker compose ps exam-worker
docker compose exec -T exam-worker python manage.py process_exam_sources --health; echo "exit=$?"
```

```text
exam-worker Up 27 minutes (healthy)
exit=0
```
