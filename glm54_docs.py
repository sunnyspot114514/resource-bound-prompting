"""Render the two language versions of the GLM supplement from validated tables."""

from analyze import ROOT

OUT = ROOT / "results" / "glm54"
CLI = "claude_code"
API = "direct"
NAMES = {
    "switch_cost": ("Coupled switches", "联动开关"),
    "colors": ("Color transitions", "限步变色"),
    "jugs": ("Exact jug states", "限步量水"),
    "packing": ("Resource allocation", "配方分配"),
    "cover": ("Coverage triplets", "覆盖三联题"),
}
ARMS = {
    "A": ("Basic", "基础指令"),
    "B": ("General", "通用提示"),
    "C": ("Resource bounds", "原版策略"),
    "D": ("Dependency cue replaced", "替换依赖提示"),
    "E": ("Composition cue replaced", "替换组合检查"),
    "F": ("Bound block replaced", "替换资源界段落"),
    "G": ("Rewrite", "论文改写版"),
}


def table(head, rows):
    con = ["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)]
    return "\n".join(con + ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def interval(r):
    return f"{r['delta_pp']:+.2f} [{r['low_pp']:+.2f}, {r['high_pp']:+.2f}]"


def render(tables):
    usage = {(r["route"], r["phase"], r["arm"]): r for r in tables["usage"]}
    routes = {(r["task"], r["arm"]): r for r in tables["routes"]}
    prompts = {
        (r["route"], r["contrast"]): r for r in tables["prompts"] if r["task"] == "all"
    }
    interactions = {
        r["contrast"]: r for r in tables["interactions"] if r["task"] == "all"
    }
    x, y = usage[CLI, "test", "all"], usage[API, "test", "all"]
    ca, da = usage[CLI, "dev3", "all"], usage[API, "dev3", "all"]
    tot = routes["all", "all"]
    changed = interactions["CB"]
    for lang in (0, 1):
        cn = bool(lang)

        def tr(en, zh, cn=cn):
            return zh if cn else en

        title = tr(
            "GLM-5.4 across two interfaces", "GLM-5.4 直连 API 与 Claude Code 对照"
        )
        lead = tr(
            f"**Direct Chat Completions solved {y['correct']}/420. Claude Code solved {x['correct']}/420.** Both routes returned the same model ID. The direct route gained {tot['gains']} solutions and lost {tot['losses']} on matched questions and prompts.",
            f"**直接调用 Chat Completions 答对 {y['correct']}/420，Claude Code 答对 {x['correct']}/420。** 两组的返回型号均为 GLM-5.4。按同题同提示配对，直连改对 {tot['gains']} 次，改错 {tot['losses']} 次。",
        )
        note = tr(
            f"Direct minus client accuracy was {tot['delta_pp']:+.2f} percentage points (pp), with a paired 95% bootstrap interval of [{tot['low_pp']:+.2f}, {tot['high_pp']:+.2f}]. The direct route reached the output limit {y['truncated']} times and the client {x['truncated']} times. Among the {tot['delivered_both']} pairs that both finished with visible answers, the direct route gained {tot['delivered_gains']} and lost {tot['delivered_losses']}.",
            f"直连相对客户端的准确率差为 {tot['delta_pp']:+.2f} 个百分点，配对重采样的 95% 区间为 [{tot['low_pp']:+.2f}, {tot['high_pp']:+.2f}]。直连和客户端分别截断 {y['truncated']} 次和 {x['truncated']} 次。在两边都正常结束且有可见答案的 {tot['delivered_both']} 对中，直连改对 {tot['delivered_gains']} 次、改错 {tot['delivered_losses']} 次。",
        )
        out = [
            "# " + title,
            "[🇺🇸 English](README.md) | [🇨🇳 中文说明](README.zh-CN.md) · "
            + tr("[Main study](../../README.md)", "[主实验](../../README.zh-CN.md)"),
            lead,
            "![GLM-5.4 correct answers and output limits](../../figures/05_glm54_routes.png)",
            note,
        ]
        out.append(
            tr(
                "## 1. Does the prompt advantage change?",
                "## 1. 换接口会改变提示的收益吗？",
            )
        )
        h = tr(
            [
                "Prompt",
                "Client / 60",
                "Direct / 60",
                "Net",
                "Client cutoffs",
                "Direct cutoffs",
            ],
            ["提示", "客户端 / 60", "直连 / 60", "净题数", "客户端截断", "直连截断"],
        )
        out.append(
            table(
                h,
                [
                    [
                        a + " · " + v[lang],
                        routes["all", a]["second"],
                        routes["all", a]["first"],
                        f"{routes['all', a]['net']:+d}",
                        usage[CLI, "test", a]["truncated"],
                        usage[API, "test", a]["truncated"],
                    ]
                    for a, v in ARMS.items()
                ],
            )
        )
        out.append(
            tr(
                f"The C minus B gap was {prompts[CLI, 'CB']['delta_pp']:+.2f} pp with Claude Code and {prompts[API, 'CB']['delta_pp']:+.2f} pp through the direct API. The change in this gap was **{interval(changed)} pp**. A positive value means C gained ground on B in the direct run.",
                f"原版 C 相对通用提示 B，客户端差值为 {prompts[CLI, 'CB']['delta_pp']:+.2f} 个百分点，直连差值为 {prompts[API, 'CB']['delta_pp']:+.2f} 个百分点。两项差值之差为 **{interval(changed)} 个百分点**，方括号内为 95% 区间。正值表示 C 相对 B 在直连中表现更好。",
            )
        )
        h = tr(
            ["Contrast", "Client (pp)", "Direct (pp)", "Change [95% interval]"],
            ["前者减后者", "客户端（百分点）", "直连（百分点）", "差值变化 [95% 区间]"],
        )
        out.append(
            table(
                h,
                [
                    [
                        k[0] + " − " + k[1],
                        f"{prompts[CLI, k]['delta_pp']:+.2f}",
                        f"{prompts[API, k]['delta_pp']:+.2f}",
                        interval(interactions[k]),
                    ]
                    for k in ("CB", "CA", "CD", "CE", "CF", "GC")
                ],
            )
        )
        out.append(
            tr("## 2. Where did the scores change?", "## 2. 差异集中在哪些题型？")
        )
        h = tr(
            ["Task", "Pairs", "Client correct", "Direct correct", "Gains", "Losses"],
            ["任务", "配对数", "客户端答对", "直连答对", "直连改对", "直连改错"],
        )
        out.append(
            table(
                h,
                [
                    [v[lang], r["n"], r["second"], r["first"], r["gains"], r["losses"]]
                    for t, v in NAMES.items()
                    for r in [routes[t, "all"]]
                ],
            )
        )
        out.append(
            tr(
                "One pair is one question under one prompt. The seven prompts share the same 60 questions.",
                "每道题在每种提示下形成一对。七组共用同一批 60 题。",
            )
        )
        out.append(
            tr(
                "## 3. How much did the two routes use?",
                "## 3. 两种调用路径用了多少 token？",
            )
        )
        h = tr(
            [
                "Route",
                "Calls",
                "Input",
                "Output",
                "Reasoning",
                "Total",
                "USD equivalent",
            ],
            ["路径", "次数", "输入", "输出", "推理", "总 token", "等价美元"],
        )
        vals = []
        for ph, name in [
            ("test", tr("Test", "正式")),
            ("dev3", tr("Development", "开发")),
            ("combined", tr("All", "合计")),
        ]:
            for route, t in [
                (CLI, tr("Claude Code", "客户端")),
                (API, tr("Direct", "直连")),
            ]:
                r = usage[route, ph, "all"]
                vals.append(
                    [
                        name + " · " + t,
                        r["n"],
                        f"{r['input']:,}",
                        f"{r['output']:,}",
                        f"{r['reasoning']:,}" if r["reasoning"] != "" else "—",
                        f"{r['total']:,}",
                        "$" + f"{float(r['equivalent_usd']):.4f}",
                    ]
                )
        out.append(table(h, vals))
        out.append(
            tr(
                f"Test token use changed by {(y['total'] / x['total'] - 1) * 100:+.2f}% overall. The input difference was {y['input'] - x['input']:+,} tokens and the output difference was {y['output'] - x['output']:+,}. Reasoning is included in output. A dash means the interface did not expose a complete breakdown.",
                f"正式轮总 token 变化为 {(y['total'] / x['total'] - 1) * 100:+.2f}%，输入相差 {y['input'] - x['input']:+,}，输出相差 {y['output'] - x['output']:+,}。输出已经包含推理用量，横线表示该接口没有提供完整明细。",
            )
        )
        out.append(
            tr(
                "Both used the same Z.AI Coding Plan. [Published API rates](https://docs.z.ai/guides/overview/pricing) were $1.40 per million regular input tokens, $0.26 for cache reads and $4.40 for output. Missing cache counts receive no discount. Dollar figures are equivalents only. Subscription deductions and invoices were not observed.",
                "两组均使用 Z.AI Coding Plan。按[公开价格](https://docs.z.ai/guides/overview/pricing)，每百万普通输入、缓存命中、输出 token 分别折算为 1.40、0.26、4.40 美元，未报告的缓存不计折扣。等价金额不能直接当作现金扣款，实际账单未核实。",
            )
        )
        out.append(tr("## Methods and limits", "## 方法与局限"))
        out.append(
            tr(
                f"Each route ran A on the [same 20 development items](../../data/round2/dev3.json). The client scored {ca['correct']}/20 and the direct API {da['correct']}/20. Each then used the [same 60 held-out items](../../data/round2/test.json) under all [seven prompts](../../PROMPTS.md). Development responses are excluded from the 420 pairs.",
                f"两组先在[相同的 20 道开发题](../../data/round2/dev3.json)上跑 A，客户端答对 {ca['correct']}/20，直连答对 {da['correct']}/20。正式轮沿用[同一套 60 道新题](../../data/round2/test.json)和[七组提示](../../PROMPTS.md)。420 对正式记录不含开发集。",
            )
        )
        out.append(
            tr(
                "The direct request sent the full task as one user message over Chat Completions. Claude Code 2.1.284 used the Anthropic-compatible Messages endpoint, placed the opening instruction in the system message and supplied client identity, metadata and date. The task hashes match after reconstructing the base text. They do not imply identical network payloads. Both routes used low reasoning effort, an 8,192-token ceiling, no tools and separate single-turn contexts.",
                "直连通过 Chat Completions 将完整提示作为一条用户消息。Claude Code 2.1.284 通过兼容 Anthropic 的 Messages 接口，把首句放在系统消息里，另加客户端身份、元数据与日期。哈希校验的是还原后的任务原文，两条路径实际发送的消息结构有差异。两组均使用 low 推理档、8,192 token 输出上限，禁用工具，每次独立单轮作答。",
            )
        )
        out.append(
            tr(
                "There is one observation per cell. The client run came first. The protocol, message framing and collection time changed together, so the difference cannot be attributed to any single wrapper or to the underlying model. Intervals use the main study's 20,000 paired bootstrap draws across 48 clusters. All prompts and both routes stay together for each sampled item. These comparisons are exploratory. A nonempty response with a normal finish counts as delivered even if its answer is wrong. Truncations without an answer and empty stops score zero.",
                "每个单元只运行一次。先跑客户端、后跑直连，接口协议、消息结构和运行时间一起变化，无法将差值归因于某一段附加提示或模型本身。沿用主实验的分层配对重采样，48 个抽样单元重复抽取 20,000 次，同题的七组提示和两条路径始终一起抽取。结果为探索性比较。正常结束且有可见答案就算交卷，答案错误仍计错。无答案截断和空白结束均计零分。",
            )
        )
        out.append(tr("## Reproduce the comparison", "## 复现对照结果"))
        out.append(
            tr(
                "From the repository root, with dependencies installed, run the following offline.",
                "在仓库根目录安装依赖后，离线运行以下命令即可复核。",
            )
        )
        out.append("~~~bash\npython glm54_compare.py\n~~~")
        links = [
            ("Responses", "原始作答", "../../data/glm54/responses.csv"),
            ("Review notes", "裁决记录", "../../data/glm54/review.json"),
            ("Pairs", "配对", "pairs.csv"),
            ("Usage", "用量", "usage.csv"),
            ("Routes", "路径比较", "routes.csv"),
            ("Prompts", "提示比较", "prompts.csv"),
            ("Interactions", "差值变化", "interactions.csv"),
            ("SVG", "矢量图", "../../figures/05_glm54_routes.svg"),
        ]
        out.append(" · ".join(f"[{tr(e, c)}]({u})" for e, c, u in links))
        (OUT / ("README.zh-CN.md" if cn else "README.md")).write_text(
            "\n\n".join(out) + "\n", encoding="utf8", newline="\n"
        )
