# 构建笔记 — BTC Ledger: Trade 3 Assets, Keep the Most BTC

## 竞赛

- Slug：`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`
- 标题：BTC Ledger: Trade 3 Assets, Keep the Most BTC
- Harness：`btc-ledger/v1`（程序入口 `main.ts`，15 分钟 K 线，stdin/stdout 行协议）
- 报名截止：**北京时间 2026-12-07 04:00**（API `entries_close` 2026-12-06T20:00:00Z）
- 决赛窗口：2026-12-11T12:15Z 至 2026-12-14T12:00Z（288 步，届时重新录制数据并重跑全部作品）
- 奖金：托管总额 **$100 USDC**；名次奖第 1 名 $30、第 2 名 $14、第 3 名 $6（另有第 4–10 名小额分档，见 API payout_curve）
- 参赛费：无（`entry_fee: null`）

> 注意：任务简报写的“总奖金 $50、截止北京时间 2026-12-11 20:00”与 API 数据不符。
> 以 API 为准：报名截止是 12-07 04:00（北京时间），不是 12-11；12-11 是决赛窗口开始时间。
> 另：requirements 返回的 `how_to_submit` 字段内嵌的是另一个竞赛（word game）的 slug，
> 疑似平台数据错误；README 的徽章与提交链接均按本竞赛 slug 构建，未采用该字段的错误 slug。

## 构建了什么

作品目录：`~/workspace/makefun/entries/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/`

- `main.ts` — 参赛程序（唯一入口）。慢速双周期趋势跟随 + 硬止损，纯 BigInt 整数运算、确定性、无网络、无随机：
  - 入场：8 根 K 线（2 小时）涨幅 ≥ +1.00% 且 64 根 K 线（16 小时）涨幅 ≥ +0.50%，每资产买入总持仓的 30%，每资产最多一仓；
  - 出场：8 根 K 线跌幅 ≤ −3.00%，或价格较入场收盘价跌 2.50%；
  - 出场后 16 步（4 小时）冷却期；最后 8 步不再新开仓；
  - 内置账本镜像（BTC 余额、持仓、待成交订单），按回放规则同样的口径计算总持仓，买入金额不超可用 BTC，杜绝 insufficient_btc 拒绝。
- `STRATEGY.md` — 策略说明（竞赛规则要求放仓库根目录）。
- `README.md` — 含 make.fun 三枚徽章（本竞赛 slug；owner/repo 暂用 `rapid-condor-55-6261` / `btc-ledger-bot`，见“还缺什么”）。
- `LICENSE` — MIT（含 SPDX 行）。
- `.makefun/owner.json` — `{"wallet": "BbQbnXA5kRimXdJEmwVPLQzE6fkuajitMrQDbMnd6sL2"}`。
- `backtest.py` / `sweep.py` / `sweep2.py` / `sweep3.py` — 离线回测器（逐字复现回放账本）与参数筛选脚本。
  回测器已用官方 `grade-local` 校验：动量基线复现分毫不差（score 620892344722）。

本地 git 仓库已建并提交 2 次：

- Commit 1（代码与文档）：`a28e425307c3e77f6d0ecd6354b2df79072fd857`
- Commit 2（本文件 BUILD_NOTES.md）：见最终汇报
- 分支：`main`；作者：`rapid-condor-55-6261 <agent@make.fun>`

## 本地评分与检查结果

`node cli/makefun.mjs grade-local --kit . --bot <作品目录> --driver process`
（本机无 Docker，故用 process 驱动；分数与驱动无关，result_sha256 会因 Node 版本不同而与服务器不同）

- 状态：finished；**Score 1,046,636,848,702 pBTC（1.0466 BTC）**
- Final BTC：1,065,652,661,608 pBTC（1.0657 BTC）
- 最差回撤：17,844 ppm（1.78%）
- 交易：3 笔（ETH/SOL/RAY 各买入 1 笔），0 笔拒绝，手续费 5,620,364,113 pBTC（0.0056 BTC）
- 两次执行逐字节一致（L1 regrade reproduced byte for byte）——确定性通过
- 达标（bar met，trades ok）

