<p align="center">
  <img src="images/CEC-QA-Bench.svg" width="49%" alt="CEC-QA Bench" align="middle">
  &emsp;&emsp;
  <img src="images/Zhejiang-University.svg" width="24%" alt="浙江大学" align="middle">
</p>

<h1 align="center">中文工程规范问答基准</h1>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p align="center">
  <img src="images/benchmark-badges.svg" width="396" alt="14,885 道中文问题 · 10 部工程规范 · 条款级单正例标注">
</p>

<p align="center">
  <a href="#quickstart">快速评测</a> ·
  <a href="#data">数据</a> ·
  <a href="#standards">规范</a> ·
  <a href="#metrics">指标</a> ·
  <a href="#results">结果</a> ·
  <a href="#citation">引用</a>
</p>

**CEC-QA Bench**（Chinese Engineering Code Question Answering Benchmark）是面向中文工程规范的**条款级检索基准**。它收录了基于 [10 部工程规范](#standards)编制的 **14,885 道中文问题**，覆盖结构设计、鉴定、加固和检测等场景。每道题均标注了对应的规范编号和条款号，并由两名专业人员复核。

同一工程术语可能出现在多个章节，相关条款之间也常相互引用。检索系统即使找对了规范，也可能错过回答问题所需的条款。CEC-QA Bench 通过[五项指标](#metrics)评估**条款定位**和**来源规范一致性**，既考察目标条款是否命中、首次命中时排在第几位，也统计前 $K$ 项中有多少来自目标规范。研究者可以用同一套问题和标注比较文本切分、检索与重排序方法，单独评估检索增强生成（RAG）系统的检索环节，无需调用大语言模型生成答案。

<a name="quickstart"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 快速评测

已有检索排名文件 `run.trec` 时，在仓库根目录运行以下命令。[`evaluation/evaluate.py`](evaluation/evaluate.py) 仅依赖 Python 标准库，按 [`data/qrels.tsv`](data/qrels.tsv) 中的全部问题计算指标，并将结果以 JSON 格式输出到终端。

```bash
python evaluation/evaluate.py --qrels data/qrels.tsv --run run.trec --k 1 3 5 10
```

`--k` 指定评测深度，默认值为 `1 3 5 10`。

### 1. 准备检索排名

按[规范清单](#standards)准备对应版本的规范文本，建立索引时保留完整条款 ID。读取 [`data/queries.jsonl`](data/queries.jsonl) 中的中文问题，逐题检索，并将排名保存为 TREC 六列格式的 `run.trec` 文件。

六列依次为问题 ID、固定值 `Q0`、检索单元 ID、名次、检索得分和系统名称。以下两行是第一题的示例排名。

```text
CECQA-base-00001 Q0 GB50010-2010::3.5.3 1 0.92 demo
CECQA-base-00001 Q0 GB50010-2010::3.5.4 2 0.87 demo
```

每个排名文件只包含一个系统的结果，问题 ID 必须出现在 `qrels.tsv` 中。脚本按第 4 列的名次升序排列。名次从 1 开始，同一题的不同检索单元不能并列。若同一单元重复出现，脚本只保留排名最高的一次，去重后从 1 起连续编号。

### 2. 映射文本块（可选）

直接检索条款时，第 3 列填写完整条款 ID。**按文本块检索时**，第 3 列填写文本块 ID，并在评测命令末尾加上 `--mapping mapping.tsv`。

根据切分时保留的源条款 ID 生成 `mapping.tsv`。文件无表头，每行用制表符分隔文本块 ID 和一个源条款 ID。同一文本块覆盖多个条款时，每个条款各占一行。

```text
chunk-001	GB50010-2010::3.5.3
chunk-001	GB50010-2010::3.5.4
```

[`evaluation/mapping.py`](evaluation/mapping.py) 将上例中的 `chunk-001` 视为一个检索单元，只占一个名次。若参评文本块缺少映射，或映射到多部规范，脚本会报错。

<a name="data"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 数据格式

| 文件 | 内容 | 用途 |
| --- | --- | --- |
| [`data/queries.jsonl`](data/queries.jsonl) | 每行一个 JSON 对象，仅含 `query_id` 和 `question` | 作为检索输入 |
| [`data/qrels.tsv`](data/qrels.tsv) | 每题一行，四列以制表符分隔，无表头 | 评估条款定位和来源规范一致性 |
| [`data/cec-qa-bench.json`](data/cec-qa-bench.json) | JSON 数组，保留 `query_id`、`question`、`qrels` 和 `evidence_path` | 核对原始标注及规范、章节、条款路径 |

三个文件均采用 UTF-8 编码，按 `query_id` 一一对应。**检索时只使用题面**。完整 JSON 含金标准标注，`qrels.tsv` 仅供评测使用。

### 1. 单条样例

**问题记录** · `queries.jsonl`

```json
{"query_id":"CECQA-base-00001","question":"第三类环境中的混凝土结构及构件应采取哪些耐久性技术措施？"}
```

**相关性标注** · `qrels.tsv`

```text
CECQA-base-00001	0	GB50010-2010::3.5.4	1
```

四列依次为问题 ID、固定值 `0`、金标准条款 ID 和相关性标记 `1`。条款 ID 以 `::` 分隔规范编号与条款号。上例指向《混凝土结构设计规范》GB 50010-2010 第 3.5.4 条。

评测按**完整条款 ID** 精确匹配。`qrels.tsv` 的第三列原样保留完整 JSON 中的 `qrels[0]`，包括规范编号中的斜杠、附录字母和后缀。例如，`GB50010-2010::3.5.4` 指条款正文，带 `#2` 后缀的 `GB50010-2010::3.5.4#2` 指对应的**条文说明**。仅用 `evidence_path` 中的条款号重建 ID 会丢失后缀。

### 2. 数据构建与词汇重叠

研究团队根据按页提取的规范文本生成候选问题，并定位支撑条款。人工去重后，每道题由五人专业小组中的两名成员复核。两人均确认问题、支撑条款、参考答案和证据路径相互一致后，该题才会收录。全部 **14,885 道问题**均用于正式评测。

下表汇总了问题与金标准根条款的词汇重叠程度。两项指标分别以 BM25 分词得到的词元和连续汉字中的相邻字对为单位。对每道题，先将问题中的词元或字对去重，再计算其中出现在根条款中的比例。

| 覆盖率指标 | 平均值 | 中位数 | 第 25 百分位数 | 第 75 百分位数 |
| --- | ---: | ---: | ---: | ---: |
| 问题词元覆盖率（BM25 分词） | 71.46% | 76.00% | 61.54% | 85.19% |
| 汉字二元组覆盖率 | 51.67% | 54.55% | 35.29% | 69.57% |

<a name="standards"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 规范来源

Core-10 语料包含以下 10 部工程规范，共 127 章正文和 94 章条文说明。字符数按非空白 Unicode 字符统计。

| 规范名称 | 规范编号 | 章节数（+条文说明） | 字符数 |
| --- | --- | ---: | ---: |
| 砌体结构设计规范 | GB 50003-2011 | 10（+10） | 178,667 |
| 混凝土结构设计规范 | GB 50010-2010 | 11（+11） | 397,310 |
| 钢结构设计标准 | GB 50017-2017 | 18（+18） | 542,202 |
| 建筑抗震鉴定标准 | GB 50023-2009 | 11（+9） | 184,105 |
| 工业建筑可靠性鉴定标准 | GB 50144-2019 | 10（+10） | 118,510 |
| 民用建筑可靠性鉴定标准 | GB 50292-2015 | 12（+12） | 153,132 |
| 混凝土结构加固设计规范 | GB 50367-2013 | 17（+17） | 198,647 |
| 建筑结构加固工程施工质量验收规范 | GB 50550-2010 | 22 | 136,743 |
| 建筑结构检测技术标准 | GB/T 50344-2019 | 9 | 120,537 |
| 危险房屋鉴定标准 | JGJ 125-2016 | 7（+7） | 26,542 |
| **合计（10 部）** | | **127（+94）** | **2,056,395** |

仓库提供条款定位信息，不含规范全文。构建检索语料时，请按表中所列编号和版本准备文本。

<a name="metrics"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 评测协议与指标

CEC-QA Bench 采用**单正例协议**。每道题只指定一个经人工核实的**金标准根条款**。如果答案涉及多个相互引用的条款，则以引用链的起点为根条款。辅助条款和参考答案均不参与检索计分。一个文本块可对应多个源条款，只要其中任一条款的完整 ID 与根条款 ID 一致，该文本块即命中。

五项指标对所有问题等权平均。设 $Q$ 为评测问题集合，$g_q$ 为问题 $q$ 的根条款，$L_q^K=(d_{q,1},\ldots,d_{q,K})$ 为去重后的前 $K$ 个检索结果。$r_q$ 表示首次命中根条款的名次，未命中时取 $+\infty$。$\mathbf{1}[\cdot]$ 为指示函数。

### 1. 条款定位

**Recall@K** 衡量前 $K$ 项中至少一次命中根条款的问题占比。

$$
\operatorname{Recall}@K =
\frac{1}{|Q|}\sum_{q\in Q}\mathbf{1}[g_q\in L_q^K]
$$

**MRR@K** 对首次命中名次的倒数取平均。前 $K$ 项未命中时，该题得分为 0。

$$
\operatorname{MRR}@K =
\frac{1}{|Q|}\sum_{q\in Q}\frac{\mathbf{1}[r_q\leq K]}{r_q}
$$

**nDCG@K** 在单正例条件下，按首次命中名次计算对数折损后的得分。

$$
\operatorname{nDCG}@K =
\frac{1}{|Q|}\sum_{q\in Q}
\begin{cases}
\frac{1}{\log_2(r_q+1)}, & g_q\in L_q^K, \\
0, & g_q\notin L_q^K.
\end{cases}
$$

### 2. 来源规范一致性

**CtxPrec@K** 衡量前 $K$ 项中与根条款来自同一部规范的结果占比。设 $s(d)$ 为检索单元 $d$ 的来源规范，$S^{\mathrm{eval}}(q)=\{s(g_q)\}$。同一规范中的其他条款也计入该指标。

$$
\operatorname{CtxPrec}@K =
\frac{1}{|Q|}\sum_{q\in Q}\frac{1}{K}
\sum_{i=1}^{K}\mathbf{1}[s(d_{q,i})\in S^{\mathrm{eval}}(q)]
$$

**Noise@K** 是来源规范一致率的补数，数值越低越好。

$$
\operatorname{Noise}@K = 1-\operatorname{CtxPrec}@K
$$

**结果不足时**，脚本仍以 $K$ 为分母，空缺位置不计为同源命中。排名文件中缺失的问题仍参与平均。该题前四项指标均为 0，Noise@K 为 1。

<a name="results"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 基线结果

### 1. 条款检索

下表汇总了六种方法在全部 14,885 道题上的检索表现（$K=3$）。粗体标出各列最优值，↑ 表示越高越好，↓ 表示越低越好。

| 检索方法 | Recall@3 ↑ | MRR@3 ↑ | nDCG@3 ↑ | Noise@3 ↓ |
| --- | ---: | ---: | ---: | ---: |
| 混合检索 + 交叉编码器重排序 | 0.6586 | 0.5645 | 0.5887 | 0.1931 |
| HyDE | 0.5961 | 0.4937 | 0.5201 | 0.2162 |
| RAPTOR | 0.7083 | 0.6406 | 0.6580 | 0.2368 |
| GraphRAG | 0.6163 | 0.5270 | 0.5500 | 0.2321 |
| BookRAG | 0.6131 | 0.5588 | 0.5728 | 0.2262 |
| **AECCode-RAG** | **0.7621** | **0.6930** | **0.7108** | **0.1743** |

AECCode-RAG 的 Recall@3 为 **76.21%**，比 RAPTOR 的 70.83% 高 **5.38 个百分点**。

### 2. 首位未命中样本的人工复核

研究团队针对每种方法，从首位结果未命中金标准根条款的问题中随机抽取 100 道进行人工复核。复核人员将首位结果分为三类，分别是可独立支撑答案的有效替代证据、仅能提供辅助信息的证据，以及无效或不适用的证据。最后一列给出**有效替代证据占比**的 95% Wilson 置信区间。

| 检索方法 | 复核数 | 有效替代 | 仅作辅助 | 无效或不适用 | 95% 置信区间 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 混合检索 + 交叉编码器重排序 | 100 | 14 | 60 | 26 | 8.5%–22.1% |
| HyDE | 100 | 21 | 47 | 32 | 14.2%–30.0% |
| RAPTOR | 100 | 16 | 48 | 36 | 10.1%–24.4% |
| GraphRAG | 100 | 17 | 48 | 35 | 10.9%–25.5% |
| BookRAG | 100 | 5 | 51 | 44 | 2.2%–11.2% |
| AECCode-RAG | 100 | 17 | 63 | 20 | 10.9%–25.5% |

在六种方法各自的复核样本中，有效替代证据占比为 **5% 至 21%**。这些结果仍按首位未命中计分，复核不改变原有标注。

<a name="citation"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> 引用

论文发表后，我们将在此补充论文链接和 BibTeX 引用信息。
