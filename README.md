# Small open-weight models on RoboEval (this fork)

This fork asks **how well small open-weight LLMs (1.5B–12B, run locally on a laptop) can program a service robot, and why they fail.**

| model (Ollama, Q4_K_M) | RoboEval success | typos | distractor | hints | steps |
|---|---|---|---|---|---|
| Gemma-3 12B | **68.8%** | 58.8 | 64.2 | 71.7 | 87.1 |
| Qwen3-VL 8B Instruct | 54.2% | 49.6 | 48.3 | 69.6 | 75.0 |
| Qwen2.5-Coder 7B | 51.7% | 37.5 | 39.6 | 47.9 | 65.4 |
| Mistral 7B Instruct v0.3 | 23.5% | 16.7 | 16.7 | 38.8 | 63.7 |
| Qwen2.5-Coder 1.5B | 21.0% | 13.8 | 6.2 | 11.2 | 33.8 |
| Llama-3.2 3B | 10.2% | 10.4 | 3.8 | 10.0 | 14.6 |

### Reproduce (no GPU, no API keys)

Requirements: Python ≥ 3.10, [Ollama](https://ollama.com) ≥ 0.20, about 25 GB of disk for the models.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-local.txt
for m in qwen2.5-coder:1.5b llama3.2:3b mistral:7b-instruct qwen2.5-coder:7b qwen3-vl:8b-instruct gemma3:12b; do ollama pull $m; done
OLLAMA_NUM_PARALLEL=4 ollama serve &     # parallel slots roughly double throughput

# one run = generate + simulate + check (resumable: existing completions are skipped)
.venv/bin/python -m experiments.run_experiment --model qwen2.5-coder:7b --variant baseline -n 5
# the whole study (~9 h on an M4 Pro; set MODELS="..." to choose a subset)
experiments/run_all.sh
# tables (results/summary.md, results/*.csv) and figures (docs/figures/*.png)
.venv/bin/python -m experiments.analyze
```

You can check the analysis without running any model: every generated program, its prompt, its simulator traces and its verdict are committed in `results/runs/*.jsonl.gz`.
- `python -m experiments.analyze` regenerates all tables and figures.
- `python -m experiments.run_experiment --model <tag> --variant <v> --skip-generate` re-simulates and re-scores the stored programs.

| path | what |
|---|---|
| `models/OllamaModel.py` | local backend (raw completion, same prompting protocol as the paper used for open models) |
| `experiments/variants.py` | the 4 task variants: `typos`, `distractor` (harder), `hints`, `steps` (easier) |
| `experiments/run_experiment.py` | generation + evaluation; also records which temporal checks failed |
| `experiments/analyze.py` | success rates, bootstrap CIs, failure taxonomy, variant effects, ranking |
| `results/summary.md`, `results/failure_examples.md` | generated results and example failing programs |

Small fixes to the original harness were needed to run it; none of them changes the scoring: model backends are imported lazily (`models/model_factory.py`), completions are saved JSON-encoded so outputs containing `"""` don't break the file (`code_generation/completions.py`), the tracer uses `sys.executable` (`benchmark/simple_tracer.py`), and result names use `Path.stem` so paths containing dots work (`misc/utils.py`).

---

# CodeBotler Overview

[![Build Status](https://github.com/ut-amrl/robot_commands/actions/workflows/buildTest.yml/badge.svg)](https://github.com/ut-amrl/robot_commands/actions)

![CodeBotler Web Interface](docs/assets/images/et_gif.gif)

CodeBotler is a system that converts natural language task descriptions into robot-agnostic programs that can be executed by general-purpose service mobile robots. It includes a benchmark (RoboEval) designed for evaluating Large Language Models (LLMs) in the context of code generation for mobile robot service tasks.

This project consists of two key components:
* [CodeBotler](#codebotler-deploy-quick-start-guide): This system features a web interface designed for generating general-purpose service mobile robot programs, along with a ROS (Robot Operating System) Action client for deploying these programs on a robot. It offers the flexibility to explore the code generation capabilities of CodeBotler in two ways: as a standalone system without a robot, as illustrated in the figure above, or by actual deployment on a real robot.


* [RoboEval](#roboeval-benchmark-quick-start-guide): This benchmark for code generation features a suite of 16 user task descriptions, each with 5 paraphrases of the prompt. It includes a symbolic simulator and a temporal trace evaluator, specifically designed to assess Large Language Models (LLMs) in their ability to generate code for service mobile robot tasks.

Project website: https://amrl.cs.utexas.edu/codebotler

## Requirements

We provide a conda environment to run our code. To create and activate the environment:
```shell
conda create -n codebotler python=3.12.8 pip
conda activate codebotler
pip install -r requirements.txt
```
After installing the conda environment, please go to [pytorch's official website](https://pytorch.org/get-started/locally/) to install the pytorch corresponding to your cuda version (**Note: do not install the cpu version**). 

**Language Model Options**
* To use an OpenAI model, you will need an [OpenAI key](https://platform.openai.com/account/api-keys), either saved in a file named `.openai_api_key`, or in the `OPENAI_API_KEY` environment variable.
* To use a PaLM model, you will need a [Google Generative API key](https://developers.generativeai.google/tutorials/setup), either saved in a file named `.palm_api_key`, or in the `PALM_API_KEY` environment variable.
* You can use any pretrained model compatible with the [HuggingFace AutoModel](https://huggingface.co/transformers/v3.5.1/model_doc/auto.html#automodelforcausallm) interface, including open-source models from the [HuggingFace repository](https://huggingface.co/models) such as [Starcoder](https://huggingface.co/bigcode/starcoder). Note that some models, including Starcoder, require you to agree to the HuggingFace terms of use, and you must be logged in using `huggingface-cli login`.
* You can also use a [HuggingFace Inference Endpoint](https://huggingface.co/docs/inference-endpoints/index).


## CodeBotler Deployment Quick-Start Guide

To run the web interface for CodeBotler-Deploy using the default options (using OpenAI's
`gpt-4` model), run:
```shell
python3 codebotler.py
```
This will start the server on `localhost:8080`. You can then open the interface
by navigating to http://localhost:8080/ in your browser.

List of arguments:
* `--ip`: The IP address to host the server on (default is `localhost`).
* `--port`: The port to host the server on (default is `8080`).
* `--ws-port`: The port to host the websocket server on (default is `8190`).
* `--model-type`: The type of model to use. It is either `openai-chat` (default) and `openai` for [OpenAI](https://platform.openai.com),
  `palm` for [PaLM](https://developers.generativeai.google/), or `automodel`
  for
  [AutoModel](https://huggingface.co/transformers/model_doc/auto.html#automodel).
* `--model-name`: The name of the model to use. Recommended options are
  `gpt-4` for GPT-4 (default), `text-daVinci-003` for GPT-3.5, `models/text-bison-001` for PaLM, and
  `bigcode/starcoder` for AutoModel.
* `--robot`: Flag to indicate if the robot is available (default is `False`).

Instructions for deploying on real robots are included in [robot_interface/README.md](robot_interface/README.md).

## RoboEval Benchmark Quick-Start Guide

The instructions below demonstrate how to run the benchmark using the open-source [StarCoder](https://huggingface.co/bigcode/starcoder) model.

1. Run code generation for the benchmark tasks using the following command:
    ```shell
    python3 roboeval.py --generate --generate-output completions/starcoder \
        --model-type automodel --model-name "bigcode/starcoder" 
    ```
    This will generate the programs for the benchmark tasks and save them as a Python file in
    an output directory `completions/starcoder`. It assumes default values
    for temperature (0.2), top-p (0.9), and num-completions (20), to generate 20
    programs for each task --- this will suffice for pass@1 evaluation.

    If you would rather not re-run inference, we have included saved output from every model in the `completions/` directory as a zip file. You can simply run.
    ```shell
    cd completions
    unzip -d <MODEL_NAME> <MODEL_NAME>.zip
    ```
    For example, you can run:

    ```shell
    cd completions
    unzip -d gpt4 gpt4.zip
    ```
2. Evaluate the generated programs using the following command:
    ```shell
    python3 roboeval.py --evaluate --generate-output <Path-To-Program-Completion-Directory> --evaluate-output <Path-To-Evaluation-Result-File-Name>
    ```
    For example:
    ```shell
    python3 roboeval.py --evaluate --generate-output completions/gpt4/ --evaluate-output benchmark/evaluations/gpt4
    ```

    This will evaluate the generated programs from the previous step, and save
    all the evaluation results in an python file. 

    If you would rather not re-run evaluation, we have included saved evaluation output from every model in the `benchmark/evaluations` directory.

    
3. Finally, you can compute pass@1 score for every task:
    ```shell
    python3 evaluate_pass1.py --llm codellama --tasks all
    ```
    or 
     ```shell
    python3 evaluate_pass1.py --llm codellama --tasks CountSavory WeatherPoll
    ```
