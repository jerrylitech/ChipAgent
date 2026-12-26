PY ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)
SANDBOX_REPLICAS ?= 4

# Load repo-local .env (see .env.example) for make targets.
ifneq (,$(wildcard .env))
include .env
export
endif

.PHONY: data data-ray internal-benchmark sandbox-build sandbox-up sandbox-scale serve serve-teacher \
        train-sft train-opd opd-audit train-opsd-local bailian-opd-plan bailian-opd-submit \
        train-grpo train-dapo train-grpo-pro train-sft-pro \
        ray-sft ray-grpo ray-dapo ray-opd cluster-up cluster-down eval dashboard telemetry-up test lint format typecheck smoke smoke-open100 site-dashboard

data:
	$(PY) -m rtlcodingagent.data.ingest
	$(PY) -m rtlcodingagent.data.normalize
	$(PY) -m rtlcodingagent.data.deduplicate
	$(PY) -m rtlcodingagent.data.annotate
	$(PY) -m rtlcodingagent.data.align_ports
	$(PY) -m rtlcodingagent.data.verify_dual_sim_equivalence
	$(PY) -m rtlcodingagent.data.split
	$(PY) -m rtlcodingagent.data.build_sft_views
	$(PY) -m rtlcodingagent.data.build_sft_train_set
	$(PY) -m rtlcodingagent.data.build_rl_task_pool

data-ray:
	bash deploy/ray/job.sh rtlcodingagent.data.ray_data_funnel

internal-benchmark:
	$(PY) -m rtlcodingagent.data.internal_benchmark

sandbox-build:
	docker build -t rtlcodingagent/sim:0.1 -f rtlcodingagent/sandbox/Dockerfile .

sandbox-up:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

sandbox-scale:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

serve:
	bash rtlcodingagent/serve/launch_vllm.sh

serve-teacher:
	bash rtlcodingagent/serve/launch_teacher.sh

# verl entrypoints below run the MiMo team's fork: github.com/XiaomiMiMo/verl
train-sft:
	$(PY) -m verl.trainer.fsdp_sft_trainer --config rtlcodingagent/train/configs/sft.yaml

train-opd:
	$(PY) -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/opd.yaml

opd-audit:
	$(PY) -m rtlcodingagent.train.on_policy_distillation

train-opsd-local:
	$(PY) -m rtlcodingagent.train.opsd_local

bailian-opd-plan:
	$(PY) -m rtlcodingagent.train.bailian_opd --dry-run

bailian-opd-submit:
	$(PY) -m rtlcodingagent.train.bailian_opd --submit

train-grpo:
	$(PY) -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo.yaml

train-dapo:
	$(PY) -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/dapo.yaml

train-grpo-pro:
	$(PY) -m verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo_pro.yaml

train-sft-pro:
	bash rtlcodingagent/train/swift_sft.sh

ray-sft:
	bash deploy/ray/job.sh verl.trainer.fsdp_sft_trainer --config rtlcodingagent/train/configs/sft.yaml

ray-grpo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config rtlcodingagent/train/configs/grpo.yaml

ray-dapo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config rtlcodingagent/train/configs/dapo.yaml

ray-opd:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config rtlcodingagent/train/configs/opd.yaml

cluster-up:
	kubectl apply -f deploy/ray/cluster.yaml

cluster-down:
	kubectl delete -f deploy/ray/cluster.yaml

eval:
	$(PY) -m rtlcodingagent.eval.pass_at_k_reporter --suites verilogeval rtllm cvdp --gate artifacts/eval/baseline.json

dashboard:
	streamlit run rtlcodingagent/dashboard/app.py

telemetry-up:
	docker compose -f rtlcodingagent/telemetry/compose.yml up -d

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .
format:
	$(PY) -m ruff format .

typecheck:
	$(PY) -m mypy

# Local smoke episode (docs/smoke-test.md): golden-patch tier by default, pure
# CPU. SMOKE_WITH_MODEL=1 runs one 7B rollout (needs SMOKE_MODEL_BASE_URL and
# `make sandbox-up`); --live-sandbox replays the golden patch on the live tools.
smoke:
	$(PY) -m rtlcodingagent.harness.smoke_episode_runner --profile data/smoke/smoke_profile.yaml

smoke-open100:
	$(PY) -m rtlcodingagent.harness.smoke_episode_runner --profile data/smoke/open100_profile.yaml

site-dashboard: smoke
	$(PY) -c "from rtlcodingagent.harness.smoke_dashboard import write_site_dashboard; write_site_dashboard()"