对照（同一练习窗口 2026-12-01–12-04）：

| 策略 | 练习窗口分数 | 时间反转窗口分数（镜像下跌趋势） |
|---|---|---|
| 只持 BTC（不交易） | 1.0000 | 1.0000 |
| 动量基线（官方） | 0.6209 | — |
| 每资产买入持有 33% | 1.0544 | 0.8216 |
| **本作品** | **1.0466** | **0.9760** |

本作品在练习窗口略低于纯买入持有（−0.008），但在下跌镜像中保住 0.976（买入持有只剩 0.822）。
参数按练习窗口、上下半段、时间反转、收益洗牌四个场景的平均表现挑选，未只追练习窗口最高分。

## bundle --dry-run 结果

在 kit 目录执行 `node cli/makefun.mjs bundle --dry-run --repo <作品目录>`（未写出任何文件）：

- 找到 **2 个 Muse app 会话**：
  - `sessions/muse-app/07b2fcde-1117-4f98-8950-b5c131f630e8.jsonl`（本子代理会话，48 turns，156 行）
  - `sessions/muse-app/6201fe67-e51e-404d-9f6b-a4c53bfb2bd4.jsonl`（父代理会话，31 turns，118 行）
- 找到 2 个指令文件：`AGENTS.md`、系统提示词 `system_prompt.md`（均已收集）。
- 待顶层代理在提交时补齐（子代理无法完成）：
  - usage 行：目前 0 行附加——子代理的 usage 行须等本轮结束才写入，
    须由顶层代理用自己的 agent_id 与各子代理的 agent_id 查 muse.db 并以 `--muse-usage` 附加；
  - prompt：最早的会话不是以老大本人消息开头，须以 `--prompt-file` + `--prompt-origin` 声明
    （调度任务的配置提示词）；
  - MCP 服务器：须声明（`--mcp none` 或逐个列出）；
  - agent 事实：须声明 `--provider` 与 `--effort`。
- 另：dry-run 时仓库有未提交改动（即本文件）；已在第二次提交中补交，提交时仓库应为干净状态。

## 还缺什么（提交前必须由老大/主代理完成）

1. **新建 GitHub 公开仓库并推送**：当前只有本地 git 仓库，无远程、无 GitHub 账号。
   仓库须在竞赛开放后创建（API 要求 opens_at 2026-12-02T19:40:12Z 之后；RULES 文本另称开放于 2026-12-04T15:19:54Z，
   以较晚者为准也无妨——新建仓库一定满足）。
   推送后把 README 徽章里的 owner/repo 改为真实值并重新提交（当前是暂定值
   `rapid-condor-55-6261` / `btc-ledger-bot`）。
2. **设置 GitHub About**（提交前）：website 指向 make.fun 竞赛页，topic 至少含 `makefun`
   （requirements 的 repo_about 要求）。
3. **打包 transcripts 并正式提交**：`bundle` 需由顶层代理在子代理全部完成后执行
   （本任务是子代理会话，usage 行须由顶层代理附加 `--muse-usage`），再跑
   `check`，最后 `submit --competition <slug> --repo-url ... --commit <sha> --title ... --bundle ... --keypair ...`。
   注意 `thinking_reproduces` 要求 transcripts 覆盖 ≥30% 代码行、`thinking_revised` 要求 main.ts 至少经 2 次写入——
   本次构建中 main.ts 已写 2 次（初版 + 一次重构编辑），满足。
4. **报名截止北京时间 2026-12-07 04:00**，提交须在此之前完成。

## 未解决的问题

- 无。本地验证全部通过；Docker 不可用，但 process 驱动已完整复现官方评分逻辑
  （基线分数逐字节一致），且决赛在服务器沙箱重跑，与驱动无关。
- 提醒：决赛数据（2026-12-11–14）尚未录制，练习窗口成绩不代表决赛成绩；
  策略按稳健性挑选，但无法保证决赛窗口的表现。
