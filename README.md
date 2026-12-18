<p align="center">
  <img src="docs/cover-v0.9.7.svg" width="100%" alt="InsightMed · 证据网络概念封面">
</p>

<h1 align="center">研见 · InsightMed</h1>

<p align="center"><strong>从论文中的一句观察，追溯到它能支持的研究结论。</strong><br>Trace each claim to the passage, comparison and outcome behind it.</p>
<p align="center">面向医学研究者的 Codex 插件，支持文献精读、假设审查和课题比较。</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="docs/English-v0.9.7.md">English</a></p>

<p align="center">
  <a href="plugins/insightmed/.codex-plugin/plugin.json"><img src="https://img.shields.io/badge/version-0.9.7-096a62" alt="v0.9.7"></a>
  <a href="测试记录v0.9.7.md"><img src="https://img.shields.io/badge/local%20tests-passed-19754b" alt="Local tests passed"></a>
</p>
<p align="center"><code>证据冻结</code> · <code>主张复核</code> · <code>双轨探索</code> · <code>缺口分析</code></p>
<p align="center"><a href="#use">适用场景</a> · <a href="#examples">示例结果</a> · <a href="#start">快速开始</a> · <a href="#workflow">工作流程</a> · <a href="#status">能力边界</a> · <a href="#community">共创与文档</a></p>

<a id="use"></a>

## 适用场景

论文报告了细胞存活率提高，能否据此写成组织功能恢复？研见把两种终点拆开，要求标出原文位置，并提示还缺哪一项直接比较。

| 研究任务 | 可交付内容 |
| --- | --- |
| 阅读一篇论文 | 观察、引文位置、研究单位和无法确定的条件 |
| 审查一个假设 | 按主张列出支持、相反结果、间接证据与缺口 |
| 比较多个选题 | 保留原始问题，另列探索分支与改变排序的条件 |

<a id="examples"></a>

## 示例结果

以下来自仓库内的合成样例，仅演示软件行为。

| [目标覆盖检查](plugins/insightmed/references/目标示例v0.9.7.json) | [假设证据网络](plugins/insightmed/references/模拟网络v0.9.7.json) |
| :--- | :--- |
| **BLOCKED** · 目标要求比较处理甲和处理乙。输入只比较了处理甲和共同基线。 | **C1** · 两份报告共享一组样本，另一组方向相反。程序保留冲突。 |
| 可以继续探索，原问题仍未覆盖。 | 根主张 H 仍缺直接证据。 |

<a id="start"></a>

## 快速开始

**在 Codex 中试用**

下载仓库或运行以下命令，再用 Codex 打开项目目录。

```sh
git clone https://github.com/TUANZIDING/InsightMed.git
cd InsightMed
```

> 请读取 `plugins/insightmed/skills/insightmed/SKILL.md`，用 local 模式审查我提供的摘要。请区分原始观察、推断与待验证假设。没有材料时先等待，不联网。

这是手动读取技能的入口。另附 [marketplace.json](.agents/plugins/marketplace.json) 供支持项目级插件目录的宿主使用。安装和路由尚未实测。

**离线运行样例**

从仓库根目录执行。建议使用 Python 3.13，只需标准库。

```sh
cd plugins/insightmed
python3 -B scripts/证据链v0.9.7.py freeze < references/模拟观察v0.9.7.json
PIN=$(python3 -c 'import json,sys;print(json.load(sys.stdin)["receipt"])' < references/模拟回执v0.9.7.json)
python3 -B scripts/证据链v0.9.7.py screen "$PIN" < references/目标示例v0.9.7.json
python3 -B scripts/证据链v0.9.7.py graph "$PIN" < references/模拟网络v0.9.7.json
cd ../..
```

真实项目请单独保留首次冻结回执。程序返回 0 只表示检查完成，还要查看 goal.status 和 warnings。

<a id="workflow"></a>

## 工作流程

**原文观察 → 冻结回执 → 原子主张 → 目标检查 → 证据关系图 → 作者复核**

| 模式 | 如何处理研究目标 |
| --- | --- |
| `locked` | 缺少指定比较时拒绝通过图核验。 |
| `dual` | 并列展示主线与探索路线，单独标记未覆盖目标。 |
| `free` | 适用于尚未指定比较关系的开放探索。 |

<a id="status"></a>

## 能力边界

- **已验证** · 冻结回执、重复组、状态撤回、区间判读和目标约束。
- **仍需人审** · 原文真实性、同义词语境、样本独立性和因果解释。
- **隐私** · 本地脚本不发网络请求。Codex 宿主有自己的数据处理规则，local 模式不保证模型推理在本机。请勿提交患者信息。

<details>
<summary>技术配置与测试命令</summary>

在仓库根目录运行。技能元数据检查另需 Ruby YAML。技能说明与部分输出为中文。

```sh
python3 -B tests/回归测试v0.9.7.py
python3 -B tests/证据链测试v0.9.7.py
python3 -B tests/医学判读测试v0.9.7.py
```

</details>

<a id="community"></a>

## 共创与文档

欢迎提交可复现的合成反例，附预期判断和实际输出。请勿上传私人研究资料。

[Issues](https://github.com/TUANZIDING/InsightMed/issues) · [Skills](plugins/insightmed/skills/insightmed/SKILL.md) · [使用说明](研见使用说明v0.9.7.md) · [医学判读](plugins/insightmed/references/医学判读规范v0.9.7.md) · [核验记录](测试记录v0.9.7.md)

方法参考 · [InsightPro](https://github.com/Einsia/InsightPro) · [CiteFact](https://github.com/hearthresearch/citefact) · [INDRA](https://github.com/gyorilab/indra) · [Evidence Inference](https://github.com/jayded/evidence-inference)

测试使用 Wadden 等人的 SciFact 开发集部分标签，经过重排和 NEI 编码。原始许可见 [SciFact](https://github.com/allenai/scifact/blob/master/LICENSE.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

<p align="center">维护者 · <a href="https://github.com/TUANZIDING">TUANZIDING</a><br>封面为本项目原创 SVG 概念图。项目代码暂未指定许可。</p>
