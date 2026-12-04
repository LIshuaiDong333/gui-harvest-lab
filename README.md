# GUI Harvest Lab

[![复算状态](https://github.com/LIshuaiDong333/gui-harvest-lab/actions/workflows/reproduce.yml/badge.svg?branch=main)](https://github.com/LIshuaiDong333/gui-harvest-lab/actions/workflows/reproduce.yml) · [引用本软件](CITATION.cff)

在同一套桌面操作规则上做两次改进。第一次修好了一批失败任务，下一轮究竟是沿用原来的改进器更好，还是让它继承上一次选规则的经验更好？

**[打开交互实验](https://lishuaidong333.github.io/gui-harvest-lab/)**　·　[看一次真实的浏览器失败](https://lishuaidong333.github.io/gui-harvest-lab/browser-exhibit/)　·　[实验协议与数据格式](docs/method.md)

[![交互实验中五个随机种子的配对结果。空心点表示原版改进器，实心点表示更新后的改进器。](docs/preview.png)](https://lishuaidong333.github.io/gui-harvest-lab/)

## 原创扩展 · 更严格的发布门槛

一个规则至少得修好多少次失败，才值得部署？从相同的第一代执行器出发，把第二轮每个提案的最低验证修复数固定为 1、4、8 或 12。四组使用同样的提案顺序、次数和验证样本。若当前提案被回滚，下一步从保留的父代重新诊断和选规则。全部分支先冻结，再对相同的留出执行逐条配对。[操作发布门槛](https://lishuaidong333.github.io/gui-harvest-lab/#promotion-floor)

门槛 1 复现原实验的更新改进器，留出成功 269/450 次。门槛 4 得到 238/450 次，其中 4 次由失败变成功，35 次由成功变失败。四个门槛是预设的小规模敏感性实验，结果适用于这套桌面模拟器。运行 `python -m harvest_lab.promotion_floor --check` 可独立重算并逐字节检查新增数据。[逐提案决策与配对计数](docs/data/promotion-floor.json)

## 从一张确认框开始

在 Chromium 里把馆藏记录移到另一个集合。原始策略选择集合、按下保存、结束。遇到确认框时，屏幕上的选择已经变了，重新打开页面却发现写入没有发生。运行器在两个搜索任务中都看到了这个现象，从一个预定义动作中选出修订方案：如果出现确认框，确认后再结束。

每条记录用三种预设运行条件重复执行，两个版本共享条件和 3 步上限。评分器重新加载页面，读取实际持久化的集合。固定版本的作者程序负责解析轨迹、计算画面变化及检验搜索集和验证集上的效用门槛。在 **9 次保留测试**中，原始策略成功 **3 次**，修订策略成功 **7 次**，余下两次都是只读记录。[浏览器证据和逐次得分](docs/browser-exhibit/frames/evidence.json) · [运行浏览器案例](browser_case/README.md)

## 同起点的第二轮

多应用状态机实验把 GUI-HARVEST 的重复执行、跨任务归纳、预测和验证实现为可审计的规则搜索。按 MetaRSI 第 5.4 节的设计，每个种子从**同一个第一代执行器**建立两个分支。原版按固定顺序选候选动作，更新版从第一轮验证结果学习提案顺序。每个分支各有两次提案、180 次诊断执行、240 次验证执行，每次最多 12 步。两个分支冻结后才生成保留测试任务。

| 执行器 | 保留任务成功次数 | 成功率 |
| --- | ---: | ---: |
| 初始规则 | 73 / 450 | 16.22% |
| 两组共享的第一代 | 138 / 450 | 30.67% |
| 原版改进器产生的第二代 | 271 / 450 | 60.22% |
| 更新改进器产生的第二代 | 269 / 450 | 59.78% |

五个预设种子中，两组在 **410** 次执行上结果相同，更新版独自成功 **19** 次，原版独自成功 **21** 次，配对差值为 **−0.44 个百分点**。这次实验里，用第一轮经验调整提案顺序没有带来整体收益。展厅可以翻到每个种子的决策记录，检查一次获益和一次退步。[配对数据](docs/data/report.json)

## 在本机复验

从仓库根目录运行。主实验使用 Python 标准库，浏览器案例使用单独列出的依赖。

```sh
python -m harvest_lab --check
python -m harvest_lab.promotion_floor --check
python -m unittest discover -s tests -v
python paper_tables/check.py
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

第一条命令重新计算整份报告并逐字节核对。最后一条命令启动展厅，在浏览器打开 `http://127.0.0.1:8000`。也可用 `python -m harvest_lab --seeds 101 202 --output replays/new-seeds.json` 在新种子上重做实验。

## 论文结果与复现范围

每次推送和拉取请求都会触发自动检查。两个 `--check` 命令逐字节核对主实验和门槛实验的 JSON。独立的 Chromium 作业重跑全部浏览器试验，核对逐次动作、持久化结果与采纳决策。不同平台的截图允许有渲染差异。[浏览器复验步骤](browser_case/README.md)

引用本仓库的代码或数据时，可使用 GitHub 的 **Cite this repository** 导出本版本的软件引用。引用原方法时，请同时注明下列对应论文。

- **GUI-HARVEST** 的论文实验使用冻结的多模态模型和 OSWorld-Verified。我们从附录 B 表 4 的搜索、验证、测试分数，按 80、80、201 个任务加权重算六个基座优化前后的 12 个全套分数。重算值和作者发表值的最大差异是 **0.007 个百分点**。这是对公开表格的独立计算。仓库中的浏览器和状态机结果来自另外两套实际运行。[原论文](https://arxiv.org/html/2610.00948v1) · [表格输入](paper_tables/appendix_b.csv) · [作者实现与原规模运行说明](https://github.com/GaryYang12345/GUI-HARVEST/tree/8e64847c1b76fcd32355b64518e269f9780840ec)
- **MetaRSI / RSI²** 在相同起点与预算下比较原始和元更新的改进器。本仓库复现这个分叉对照，用确定性动作提案器和桌面状态代替模型训练、视觉推理及论文中的四项基准。基座推理 token 成本和 OSWorld 端到端成功率均未在本实验中测量。[原论文第 5.4 节与图 11](https://arxiv.org/html/2609.06396v2) · [作者代码](https://github.com/CosmosMind-ai/RSI-Harness)
