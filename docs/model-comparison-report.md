# Model Comparison: Reasoning, Planning & Orchestration

**Date:** 2026-07-09
**Objective:** Compare 4 models to determine the best fit for reasoning, planning, and orchestration workloads.

---

## 1. x-ai/grok-4.5 (Grok 4.5) — SpaceXAI

| Attribute | Detail |
|---|---|
| **Type** | Proprietary |
| **Released** | July 8, 2026 |
| **AA Intelligence Index** | **54 (#8/186)** — elite tier |
| **Context Window** | **500K tokens** |
| **Pricing** | $2/MTok input · $6/MTok output |
| **Speed** | 91.3 t/s |
| **TTFT** | 16.49s (high — extensive thinking) |
| **Multimodal** | Yes — text + image input |
| **Reasoning** | Yes, with configurable reasoning effort |
| **Function Calling** | Yes — function calling + structured outputs |

**Strengths:**
- Highest intelligence score (#8 globally across all models)
- Massive 500K context window — best-in-class for long documents/planning
- Multimodal (can process images, diagrams, screenshots)
- Very capable reasoning with configurable effort levels

**Weaknesses:**
- **Proprietary** — no open weights, vendor lock-in risk
- High TTFT (16.49s) due to deep thinking — slow for latency-sensitive orchestration
- Expensive at $2/$6 per MTok
- Only available via SpaceXAI API directly (few intermediary providers)
- No parameter count disclosed

---

## 2. deepseek/deepseek-v4-flash (DeepSeek-V4-Flash) — DeepSeek

| Attribute | Detail |
|---|---|
| **Type** | Open source (MIT License) |
| **Released** | ~May 2026 |
| **Architecture** | MoE — 284B total, **13B activated** |
| **Context Window** | **1M tokens** |
| **Reasoning Modes** | Non-Think, Think High, Think Max |
| **Pricing** | Open source; served by 23+ providers at low cost |
| **Speed** | Very fast (small 13B active params) |
| **Knowledge Cutoff** | ~April 2026 |

**Key Benchmarks (Flash Max):**
| Benchmark | Score |
|---|---|
| MMLU-Pro | 86.4 |
| GPQA Diamond | 88.1 |
| LiveCodeBench | 91.6 |
| SWE-Bench Verified | 79.0% |
| Apex (Pass@1) | 33.0 |
| BrowseComp | 73.2 |
| MRCR 1M | 78.7 |

**Strengths:**
- **Open source (MIT)** — full freedom, self-host or use any provider
- **1M context window** — largest among all 4 models
- Extremely efficient: only 13B activated params → very fast + cheap
- Three reasoning modes (Non-Think, High, Max) for flexible cost/quality tradeoffs
- Top-tier SWE-Bench (79%) and coding performance
- Strong across all benchmarks relative to its tiny active parameter count
- Massive community (2.5M+ downloads/month)

**Weaknesses:**
- **Text-only** — no multimodal support
- Knowledge/long-tail facts weaker than Pro version (1.6T) due to smaller size
- Max reasoning mode can be slower than dedicated reasoning models
- FP4 quantization on expert weights may affect edge-case accuracy

---

## 3. tencent/hy3:free (Tencent Hy3) — Tencent

| Attribute | Detail |
|---|---|
| **Type** | Open source (Apache 2.0) |
| **Released** | ~May 2026 |
| **Architecture** | MoE — 295B total, **21B activated** |
| **Context Window** | 256K tokens |
| **Reasoning** | Supported: "high" effort (deep CoT) |
| **Pricing** | Open source |

**Strengths:**
- **Open source (Apache 2.0)** — commercially unrestricted
- Strong agentic capabilities — tool calling, format reliability, multi-turn tracking
- Good SWE-Bench and agentic benchmark scores
- Tencent product-tested across 50+ production products
- Halucination rate dropped from 12.5% → 5.4% in latest version
- Multi-turn intent tracking issue rate: 7.9% (improved from 17.4%)

**Weaknesses:**
- **Only 256K context** — smallest among the 4 models
- Lower benchmark scores than DeepSeek V4 Flash across most metrics
- Smaller ecosystem / community compared to DeepSeek
- Knowledge tasks weaker at 21B activated params
- Newer model with less third-party validation

---

## 4. openai/gpt-oss-120b — OpenAI

| Attribute | Detail |
|---|---|
| **Type** | Open source (Apache 2.0) |
| **Released** | August 2025 (over 11 months old) |
| **Architecture** | MoE — **117B total**, 5.1B activated |
| **AA Intelligence Index** | **24** (#27/62 open weights) |
| **Context Window** | 130K tokens |
| **Pricing** | $0.15/MTok input · $0.60/MTok output |
| **Speed** | **277.9 t/s** — fastest of the 4 |
| **TTFT** | **0.84s** — lowest latency |
| **Reasoning** | Yes |
| **Knowledge Cutoff** | May 2024 |

**Strengths:**
- Open source (Apache 2.0)
- **Blazing fast** (277.9 t/s) and low latency (0.84s TTFT)
- Very cheap ($0.15/$0.60 per MTok)
- Available through 23+ providers

**Weaknesses:**
- **Old** — released August 2025, over 11 months ago in a fast-moving field
- **Lowest intelligence** of the 4 (AA Index: 24 vs Grok 4.5's 54)
- Knowledge cutoff May 2024 — severely outdated
- Text-only input — no multimodal
- Smallest context window (130K)
- 5.1B active params means limited capacity for complex reasoning

---

## Head-to-Head Comparison

| Dimension | Grok 4.5 | DeepSeek V4 Flash | Tencent Hy3 | gpt-oss-120b |
|---|---|---|---|---|
| **Intelligence** | ⭐⭐⭐⭐⭐ #8 | ⭐⭐⭐⭐ # | ⭐⭐⭐ # | ⭐⭐ #27 |
| **Context Window** | ⭐⭐⭐⭐⭐ 500K | ⭐⭐⭐⭐⭐ **1M** | ⭐⭐ 256K | ⭐⭐ 130K |
| **Reasoning** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Speed** | ⭐⭐⭐ 91 t/s | ⭐⭐⭐⭐ fast | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ **278 t/s** |
| **Price** | ⭐⭐ $2/$6 | ⭐⭐⭐⭐⭐ **free/open** | ⭐⭐⭐⭐⭐ **free/open** | ⭐⭐⭐⭐ $0.15/$0.60 |
| **Open Source** | ❌ Proprietary | ✅ MIT | ✅ Apache 2.0 | ✅ Apache 2.0 |
| **Multimodal** | ✅ Yes | ❌ No | ❌ No | ❌ No |
| **Agentic/Orchestration** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ very strong | ⭐⭐⭐⭐ strong | ⭐⭐⭐ |
| **Ecosystem/Community** | ⭐⭐ limited | ⭐⭐⭐⭐⭐ massive | ⭐⭐ growing | ⭐⭐⭐ fading |

---

## Verdict: Best for Reasoning, Planning & Orchestration

### 🥇 1st Place: **deepseek/deepseek-v4-flash**

**Why:** Best overall balance for reasoning/planning/orchestration workloads.

- **1M context window** — unmatched for long planning documents and orchestration state
- Top-tier SWE-Bench (79%), LiveCodeBench (91.6), GPQA Diamond (88.1) — competitive with proprietary models
- **Open source (MIT)** + served by 23+ providers = no lock-in, deploy anywhere
- Three reasoning effort modes let you trade speed vs. depth per task
- Only 13B activated params means fast inference and low cost
- Massive community ensures longevity and support

### 🥈 2nd Place: **x-ai/grok-4.5**

**Why:** Highest raw intelligence, but proprietary and expensive.

- If pure accuracy matters most and cost is no object, Grok 4.5 is the strongest model
- 500K context is generous, multimodal input is a plus
- Vendor lock-in (only SpaceXAI API) and high cost limit practical orchestration use

### 🥉 3rd Place: **tencent/hy3:free**

**Why:** Solid open-source alternative, but trails DeepSeek V4 Flash.

- Good agentic capabilities and format reliability
- Smaller context (256K) and weaker benchmarks than DeepSeek V4 Flash
- Newer/less proven ecosystem

### 4th Place: **openai/gpt-oss-120b**

**Why:** Outdated. Released Aug 2025, has been surpassed by newer open models.

- Lowest intelligence, smallest context, oldest knowledge cutoff
- Only advantage is speed (277 t/s) — good for simple real-time tasks, not complex reasoning

---

## Recommendation

**For reasoning, planning, and orchestration: use `deepseek/deepseek-v4-flash`** as the primary model with:
- **Think Max** mode for complex multi-step orchestration planning
- **Think High** mode for routine reasoning tasks
- **Non-Think** mode for simple/speed-sensitive operations

Use **x-ai/grok-4.5** as a fallback when maximum intelligence is required and cost is acceptable.

Both Tencent Hy3 and gpt-oss-120b are not recommended for this use case — Hy3 trails DeepSeek on benchmarks while gpt-oss-120b is too outdated to compete.
