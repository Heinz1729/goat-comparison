# 皇室战争榜单数据字典

统计截止 2026-11-15。用 Python 3 在仓库根目录运行 `python data/verify.py`，即可离线核对 2,719 名选手的九套规则得分。以 Mohamed Light 为例，在 players.csv 查到其 player_id 后，可用该标识在赛事、年度、天梯与胜率表中筛选同一人。

| 文件 | 如何核对 |
| --- | --- |
| players.csv | 基准世界及国内排名、生涯总分、赛事六类分项、奖项、天梯与 GTR。country 为项目归类代码，中国内地及香港、澳门、台湾选手均使用 cn，unknown 表示归属未确定。 |
| rankings.csv | 生涯榜单导出。每套规则各有分数、世界排名和国内排名。世界名次保留发布版同分选手的排列顺序。国内名次按精确得分并列、随后跳号，归属待定者留空。 |
| events.csv | 正分选手的 9,491 条记录。record_id 标识记录，entry_type 区分赛事结果、个人奖项及参赛观察，scenario_bucket 区分核心赛事、其他赛事和奖项。source、event_url、other_sources 通往对应的公开依据。event_edition 是该届赛事清单名称，team_source_label 保留源表队名，team_official_name 为项目采用的英文称谓或队伍原名，team_name_zh 为项目中文译名；当届来源的称谓不同则在网页另列原称，team_type 标记代表队、赛事队伍或双人组合，team_name_sources 指向相关依据。资料缺失的字段留空。参赛队伍与选手生涯国内排名分别记录。 |
| crl_alias_corrections.csv | 6 个旧账号及 12 条剔除记录与正档的逐条映射，含账号标识、来源及剔除理由。重复的赛事分不转入正档；已确认的账号胜率证据只保留一份，归正档用于两套胜率情景。 |
| unranked_records.csv | 63 名未进入正分榜选手的 86 条零分记录。可用 record_id 定位历史依据。 |
| annual.csv | 2016 至 2026 年有积分的选手年度。points 等于当年赛事与天梯之和，赛事列含奖项。world_rank 与 domestic_rank 对应当年。基准榜每位选手的各年合计加上 GTR 快照等于生涯总分。 |
| annual_scenarios.csv | 9 套情景逐年得分及世界、国内排名，scenario 为情景代码，精确同分者国内并列。 |
| compensation_awards.csv | 逐人列出 25 条补偿奖项份额。shared 标识共享，total_points 为整个名额分值，points 为该人的份额，该份额已记入赛事账本。 |
| contribution.csv | 团体赛单打、双打胜平负、等效局数、队内最大局数、活跃度及质量系数。complete 表示原数据对完整性的标注。 |
| ladder_yearly_source.csv | 510 条按选手和年份归集的历史天梯记录。raw_points 与 count 分别是原始积分和前十次数。 |
| ladder_seasons.csv | 2026 年 9 月、10 月的 20 条赛季前十原始名次。与历史年度表合计即可复算天梯得分。player_id 为空的名次只保留来源记录。 |
| gtr_snapshot.csv、gtr_rules.json | 固定 2026-11-11 的完整 1,000 行源榜。country_source_label 是源表地区标记，project_country 是项目归类。相同原始分 raw_R 共用最前的竞争名次，JSON 给出节点及逐段三次多项式系数。[RoyaleAPI GTR](https://royaleapi.com/players/gtr) |
| scoring_rules.json | 分类参考基准、名次系数、天梯前十分值、贡献及胜率微调规则。 |
| winrate_sources.csv、winrate_strata.csv、winrate.csv | 依次提供公开账号累计和赛事胜负来源、按统计单位划分的职业胜率样本、个人和账号加成及最终倍率。空白表示来源未提供该项。 |

## 逐条复算

每条记录得分为 `max(B × M × C, P) × A`。B 是该届最终基准分，M 是名次系数，C 是个人贡献系数，P 是符合规则时的表现保底，A 是最终计入比例。individual_equivalent_tier、format_coefficient、frequency_factor、geographic_factor 记录可取得的个人等价档、赛制、频次和地区系数。核对每场以该条的 B 为准。core、other、awards 三类之和再加天梯和 GTR 即为基准总分。

完整团体赛统计中，等效局数 n 为单打场数加双打场数的一半。等效胜局 w 为单打胜场加半个单打平局、半个双打胜局和四分之一个双打平局。令 p = (w + 2) / (n + 4)，活跃度 a = 0.5 + 0.5 × n / 队内最大等效局数，质量 q = min(1.6, max(0.5, 1 + 3 × (p − 0.5)))。C 取 a × q 并四舍五入至五位小数。仅有出场或注册证明时，按 scoring_rules.json 中相应的证据等级计算。

历史天梯前十从第 1 名到第 10 名依次计 25、18、15、12、10、8、6、4、2、1 原始分，原始分总和乘 0.12 入账。同人多账号的不同前十席位可累加，早期档案按年度与选手提供历史累计。[年度天梯来源](https://royaleapi.com/players/leaderboard_history/player?lang=en) · [天梯资料说明](https://help.royaleapi.com/en/badges_ladder_history.html)

GTR 入账分 = 20 × min(1, R / 10000)⁴ × c。前 100 名的 c = 0.9 + 0.1 × cos(π × ln(r) / ln(100))。其余按 R 对照 gtr_rules.json 中的区间，令 x = R − R_low，c = c0 + c1 × x + c2 × x² + c3 × x³。上下界及完整实现见 verify.py。
