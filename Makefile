PY ?= python3
SANDBOX_REPLICAS ?= 4

.PHONY: data data-ray sandbox-build sandbox-up sandbox-scale serve serve-teacher \
        train-sft train-rft train-opd opd-audit train-grpo train-dapo train-grpo-pro train-sft-pro \
        ray-sft ray-grpo ray-dapo ray-opd cluster-up cluster-down eval dashboard telemetry-up test lint

data:
	$(PY) -m data.ingest
	$(PY) -m data.normalize
	$(PY) -m data.dedup
	$(PY) -m data.annotate
	$(PY) -m data.align_ports
	$(PY) -m data.verify_self_equiv
	$(PY) -m data.split
	$(PY) -m data.build_sft_views

data-ray:
	bash deploy/ray/job.sh data.ray_pipeline

sandbox-build:
	docker build -t chipagent/sim:0.1 sandbox

sandbox-up:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

sandbox-scale:
	docker compose -f deploy/sandbox/compose.yml up -d --scale sandbox=$(SANDBOX_REPLICAS)

serve:
	bash serve/launch_vllm.sh

serve-teacher:
	bash serve/launch_teacher.sh

train-sft:
	$(PY) -m verl.trainer.fsdp_sft_trainer --config train/configs/sft.yaml

train-rft:
	$(PY) -m data.build_rft
	$(PY) -m verl.trainer.fsdp_sft_trainer --config train/configs/rft.yaml

train-opd:
	$(PY) -m verl.trainer.main_ppo --config train/configs/opd.yaml

opd-audit:
	$(PY) -m train.opd

train-grpo:
	$(PY) -m verl.trainer.main_ppo --config train/configs/grpo.yaml

train-dapo:
	$(PY) -m verl.trainer.main_ppo --config train/configs/dapo.yaml

train-grpo-pro:
	$(PY) -m verl.trainer.main_ppo --config train/configs/grpo_pro.yaml

train-sft-pro:
	bash train/swift_sft.sh

ray-sft:
	bash deploy/ray/job.sh verl.trainer.fsdp_sft_trainer --config train/configs/sft.yaml

ray-grpo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config train/configs/grpo.yaml

ray-dapo:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config train/configs/dapo.yaml

ray-opd:
	bash deploy/ray/job.sh verl.trainer.main_ppo --config train/configs/opd.yaml

cluster-up:
	kubectl apply -f deploy/ray/cluster.yaml

cluster-down:
	kubectl delete -f deploy/ray/cluster.yaml

eval:
	$(PY) -m eval.reporter --suites verilogeval rtllm cvdp --gate artifacts/eval/baseline.json

dashboard:
	streamlit run dashboard/app.py

telemetry-up:
	docker compose -f telemetry/compose.yml up -d

test:
	$(PY) -m pytest -q

lint:
	ruff check .