<p align="center">
  <img src="images/CEC-QA-Bench.svg" width="49%" alt="CEC-QA Bench" align="middle">
  &emsp;&emsp;
  <img src="images/Zhejiang-University.svg" width="24%" alt="Zhejiang University" align="middle">
</p>

<h1 align="center">Chinese Engineering Code <br>Question Answering Benchmark</h1>

<p align="center">
  <strong>English</strong> · <a href="README_zh.md">简体中文</a>
</p>

<p align="center">
  <img src="images/benchmark-badges-en.svg" width="414" alt="14,885 Chinese queries · 10 standards · Single-positive clause judgments">
</p>

<p align="center">
  <a href="#quickstart">Quick start</a> ·
  <a href="#data">Data</a> ·
  <a href="#standards">Standards</a> ·
  <a href="#metrics">Metrics</a> ·
  <a href="#results">Results</a> ·
  <a href="#citation">Citation</a>
</p>

**CEC-QA Bench** evaluates how well retrieval systems locate specific clauses in Chinese engineering codes and standards. It contains **14,885 Chinese queries** drawn from [10 standards](#standards) covering structural design, assessment, strengthening, and inspection. Two domain experts verified the standard and clause ID for each query.

Engineering terms recur across chapters, and clauses often refer to one another. A system may retrieve the right standard and still miss the clause needed to answer the question. CEC-QA Bench uses [five metrics](#metrics) to measure **clause retrieval** and **source-standard agreement**. They capture whether the target clause appears in the top $K$ results, how early it appears, and how many results come from the same standard.

Use CEC-QA Bench to compare chunking, retrieval, and reranking methods in a retrieval-augmented generation (RAG) pipeline. The evaluator scores **ranked results** directly, so you can run it without generating answers.

<a name="quickstart"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Quick start

If you have a ranked run in `run.trec`, run the following command from the repository root. The [evaluation script](evaluation/evaluate.py) uses only the Python standard library. It scores every query in [`data/qrels.tsv`](data/qrels.tsv) and prints the results as JSON.

```bash
python evaluation/evaluate.py --qrels data/qrels.tsv --run run.trec --k 1 3 5 10
```

The `--k` option sets the evaluation cutoffs. The defaults are `1 3 5 10`.

### 1. Prepare a ranked run

Build your index from the [listed editions of the standards](#standards), preserving the full clause IDs. Retrieve candidates for each Chinese query in [`data/queries.jsonl`](data/queries.jsonl). Save the rankings in a six-column TREC run file.

Each row contains the query ID, the literal `Q0`, the retrieved unit ID, the rank, the retrieval score, and the run name. These two rows illustrate a ranking for the first query.

```text
CECQA-base-00001 Q0 GB50010-2010::3.5.3 1 0.92 demo
CECQA-base-00001 Q0 GB50010-2010::3.5.4 2 0.87 demo
```

Use one run name per file and only query IDs listed in `qrels.tsv`. The evaluator sorts by **rank** (column 4). Ranks start at 1, and different units cannot share a rank for the same query. If a unit appears more than once, the evaluator keeps its highest-ranked occurrence and renumbers the remaining results consecutively.

### 2. Map text chunks to clauses (optional)

For clause retrieval, put the full clause ID in column 3. **For chunk retrieval**, put the chunk ID in column 3 and append `--mapping mapping.tsv` to the command.

Build `mapping.tsv` from the source clause IDs recorded during chunking. Each line contains a chunk ID and a source clause ID separated by a tab. Omit the header. Repeat the chunk ID when a chunk overlaps multiple clauses.

```text
chunk-001	GB50010-2010::3.5.3
chunk-001	GB50010-2010::3.5.4
```

The [mapping module](evaluation/mapping.py) assigns `chunk-001` a single rank even though it covers two clauses. Each evaluated chunk must map to at least one clause, and all its clauses must come from one standard. The evaluator reports an error if either condition fails.

<a name="data"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Data format

<table align="center">
  <thead>
    <tr><th>File</th><th>Contents</th><th>Use</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><a href="data/queries.jsonl"><code>data/queries.jsonl</code></a></td>
      <td>One JSON object per line with <code>query_id</code> and <code>question</code>.</td>
      <td>Retrieval input</td>
    </tr>
    <tr>
      <td><a href="data/qrels.tsv"><code>data/qrels.tsv</code></a></td>
      <td>One relevance judgment per query, with four tab-separated fields and no header.</td>
      <td>Evaluation</td>
    </tr>
    <tr>
      <td><a href="data/cec-qa-bench.json"><code>data/cec-qa-bench.json</code></a></td>
      <td>A JSON array of records with <code>query_id</code>, <code>question</code>, <code>qrels</code>, and <code>evidence_path</code>.</td>
      <td>Inspect annotations and trace each clause to its section and standard</td>
    </tr>
  </tbody>
</table>

All three files use UTF-8 and share the same `query_id` values. **Use only the question text for retrieval.** The full JSON file contains gold labels. Reserve `qrels.tsv` for evaluation.

### 1. Example record

**Query** · `queries.jsonl`

```json
{"query_id":"CECQA-base-00001","question":"第三类环境中的混凝土结构及构件应采取哪些耐久性技术措施？"}
```

The question asks which measures should be taken to ensure the durability of concrete structures and their components in Class III environments. Use the original Chinese text for retrieval.

**Relevance judgment** · `qrels.tsv`

```text
CECQA-base-00001	0	GB50010-2010::3.5.4	1
```

The fields are the query ID, the literal `0`, the gold clause ID, and the relevance label `1`. In the clause ID, `::` separates the standard ID from the clause number. This example points to Clause 3.5.4 of GB 50010-2010, *Code for Design of Concrete Structures*.

The evaluator requires an **exact match on the full clause ID**. Column 3 of `qrels.tsv` preserves `qrels[0]` from the full JSON record, including slashes in standard IDs, appendix letters, and suffixes. For example, `GB50010-2010::3.5.4` identifies the clause itself. Adding the `#2` suffix gives `GB50010-2010::3.5.4#2`, which identifies the **commentary** on that clause. Reconstructing an ID from the clause number in `evidence_path` loses the suffix.

### 2. Dataset construction and lexical overlap

The research team extracted text from each page of the standards, generated candidate questions, and identified the supporting clauses. After manual deduplication, two members of a five-person expert panel reviewed each question, its supporting clause, the reference answer, and the evidence path. Both reviewers had to approve the record for inclusion. The evaluation uses **all 14,885 queries**.

The table summarizes lexical overlap between each query and its gold root clause. For each query, we measure the fraction of its distinct tokens that also occur in the clause. We use the BM25 tokenizer for the first measure and Chinese character bigrams for the second. Each bigram consists of two adjacent characters within a continuous span of Chinese text.

<p align="center">
  <img src="images/tables/table-b2.svg" width="700" alt="Query-token coverage averaged 71.46% and Chinese character-bigram coverage averaged 51.67% across 14,885 queries.">
</p>

<a name="standards"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Source standards

The **Core-10** corpus comprises 10 Chinese engineering codes and standards, with 127 main-text chapters and 94 commentary chapters. The figures in parentheses count commentary chapters. Character counts exclude whitespace.

<p align="center">
  <img src="images/tables/table-b1.svg" width="900" alt="Core-10 standards, editions, chapter counts, and character counts. The corpus contains 2,056,395 non-whitespace Unicode characters.">
</p>

The repository provides clause locations and annotations. Obtain the full texts separately and use the editions listed above to align your index with the gold clause IDs.

<a name="metrics"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Evaluation protocol and metrics

CEC-QA Bench follows a **single-positive protocol**. Each query has exactly one verified **gold root clause**. If an answer depends on a chain of cross-references, the root is the clause where the chain starts. Supporting clauses and reference answers do not contribute to the retrieval score. A chunk counts as a hit if any of its source clause IDs exactly matches the gold ID.

All five metrics weight queries equally. Let $Q$ denote the evaluation queries, $g_q$ the gold root clause for query $q$, and $L_q^K=(d_{q,1},\ldots,d_{q,K})$ the top $K$ results after deduplication. Let $r_q$ be the rank of the first hit, or $+\infty$ if there is none. The indicator $\mathbf{1}[\cdot]$ equals 1 when its condition holds and 0 otherwise.

### 1. Clause retrieval

**Recall@K** is the fraction of queries with at least one hit in the top $K$.

$$
\operatorname{Recall}@K =
\frac{1}{|Q|}\sum_{q\in Q}\mathbf{1}[g_q\in L_q^K]
$$

**MRR@K** averages the reciprocal rank of the first hit. A query with no hit in the top $K$ contributes zero.

$$
\operatorname{MRR}@K =
\frac{1}{|Q|}\sum_{q\in Q}\frac{\mathbf{1}[r_q\leq K]}{r_q}
$$

**nDCG@K** discounts the first hit by its rank. With one positive per query, the ideal gain is 1.

$$
\operatorname{nDCG}@K =
\frac{1}{|Q|}\sum_{q\in Q}
\begin{cases}
\frac{1}{\log_2(r_q+1)}, & g_q\in L_q^K, \\
0, & g_q\notin L_q^K.
\end{cases}
$$

### 2. Source-standard agreement

**CtxPrec@K** measures the fraction of the top $K$ positions occupied by results from the same standard as the gold root clause. Let $s(d)$ denote the source standard of unit $d$ and $S^{\mathrm{eval}}(q)=\{s(g_q)\}$. A different clause from that same standard also counts toward this metric.

$$
\operatorname{CtxPrec}@K =
\frac{1}{|Q|}\sum_{q\in Q}\frac{1}{K}
\sum_{i=1}^{K}\mathbf{1}[s(d_{q,i})\in S^{\mathrm{eval}}(q)]
$$

**Noise@K** is the complement of CtxPrec@K. Lower values indicate better source-standard agreement.

$$
\operatorname{Noise}@K = 1-\operatorname{CtxPrec}@K
$$

For **short rankings**, the denominator stays fixed at $K$ even when fewer than $K$ distinct units are available. Empty positions contribute no source matches. A query missing from the run still counts in the average, with zero for the first four metrics and 1 for Noise@K.

<a name="results"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Benchmark results

### 1. Clause retrieval

The table reports results for all six methods on 14,885 queries at $K \in \{1,3,5,10\}$. Higher Recall, MRR, and nDCG are better. Lower Noise is better.

<p align="center">
  <img src="images/tables/table-c3.svg" width="640" alt="Results for six retrieval methods at ranks 1, 3, 5, and 10. AECCode-RAG achieves Recall@3 of 0.7621, MRR@3 of 0.6930, nDCG@3 of 0.7108, and Noise@3 of 0.1743.">
</p>

At $K=3$, AECCode-RAG achieved **76.21% recall**, **5.38 percentage points** above RAPTOR’s 70.83%.

### 2. Manual review of top-1 misses

For each method, the team randomly sampled 100 queries whose first result missed the gold root clause. Reviewers assessed whether the top result could support the answer on its own, provided only auxiliary evidence, or was invalid or inapplicable. Only the first category counted as a valid alternative. The last column gives the **95% Wilson confidence interval** for the proportion of valid alternatives.

<p align="center">
  <img src="images/tables/table-c4.svg" width="890" alt="Review of 100 top-1 misses per method. Valid alternatives accounted for 14% for Hybrid + CE, 21% for HyDE, 16% for RAPTOR, 17% for GraphRAG, 5% for BookRAG, and 17% for AECCode-RAG.">
</p>

Across the six methods, **5% to 21%** of the reviewed misses were valid alternatives. The audit left the gold labels and retrieval scores unchanged.

<a name="citation"></a>

## <img src="images/CEC-QA-Bench-icon.svg" width="26" alt="" align="absmiddle"> Citation

We will add a link to the paper and a BibTeX entry here once the paper is published.
