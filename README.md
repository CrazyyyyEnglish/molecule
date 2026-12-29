<<<<<<< HEAD
# Molecule Navigator

Molecule Navigator 用于从锂电池相关论文 PDF 中整理电解液配方、组分、比例和来源证据，并将结果保存为 JSON。推荐使用 `literature_extractor.py`。该入口在本机提取 PDF 文本，再调用 OpenAI-compatible Chat Completions API。

## 快速开始

要求 Python 3.10 或更新版本。

```bash
python -m venv .venv
```

Windows PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS 或 Linux

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

复制 `.env.example` 为 `.env`，填写 API Key。默认配置指向 OpenAI Chat Completions API，使用该服务时通常只需设置 `API_KEY`。

```text
API_KEY=你的API密钥
```

使用其他 OpenAI-compatible 服务时，还要设置该服务提供的 Chat Completions 地址和模型名称。

```text
API_BASE_URL=https://你的服务地址/v1
MODEL_NAME=你的模型名称
```

**单独一个 API Key 无法适配所有厂商。** API Key 不会说明请求地址、模型名或接口格式。当前通用入口支持 OpenAI-compatible Chat Completions 和 Bearer Key 认证。使用 Anthropic Messages API、Google Gemini 原生 API 或其他不同协议时，需要对应适配器。

## 提取论文配方

提取单篇论文

```bash
python literature_extractor.py --input samples/real_papers/S000.pdf
```

批量处理 50 篇示例论文

```bash
python literature_extractor.py --input-dir samples/real_papers --output-dir outputs/extractions
```

先检查 PDF 可读性，不调用 API

```bash
python literature_extractor.py --input-dir samples/real_papers --dry-run
```

每篇论文单独输出 JSON。失败的文件会生成 `.error.json`，其他文件继续处理。输出保留组分原始比例、可选的标准化数值、引用页码和原文证据。模型结果仍需人工核对。

完整论文文本会发送到你配置的 API 服务。请确认你有权处理相应论文，并按服务商的数据处理条款使用 API。

## 示例论文

`samples/real_papers/` 包含 50 篇从本项目已有文献中挑选的完整 PDF。`manifest.csv` 列出原文件名、标题、可识别的 DOI、页数和大小。上传者已确认拥有这些文件的再分发授权。每篇论文仍受其原始版权和许可约束，仓库的 MIT License 只适用于代码。

## 离线目标配方筛选

`target_selection.py` 根据盐、浓度、溶剂组成、配比和配比类型筛选预设目标。输入 JSON 需要包含 `paper_id` 和 `formulations` 字段。

```bash
python score.py --input path/to/formulations.json --target-selection
```

指定 JSON 输出文件

```bash
python score.py --input path/to/formulations.json --target-selection --output selected_targets.json
```

## 项目结构

| 文件或目录 | 用途 |
| --- | --- |
| `literature_extractor.py` | 推荐的本地 PDF 文本提取和通用 API 调用入口 |
| `check_sample_pdfs.py` | 检查 50 篇 PDF 是否可读取，不调用 API |
| `samples/real_papers/` | 50 篇试跑论文及清单 |
| `formulation.py` | 早期火山方舟配方格式化实验代码 |
| `agent.py`、`agent_other.py`、`tools.py` | 早期 Agent 和工具调用实验代码 |
| `other_parameters.py` | 早期电池测试和性能参数模型 |
| `target_selection.py`、`score.py` | 结构化数据目标匹配与评分 |
| `fang_agent/` | 独立的 PDF 参数抽取和评分实验 |
| `utils/` | PDF、文件服务和检索工具 |

旧版 Agent 脚本仍依赖特定 SDK 和服务设置，未作为推荐入口。需要运行旧版实验时可安装 `requirements-legacy.txt`，并配置相应的旧服务凭证。

## 许可证与数据

代码以 MIT License 发布，详见 `LICENSE`。论文 PDF 仍按其各自的原始许可管理。MIT License 不授予论文、数据集或第三方模型的使用权。
=======
# molecule
用于从锂电池相关论文 PDF 中整理电解液配方、组分、比例和来源证据，并将结果保存为 JSON。
>>>>>>> 70b2da09b75f303e99f62c1a75dd7625e7029d13
