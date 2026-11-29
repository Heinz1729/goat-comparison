"""Reconcile published CR tables. Run python data/verify.py from any directory."""
import csv
import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent


def read(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(actual, expected, label):
    if not math.isclose(float(actual), float(expected), abs_tol=0.000011, rel_tol=0):
        raise ValueError(f"{label}: {actual} != {expected}")


def rating_points(raw, rank, rules):
    if not raw or raw <= rules["R_floor"]:
        return 0
    if rank <= 100:
        coefficient = 0.9 + 0.1 * math.cos(math.pi * math.log(rank) / math.log(100))
    elif raw >= rules["R_plateau"]:
        coefficient = 0.8
    else:
        segment = next(s for s in rules["segments"] if s["R_low"] <= raw <= s["R_high"])
        offset = raw - segment["R_low"]
        coefficient = sum(segment[f"c{i}"] * offset ** i for i in range(4))
    return 20 * min(1, raw / 10000) ** 4 * coefficient


def check_ranks(rankings, scenarios):
    for scenario in scenarios:
        points_key = scenario + "分数"
        global_key = scenario + "全球排名"
        domestic_key = scenario + "国内排名"
        active = [r for r in rankings if Decimal(r[points_key]) > 0]
        active.sort(key=lambda r: int(r[global_key]))
        previous_score = Decimal("Infinity")
        counts, last, rank = Counter(), {}, {}
        for position, row in enumerate(active, 1):
            score = Decimal(row[points_key])
            if score > previous_score or int(row[global_key]) != position:
                raise ValueError(f"Global order: {scenario} / {row['选手']}")
            previous_score = score
            country = row["国家或地区"]
            if country in ("", "unknown"):
                if row[domestic_key]:
                    raise ValueError(f"Unexpected domestic rank for {row['选手']}")
                continue
            counts[country] += 1
            if last.get(country) != score:
                rank[country] = counts[country]
                last[country] = score
            check(row[domestic_key], rank[country], row["选手"] + domestic_key)


def check_annual_and_web(players, rankings, scenarios):
    countries = {p["player_id"]: p["country"] for p in players}
    by_name = {p["name"]: p for p in players}
    public_ranks = {r["选手"]: r for r in rankings}
    if any(code in {"hk", "mo", "tw"} for code in countries.values()):
        raise ValueError("Unexpected separate country group")
    annual = read("annual_scenarios")
    by_year = defaultdict(list)
    lookup = {}
    baseline = {}
    for r in annual:
        pid, sc, year = r["player_id"], r["scenario"], int(r["year"])
        key = (pid, year, sc)
        if key in lookup or pid not in countries or sc not in scenarios:
            raise ValueError(f"Unknown or repeated annual key: {key}")
        lookup[key] = r
        by_year[year, sc].append(r)
        if sc == "base":
            baseline[pid, year] = {k: v for k, v in r.items() if k != "scenario"}
        check(float(r["event_points"]) + float(r["ladder_points"]), r["points"], key)
    base_csv = {(r["player_id"], int(r["year"])): r for r in read("annual")}
    if baseline != base_csv:
        raise ValueError("Base annual CSV disagrees with annual scenarios")

    for (year, sc), records in by_year.items():
        # Compute independent ranks from the number of strictly higher exact scores.
        hist = defaultdict(Counter)
        for r in records:
            hist[countries[r["player_id"]]][Decimal(r["points"])] += 1
        expected = {}
        for country, scores in hist.items():
            position = 1
            for score, count in sorted(scores.items(), reverse=True):
                expected[country, score] = str(position)
                position += count
        for r in records:
            country = countries[r["player_id"]]
            rank = expected[country, Decimal(r["points"])] if country not in ("", "unknown") else ""
            if rank != r["domestic_rank"]:
                raise ValueError(f"Annual domestic rank: {year} / {sc} / {r['player_id']}")
    page = (DATA.parent / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="dataset" type="application/json">(.*?)</script>', page, re.S)
    cards = json.loads(match[1])["people"]
    if len(cards) != len(players) or {c[0] for c in cards} != set(by_name):
        raise ValueError("Website player coverage differs")
    seen_years = set()
    for card in cards:
        name = card[0]
        p, ranks = by_name[name], public_ranks[name]
        if card[1] != p["country"] or p["country"] != ranks["国家或地区"]:
            raise ValueError(f"Country differs for {name}")
        for i, sc in enumerate(scenarios):
            if str(card[9][i] or "") != ranks[sc + "国内排名"]:
                raise ValueError(f"Website domestic rank: {name} / {sc}")
        for year, values in card[10]:
            for i, v in enumerate(values):
                if v is None:
                    continue
                key = (p["player_id"], year, scenarios[i])
                r = lookup[key]
                if int(r["world_rank"]) != v[1] or r["domestic_rank"] != str(v[2] or ""):
                    raise ValueError(f"Website annual rank: {key}")
                check(v[0], r["points"], key)
                seen_years.add(key)
    if seen_years != set(lookup):
        raise ValueError("Website annual coverage differs")


def check_team_records(ledger, unranked):
    page = (DATA.parent / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="dataset" type="application/json">(.*?)</script>', page, re.S)
    dataset = json.loads(match[1])
    cols = ["team_source_label", "team_official_name", "team_name_zh", "team_type"]
    indexed = {row["record_id"]: row for row in ledger}
    seen = set()
    for row in ledger + unranked:
        values = [row[k] for k in cols]
        sources = row["team_name_sources"].split(" | ") if row["team_name_sources"] else []
        if any(values) and (not values[1] or not values[3] or not sources):
            raise ValueError(f"Incomplete team provenance: {row['record_id']}")
        if any(not u.startswith("https://") for u in sources):
            raise ValueError(f"Invalid team source: {row['record_id']}")
    for card in dataset["people"]:
        for record in card[5]:
            record_id, team = record[10:12]
            if record_id in seen:
                raise ValueError(f"Duplicate website event: {record_id}")
            seen.add(record_id)
            row = indexed[record_id]
            if team is None:
                if row["team_type"]:
                    raise ValueError(f"Missing team in website: {record_id}")
                continue
            entry = dataset["team_entries"][team]
            if entry[:4] != [row[k] for k in cols] or entry[4] != row["team_name_sources"].split(" | "):
                raise ValueError(f"Website team and CSV differ: {record_id}")
    if seen != set(indexed):
        raise ValueError("Website event coverage differs")


def main():
    players = read("players")
    ledger = read("events")
    totals = defaultdict(Counter)
    for e in ledger:
        B, M, C, P, A = (float(e[k]) for k in ("B", "M", "C", "P", "A"))
        check(max(B * M * C, P) * A, e["points"], e["record_id"])
        totals[e["player_id"]][e["scenario_bucket"]] += float(e["points"])
    unranked = read("unranked_records")
    if len(set(r["record_id"] for r in ledger + unranked)) != len(ledger) + len(unranked):
        raise ValueError("Duplicate ledger record ID")
    for row in unranked:
        check(row["points"], 0, row["record_id"])

    ladder_rules = json.loads((DATA / "scoring_rules.json").read_text(encoding="utf-8"))["ladder"]
    ladder, finishes, annual = Counter(), Counter(), Counter()
    for r in read("ladder_yearly_source"):
        ladder[r["player_id"]] += int(r["raw_points"])
        finishes[r["player_id"]] += int(r["count"])
    for r in read("ladder_seasons"):
        raw = ladder_rules["rank_points"][r["rank"]]
        check(raw, r["raw_ladder_points"], str(r))
        if r["player_id"]:
            ladder[r["player_id"]] += raw
            finishes[r["player_id"]] += 1
    for r in read("annual"):
        check(float(r["event_points"]) + float(r["ladder_points"]), r["points"], r["player_id"])
        annual[r["player_id"]] += float(r["points"])

    snapshots = read("gtr_snapshot")
    rules = json.loads((DATA / "gtr_rules.json").read_text(encoding="utf-8"))
    rating_rank = {}
    for i, r in enumerate(sorted(snapshots, key=lambda x: -int(x["raw_R"])), 1):
        rating_rank.setdefault(int(r["raw_R"]), i)
    winrate = {r["player_id"]: r for r in read("winrate")}
    rankings = read("rankings")
    by_name = {r["选手"]: r for r in rankings}
    if len(players) != len(rankings) or len(by_name) != len(rankings):
        raise ValueError("Players and rankings have different coverage")
    for p in players:
        pid, name = p["player_id"], p["name"]
        t = totals[pid]
        core, other, awards = t["core"], t["other"], t["awards"]
        check(core, p["core_event_points"], name)
        check(other, p["other_event_points"], name)
        check(core + other, p["event_points"], name)
        check(awards, p["award_points"], name)
        check(ladder[pid], p["ladder_raw"] or 0, name)
        check(finishes[pid], p["ladder_top10s"] or 0, name)
        ladder_points = ladder[pid] * ladder_rules["model_multiplier"]
        check(ladder_points, p["ladder_points"], name)
        raw = int(p["gtr_raw"])
        rank = rating_rank.get(raw, 0)
        if raw:
            check(rank, p["gtr_rank"], name)
        gtr = rating_points(raw, rank, rules)
        check(gtr, p["gtr_points"], name)
        total = core + other + awards + ladder_points + gtr
        check(total, p["total_points"], name)
        check(annual[pid] + gtr, total, name)
        core_ladder = core + ladder_points + gtr
        world = float(p["solo_world"]) + float(p["team_world"])
        w = winrate[pid]
        factor = 1 + float(w["professional_bonus_fraction"]) + float(w["account_bonus_fraction"])
        check(factor, w["factor"], name)
        scores = dict(base=total, major=world + 0.75 * (total-world),
                      broad=world + 1.25 * (total-world), gtr15=total - 0.25*gtr,
                      official_events=core, official_ladder=core_ladder,
                      official_priority=core_ladder + 0.1*(other+awards),
                      base_winrate=total*factor, official_ladder_winrate=core_ladder*factor)
        for scenario, score in scores.items():
            check(score, by_name[name][scenario + "分数"], f"{name} / {scenario}")
        if p["world_rank"] != by_name[name]["base全球排名"] or p["domestic_rank"] != by_name[name]["base国内排名"]:
            raise ValueError(f"Inconsistent base ranks for {name}")
    check_team_records(ledger, unranked)
    check_ranks(rankings, scores)
    check_annual_and_web(players, rankings, [k[:-2] for k in rankings[0] if k.endswith("分数")])
    print(f"OK: {len(players)} players, {len(ledger) + len(unranked)} records, "
          f"{len(snapshots)} GTR rows, {len(scores)} scenarios.")


if __name__ == "__main__":
    main()
