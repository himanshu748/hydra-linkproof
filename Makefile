# Every number in README.md comes from `make eval`.
PY ?= .venv/bin/python
export PYTHONPATH := $(CURDIR)
N_QUESTIONS ?= 100
export N_QUESTIONS

.PHONY: setup data hydradb ingest eval all clean

setup:
	uv venv -q .venv || python3 -m venv .venv
	uv pip install -q --python .venv/bin/python -r requirements.txt || .venv/bin/pip install -r requirements.txt
	# WordLlama ships its weights in the wheel; copy them to its cache so it never downloads
	$(PY) -c "import wordllama,os,shutil;d=os.path.dirname(wordllama.__file__);c=os.path.expanduser('~/.cache/wordllama');[shutil.copytree(os.path.join(d,x),os.path.join(c,x),dirs_exist_ok=True) for x in ('weights','tokenizers')]"

data:
	./scripts/get_data.sh

hydradb:
	./scripts/start_hydradb.sh

ingest: hydradb
	$(PY) -m prove.ingest

eval: hydradb
	@test -f results/ingest.json || $(MAKE) ingest
	$(PY) -m prove.eval
	$(PY) -m prove.report

all: setup data ingest eval

clean:
	rm -rf results/answers_*.jsonl results/summary.json
