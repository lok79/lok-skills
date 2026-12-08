#!/usr/bin/env python3
"""agent-models — verify the subagent model seam.

Single source of truth: cc-switch's model-mapping page, as projected into the
Claude Desktop inference profile (configLibrary/*.json -> inferenceModels).
This script keeps no expectation table of its own.

Contract: ~/.claude/agents/<role>.md pins `model: <slot>`, slot in
{sonnet, opus, fable, haiku}.

Evidence: the newest subagent .meta.json per role under
~/.claude/projects/**/subagents/, plus its transcript's `message.model`.

Commands:
  check [--strict] [--max-age-days N]   verify definitions + last runs vs mapping
  audit [--last N]                      show recent subagent runs
"""

import argparse
import glob
import json
import os
import re
import sys
import time

HOME = os.path.expanduser("~")
AGENTS_DIR = os.path.join(HOME, ".claude", "agents")
PROFILE_GLOB = os.path.join(
    HOME, "Library", "Application Support", "Claude-*", "configLibrary", "*.json"
)
PROJECTS_GLOB = os.path.join(
    HOME, ".claude", "projects", "**", "subagents", "*.meta.json"
)

SLOTS = ("sonnet", "opus", "fable", "haiku")


def family_of(value):
    if not value:
        return None
    v = value.strip().lower()
    for fam in SLOTS:
        if v == fam or re.match(rf"^claude-{fam}\b", v):
            return fam
    return None


def clean_label(label):
    label = (label or "").strip()
    if "/" in label:
        label = label.split("/")[-1].strip()
    return label


# 上游对流式请求的回显会加频道后缀：请求 deepseek/deepseek-v4.1-flash，
# 非流式回显同名，流式回显 deepseek-v4.1-flash-dedicated。Claude Code 恒走流式，
# 转录里记的就是这个带后缀的名字。它是同一模型的流式通道名，不是另一个模型，
# 比对时抹平；模型版本号（如 -1017）不属于频道后缀，仍按不一致处理。
STREAM_CHANNEL_SUFFIXES = ("-dedicated",)


def normalize_model(label):
    base = clean_label(label)
    for suffix in STREAM_CHANNEL_SUFFIXES:
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    return base


def load_mapping():
    """Return (slot -> model, source path, ccs pins)."""
    best = None
    for path in glob.glob(PROFILE_GLOB):
        if os.path.basename(path).startswith("_"):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            continue
        models = data.get("inferenceModels") or []
        if not models:
            continue
        mtime = os.path.getmtime(path)
        if best is None or mtime > best[0]:
            best = (mtime, path, models)
    if not best:
        return {}, None, {}
    _, path, models = best
    mapping, pins = {}, {}
    for item in models:
        name = item.get("name") or ""
        label = clean_label(item.get("labelOverride") or name)
        if "ccs" in name.lower():
            pins[name] = label
            continue
        fam = family_of(name)
        if fam and fam not in mapping:
            mapping[fam] = label
    return mapping, path, pins


def parse_frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def load_roles(only=None):
    roles = []
    for path in sorted(glob.glob(os.path.join(AGENTS_DIR, "*.md"))):
        fields = parse_frontmatter(path)
        name = fields.get("name") or os.path.splitext(os.path.basename(path))[0]
        if only and name not in only:
            continue
        roles.append(
            {"name": name, "model": fields.get("model", ""), "path": path}
        )
    return roles


def load_samples():
    """Newest subagent meta per agent type."""
    newest = {}
    for path in glob.glob(PROJECTS_GLOB, recursive=True):
        try:
            with open(path, encoding="utf-8") as fh:
                meta = json.load(fh)
        except Exception:
            continue
        role = meta.get("agentType")
        if not role:
            continue
        mtime = os.path.getmtime(path)
        if role not in newest or mtime > newest[role]["mtime"]:
            newest[role] = {"mtime": mtime, "meta": meta, "meta_path": path}
    return newest


def transcript_models(meta_path):
    jsonl = meta_path[: -len(".meta.json")] + ".jsonl"
    if not os.path.exists(jsonl):
        return []
    models = []
    with open(jsonl, errors="ignore") as fh:
        for line in fh:
            try:
                entry = json.loads(line)
            except Exception:
                continue
            if entry.get("type") != "assistant":
                continue
            model = (entry.get("message") or {}).get("model")
            if model and model != "<synthetic>" and model not in models:
                models.append(model)
    return models


def resolve_slot(value):
    if not value:
        return None
    if "ccs" in value.lower():
        return "pin"
    return family_of(value)


def fmt_age(mtime):
    days = (time.time() - mtime) / 86400
    if days < 1:
        return time.strftime("%H:%M", time.localtime(mtime))
    return f"{days:.0f}天前"


