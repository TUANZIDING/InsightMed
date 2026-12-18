<p align="center">
  <img src="../docs/cover-v0.9.7.svg" width="100%" alt="InsightMed · Concept illustration of an evidence network">
</p>

<h1 align="center">InsightMed · 研见</h1>

<p align="center"><strong>Trace each claim to the passage, comparison and outcome behind it.</strong><br>从论文中的一句观察，追溯到它能支持的研究结论。</p>
<p align="center">A Codex plugin for biomedical literature review, hypothesis testing and research planning.</p>
<p align="center"><a href="../README.md">简体中文</a> · <a href="English-v0.9.7.md">English</a></p>

<p align="center">
  <a href="../plugins/insightmed/.codex-plugin/plugin.json"><img src="https://img.shields.io/badge/version-0.9.7-096a62" alt="v0.9.7"></a>
  <a href="../测试记录v0.9.7.md"><img src="https://img.shields.io/badge/local%20tests-passed-19754b" alt="Local tests passed"></a>
</p>
<p align="center"><code>Evidence snapshots</code> · <code>Claim review</code> · <code>Dual track</code> · <code>Evidence gaps</code></p>
<p align="center"><a href="#use">Use cases</a> · <a href="#examples">Examples</a> · <a href="#start">Quick start</a> · <a href="#workflow">Workflow</a> · <a href="#status">Scope</a> · <a href="#community">Community</a></p>

<a id="use"></a>

## Use cases

A paper reports higher cell survival. Does that establish recovery of tissue function? InsightMed separates the endpoints, asks for the source passage and flags the missing comparison.

| Task | What you get |
| --- | --- |
| Read one paper | Observations, source anchors, experimental units and unresolved details |
| Review a hypothesis | Supporting, opposing and indirect evidence for each claim |
| Compare directions | Keep the original comparison visible alongside alternatives and decision criteria |

<a id="examples"></a>

## Examples

These results come from synthetic fixtures. They illustrate software behavior only.

| [Goal screening](../plugins/insightmed/references/目标示例v0.9.7.json) | [Hypothesis graph](../plugins/insightmed/references/模拟网络v0.9.7.json) |
| :--- | :--- |
| **BLOCKED** · The target requires A versus B. The supplied claims compare A with a shared baseline. | **C1** · Two reports share one sample group. Another group points in the opposite direction. Both sides are retained. |
| Alternative questions stay visible while the original one remains open. | The root claim H still lacks direct evidence. |

<a id="start"></a>

## Quick start

**Try it in Codex**

Download the repository or clone it, then open the folder in Codex.

```sh
git clone https://github.com/TUANZIDING/InsightMed.git
cd InsightMed
```

> Read `plugins/insightmed/skills/insightmed/SKILL.md`. Use local mode to review my abstract. Separate observations, inferences and hypotheses. Wait for my input and do not search the web.

This invokes the instructions by path. A [marketplace.json](../.agents/plugins/marketplace.json) catalog is included for compatible hosts. Installation and automatic routing have not been verified.

**Run the offline demo**

Run from the repository root with Python 3.13. The demo uses the standard library.

```sh
cd plugins/insightmed
python3 -B scripts/证据链v0.9.7.py freeze < references/模拟观察v0.9.7.json
PIN=$(python3 -c 'import json,sys;print(json.load(sys.stdin)["receipt"])' < references/模拟回执v0.9.7.json)
python3 -B scripts/证据链v0.9.7.py screen "$PIN" < references/目标示例v0.9.7.json
python3 -B scripts/证据链v0.9.7.py graph "$PIN" < references/模拟网络v0.9.7.json
cd ../..
```

Keep the original receipt separately for real work. Exit code 0 means the check ran. Read goal.status and warnings before using the result.

<a id="workflow"></a>

## Workflow

**Extract → Freeze → Decompose → Screen → Map → Review**

| Mode | How scope is handled |
| --- | --- |
| `locked` | Graph validation fails when the required comparison is absent. |
| `dual` | Keep the primary question and exploratory branches separate. Flag missing goals. |
| `free` | Explore when no comparison has been specified. |

<a id="status"></a>

## Scope

- **Tested locally** · Snapshot integrity, shared groups, withdrawals, interval checks and scope constraints.
- **Human review** · Source authenticity, terminology in context, cohort independence and causal conclusions.
- **Privacy** · The scripts make no network requests. Host data policies apply. Local mode does not guarantee on-device inference. Do not submit patient information.

<details>
<summary>Configuration and regression tests</summary>

Run from the repository root. Metadata tests also require Ruby with YAML. Skill instructions and some outputs are in Chinese.

```sh
python3 -B tests/回归测试v0.9.7.py
python3 -B tests/证据链测试v0.9.7.py
python3 -B tests/医学判读测试v0.9.7.py
```

</details>

<a id="community"></a>

## Community

Share reproducible synthetic cases with expected and observed output. Keep private research material out of submissions.

[Issues](https://github.com/TUANZIDING/InsightMed/issues) · [Skills](../plugins/insightmed/skills/insightmed/SKILL.md) · [Guide (Chinese)](../研见使用说明v0.9.7.md) · [Medical rules (Chinese)](../plugins/insightmed/references/医学判读规范v0.9.7.md) · [Test log](../测试记录v0.9.7.md)

Design references · [InsightPro](https://github.com/Einsia/InsightPro) · [CiteFact](https://github.com/hearthresearch/citefact) · [INDRA](https://github.com/gyorilab/indra) · [Evidence Inference](https://github.com/jayded/evidence-inference)

Tests use a reformatted subset of SciFact development labels by Wadden et al., with missing evidence encoded as NEI. See [SciFact](https://github.com/allenai/scifact/blob/master/LICENSE.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

<p align="center">Maintainer · <a href="https://github.com/TUANZIDING">TUANZIDING</a><br>Original SVG concept art. No license has been assigned to the project code.</p>
