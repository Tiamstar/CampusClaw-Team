PYTHON ?= $(shell command -v python3 || command -v python)
COMPOSE ?= docker compose
# 国内网络下载慢时：make up MIRROR_ARGS="--build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn"
MIRROR_ARGS ?=

.PHONY: help up down prepare check check-security risk tunnel tunnel-stop verify-public

help:
	@echo "make up              生成 .env、构建镜像、启动并等待健康检查通过"
	@echo "make down            停止服务，保留数据库和文件卷"
	@echo "make prepare         make check 的前置：.env、db 容器、backend 镜像"
	@echo "make check           迁移漂移、后端回归、前端测试与构建（需先 make prepare）"
	@echo "make check-security  密钥扫描、依赖审计（需 gitleaks 8.30.1、pip-audit 2.10.1）"
	@echo "make tunnel          用 Cloudflare 隧道把本机服务暴露到公网并打印地址（需 cloudflared）"
	@echo "make tunnel-stop     停止隧道"
	@echo "make verify-public   对已部署地址走四步演示（BASE=<地址> CREDS=<账号文件>，账号文件放在仓库外）"
	@echo "make risk            高风险三查：并发、事务、权限共 6 项用例（需 make prepare）"

up:
	$(PYTHON) scripts/setup_local.py
	$(COMPOSE) --profile build build $(MIRROR_ARGS) sandbox-image
	$(COMPOSE) build $(MIRROR_ARGS)
	$(COMPOSE) pull db mailpit
	$(COMPOSE) up -d --no-build --pull never --wait --wait-timeout 180

down:
	$(COMPOSE) down

prepare:
	$(PYTHON) scripts/setup_local.py
	$(COMPOSE) up -d --wait db
	$(COMPOSE) build $(MIRROR_ARGS) backend

check:
	$(PYTHON) scripts/check.py

check-security:
	$(PYTHON) scripts/check.py --security

# 高风险三查，用例与记录见 reports/risk-concurrency.md、risk-transaction.md、risk-authz.md
RISK_TESTS = \
	core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade \
	core.test_index_tasks.IndexTaskTests.test_parallel_claims_do_not_duplicate_execution \
	core.test_index_tasks.IndexTaskTests.test_upload_rolls_back_material_file_and_task_when_enqueue_fails \
	core.test_index_tasks.IndexTaskTests.test_failed_rebuild_keeps_old_chunks_and_atomic_persist_rolls_back \
	core.test_index_tasks.IndexTaskTests.test_authorization_get_is_readonly_and_student_sees_no_task_metadata \
	core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution

risk:
	$(COMPOSE) run --rm -v "$(CURDIR)/backend/core:/app/core:ro" backend python manage.py test $(RISK_TESTS) --noinput

tunnel:
	scripts/tunnel.sh

tunnel-stop:
	scripts/tunnel.sh stop

verify-public:
	@test -n "$(BASE)" -a -n "$(CREDS)" || { echo "用法: make verify-public BASE=https://<地址> CREDS=<账号文件，放在仓库外>"; exit 1; }
	$(PYTHON) scripts/verify_public.py --base "$(BASE)" --creds "$(CREDS)"