def cmd_check(args):
    mapping, source, pins = load_mapping()
    only = None
    if args.roles:
        only = {r.strip() for r in args.roles.split(",") if r.strip()}
    roles = load_roles(only)
    samples = load_samples()

    if not mapping:
        print("FAIL: 找不到 cc-switch 的模型映射（Claude Desktop inference profile）。")
        return 2

    if only:
        missing = only - {r["name"] for r in roles}
        if missing:
            print(f"FAIL: --roles 里有未定义的角色：{', '.join(sorted(missing))}")
            return 2

    print(f"源: {source}")
    print(
        "    "
        + "  ".join(
            f"{slot}→{mapping.get(slot, '（缺）')}" for slot in SLOTS
        )
    )
    if pins:
        print(f"    另有 {len(pins)} 个 ccs 钉定（不参与角色校验）")
    print()

    header = f"{'role':14} {'钉的档位':10} {'期望模型':28} {'最近槽位':20} {'实际请求模型':30} 判定"
    print(header)
    print("-" * len(header))

    failures = []
    warnings = []
    for role in roles:
        name = role["name"]
        alias = role["model"]
        expected = mapping.get(alias)

        if alias not in SLOTS:
            failures.append(
                f"{name}: 定义里的 model 不是合法档位（{alias or '空'}），只能是 {', '.join(SLOTS)}"
            )
            print(f"{name:14} {alias or '（空）':10} {'-':28} {'-':20} {'-':30} FAIL 非法档位")
            continue
        if not expected:
            failures.append(f"{name}: 档位 {alias} 在 cc-switch 映射里是空的")
            print(f"{name:14} {alias:10} {'（缺）':28} {'-':20} {'-':30} FAIL 映射缺失")
            continue

        sample = samples.get(name)
        if not sample:
            warnings.append(f"{name}: 无运行样本")
            print(f"{name:14} {alias:10} {expected:28} {'无样本':20} {'无样本':30} WARN 无运行样本")
            continue

        meta = sample["meta"]
        slot = resolve_slot(meta.get("model"))
        upstreams = transcript_models(sample["meta_path"])
        upstream = ", ".join(upstreams) if upstreams else "（未记录）"
        slot_text = meta.get("model") or "-"
        if slot == "pin":
            slot_text += " [ccs钉定]"

        problems = []
        if slot != alias:
            problems.append(f"槽位是 {meta.get('model')}，不是 {alias}")
        if upstreams:
            # 两侧统一归一：映射标签与上游回显都可能带 owner 前缀（deepseek/deepseek-v4.1-flash），
            # 流式回显还会带频道后缀（-dedicated），两者都是回显装饰，比较时抹平。
            mismatched = [u for u in upstreams if normalize_model(u) != clean_label(expected)]
            if mismatched:
                problems.append(f"上游是 {upstream}，不是 {expected}")
        age_days = (time.time() - sample["mtime"]) / 86400
        if age_days > args.max_age_days:
            problems.append(f"样本已 {age_days:.0f} 天，建议跑一次新的")

        verdict = "OK" if not problems else "FAIL"
        if problems and age_days > args.max_age_days and len(problems) == 1:
            verdict = "STALE"
        print(
            f"{name:14} {alias:10} {expected:28} {slot_text[:19]:20} {upstream[:29]:30} {verdict}"
        )
        if problems:
            if verdict == "FAIL":
                failures.append(f"{name}: " + "；".join(problems))
            else:
                warnings.append(f"{name}: " + "；".join(problems))

    print()
    if failures:
        print(f"FAIL: {len(failures)} 处不一致")
        for item in failures:
            print(f"  - {item}")
        return 1
    if args.strict and warnings:
        print(f"FAIL (--strict): {len(warnings)} 处证据不足")
        for item in warnings:
            print(f"  - {item}")
        return 1
    if warnings:
        print(f"WARN: {len(warnings)} 处证据不足（加 --strict 视为失败）")
        for item in warnings:
            print(f"  - {item}")
    print("OK: 定义、最近运行槽位、实际请求模型三者与 cc-switch 映射一致。")
    return 0


def cmd_audit(args):
    samples = load_samples()
    rows = sorted(samples.values(), key=lambda s: s["mtime"], reverse=True)[: args.last]
    header = f"{'时间':10} {'role':20} {'槽位':20} {'上游模型':30} 来源"
    print(header)
    print("-" * len(header))
    for sample in rows:
        meta = sample["meta"]
        upstreams = transcript_models(sample["meta_path"])
        print(
            f"{fmt_age(sample['mtime']):10} "
            f"{(meta.get('agentType') or '?'):20} "
            f"{(meta.get('model') or '-'):20} "
            f"{', '.join(upstreams)[:29] or '-':30} "
            f"{os.path.basename(os.path.dirname(os.path.dirname(sample['meta_path'])))}"
        )
    return 0


def main():
    parser = argparse.ArgumentParser(description="Verify the subagent model seam.")
    sub = parser.add_subparsers(dest="command")

    check = sub.add_parser("check", help="verify definitions and recent runs")
    check.add_argument("--strict", action="store_true", help="also fail when a role has no fresh sample")
    check.add_argument("--max-age-days", type=int, default=14, help="warn when the newest sample is older")
    check.add_argument("--roles", metavar="R1,R2", help="only check these roles (comma-separated)")

    audit = sub.add_parser("audit", help="show recent subagent runs")
    audit.add_argument("--last", type=int, default=15)

    args = parser.parse_args()
    if args.command == "check":
        return cmd_check(args)
    if args.command == "audit":
        return cmd_audit(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())