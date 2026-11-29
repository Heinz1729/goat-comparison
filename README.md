# GOAT 对比 · 公开数据核对版

制作 · Heinz1729　｜　v34.9　｜　赛事数据截至 2026 年 11 月 15 日

[浏览原始统计表及字段说明](data/README.md) · [查看已知待核记录](PROJECT_STATUS.md)

## 怎么核对一名选手

下载仓库 ZIP 并解压，双击 `index.html` 即可离线查询。以 Mohamed Light 为例，先在网页搜索选手名，找到生涯总分与各分项，再打开赛事明细，对照单场的名次、基准分和贡献系数。中国内地及香港、澳门、台湾选手统一以中国参评，生涯与年度国内名次均按各情景下的精确分数计算。用表格工具核对时，可先在 `players.csv` 查出 `player_id`，用同一标识关联赛事和年度记录。

| 要核对的内容 | 文件 |
| --- | --- |
| 生涯总分、国内与世界排名、九套计分情景 | [选手分项](data/players.csv)、[情景排名](data/rankings.csv) |
| 每场赛事的名次、实际计分参数与证据 | [赛事记录](data/events.csv)、[计分规则](data/scoring_rules.json)、[团队贡献](data/contribution.csv)、[补偿奖项](data/compensation_awards.csv) |
| 历年表现及未入榜的零分记录 | [基准年度统计](data/annual.csv)、[九套情景年度统计](data/annual_scenarios.csv)、[未入榜记录](data/unranked_records.csv) |
| 历史天梯、GTR 原始分快照和折算 | [年度天梯来源](data/ladder_yearly_source.csv)、[逐季天梯摘录](data/ladder_seasons.csv)、[GTR 快照](data/gtr_snapshot.csv)、[GTR 计分规则](data/gtr_rules.json) |
| 胜率情景中的修正 | [选手胜率系数](data/winrate.csv)、[胜率分层](data/winrate_strata.csv) |
| 256 个跨项目比较的选手、荣誉、权重及倍率 | [跨项目比较表](data/atlas256.csv) |

在解压后的仓库目录运行 `python data/verify.py`，可复算赛事入账、天梯及 GTR 折算、生涯总分和九种情景排名。脚本只依赖 Python 3 标准库。

数据保留原版本的覆盖范围和待核标记。发现差异时，欢迎在 Issues 附上选手名、赛事或记录编号、具体数值及可查来源。

[第三方资料来源](THIRD_PARTY_NOTICES.md) · [权利声明](RIGHTS.md)
