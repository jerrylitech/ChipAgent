PY ?= python3
SANDBOX_REPLICAS ?= 4

.PHONY: data data-ray sandbox-build sandbox-up sandbox-scale serve serve-teacher \
        train-sft train-rft train-opd opd-audit train-grpo train-dapo train-grpo-pro train-sft-pro \
        ray-sft ray-grpo ray-dapo ray-opd cluster-up cluster-down eval dashboard telemetry-up test lint format typecheck

data:
	$(PY) -m chipagent.data.ingest
	$(PY) -m chipagent.data.normalize
	$(PY) -m chipagent.data.deduplicate
	$(PY) -m chipagent.data.annotate
	$(PY) -m chipagent.data.align_ports
	$(PY) -m chipagent.data.verify_dual_sim_equivalence
	$(PY) -m chipagent.data.split
	$(PY) -m chipagent.data.build_sft_views

data-ray:
	bash deploy/ray/job.sh chipagent.data.ray_data_funnel

sandbox-build:
	docker build -t chipagent/sim:0.1 -f chipagent/sandbox/Dockerfile .

sandbox-up:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

sandbox-scale:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

serve:
	bash chipagent/serve/launch_vllm.sh

serve-teacher:
	bash chipagent/serve/launch_teacher.sh

# verl entrypoints below run the MiMo team's fork: github.com/XiaomiMiMo/verl
train-sft:
	$(PY) -m verl.trainer.fsdp_sft_trainer --config chipagent/train/configs/sft.yaml

train-rft:
	$(PY) -m chipagent.data.build_rejection_sampling_data
	$(PY) -m verl.trainer.fsdp_sft_trainer --config chipagent/train/configs/rft.yaml

train-opd:
	$(PY) -m verl.trainer.main_ppo --config chipagent/train/configs/opd.yaml

opd-audit:
	$(PY) -m chipagent.train.on_policy_distillation

train-grpo:
	$(PY) -m verl.trainer.main_ppo --config chipagent/train/configs/grpo.yaml

train-dapo:
	$(PY) -m verl.trainer.main_ppo --config chipagent/train/configs/dapo.yaml

train-grpo-pro:
	$(PY) -m verl.trainer.main_ppo --config chipagent/train/configs/grpo_pro.yaml

train-sft-pro:
	bash chipagent/train/swift_sft.sh

ray-sft:
	bash deploy/ray/job.sh verl.trainer.fsdp_sft_trainer --config chipagent/train/configs/sft.yaml

ray-grpo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config chipagent/train/configs/grpo.yaml

ray-dapo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config chipagent/train/configs/dapo.yaml

ray-opd:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config chipagent/train/configs/opd.yaml

cluster-up:
	kubectl apply -f deploy/ray/cluster.yaml

cluster-down:
	kubectl delete -f deploy/ray/cluster.yaml

eval:
	$(PY) -m chipagent.eval.pass_at_k_reporter --suites verilogeval rtllm cvdp --gate artifacts/eval/baseline.json

dashboard:
	streamlit run chipagent/dashboard/app.py

telemetry-up:
	docker compose -f chipagent/telemetry/compose.yml up -d

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .
format:
	$(PY) -m ruff format .

typecheck:
	$(PY) -m mypy
