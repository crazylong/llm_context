# llm_context

《大模型提示词与上下文治理》系列配套代码。

CSDN 专栏：[大模型提示词与上下文治理](https://mp.csdn.net/mp_blog/manage/column/columnManage/13228399)  
阅读页：[https://blog.csdn.net/u012470019/category_13228399.html](https://blog.csdn.net/u012470019/category_13228399.html)

## 专栏简介

从一次请求的 token 解剖到长任务的上下文治理，系统讲清 Prompt 设计、材料准入、预算装配、记忆压缩、前缀缓存、注入防护与评测优化，并用可运行代码把机制、边界和对照结论落到工程实践。

## 目录

| 篇 | 代码目录 | 内容 |
|---|---|---|
| 01 | `c01_window/` | 上下文窗口与 token 解剖 |
| 02 | `c02_prompt/` | 提示词三层与约束强度 |
| 03 | `c03_supply/` | 检索材料进窗口前的准入 |
| 04 | `c04_budget/` | 上下文预算与装配 |
| 05 | `c05_loop/` | 工具循环与停止条件 |
| 06 | `c06_memory/` | 历史压缩与外部记忆 |
| 07 | `c07_quality/` | 上下文质量与冲突裁决 |
| 08 | `c08_cache/` | 前缀缓存与成本 |
| 09 | `c09_injection/` | 提示词注入与执行侧防护 |
| 10 | `c10_compare/` | 配对对照与区间估计 |
| 11 | `c11_prompt_opt/` | 提示词优化评测 |
| 12 | `c12_context_opt/` | 上下文装配优化评测 |
| 13 | `c13_eval_traps/` | 小样本评测陷阱 |
| 14 | `c14_case/` | 长任务综合治理案例 |

## 运行

离线套件不联网、不需要 API key：

```bash
python -m llm_context.check_samples
```

单篇运行：

```bash
python -m llm_context.c01_window.demo
```

可选的真实模型录制：

```bash
cp llm_context/.env.sample llm_context/.env
python -m llm_context.live.compare --dry
python -m llm_context.live.compare --yes
```

配置优先级为环境变量、`.env`、代码默认值。`.env` 已被 `.gitignore` 忽略，不要提交密钥。
