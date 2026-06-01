import {
  createContext,
  createElement,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

export type Lang = "en" | "zh";
const KEY = "hc_lang";

/** UI chrome 字典。后端/LLM 生成内容（honest_frame/stance/学派推理/咨询）走各自的双语字段，不在此。 */
const STR: Record<string, { en: string; zh: string }> = {
  tagline: {
    en: "Honest reasoning lab · not a predictor",
    zh: "诚实推理实验室 · 非预测器",
  },
  delivers: {
    en: "Delivers: how 4 schools reason + track record + disagreement",
    zh: "交付：4 学派怎么想 + 战绩 + 分歧",
  },
  "tab.history": { en: "History", zh: "历史模拟" },
  "tab.now": { en: "Now structure", zh: "看当下结构" },
  error: { en: "Error", zh: "出错" },
  "vars.then": {
    en: "The 15 structural variables at that time",
    zh: "当时 15 个结构变量",
  },
  "vars.now": {
    en: "Today's 15 structural variables (editable)",
    zh: "今日 15 个结构变量（可调）",
  },
  "target.pick": { en: "Target for the 4 schools", zh: "让哪 4 学派看（标的）" },
  "target.note": {
    en: "Honesty status differs by target (policy-driven vs market FX vs pathological-tail commodities). None give buy/allocation advice — all only show how the 4 schools reason + their track record + where they disagree.",
    zh: "不同标的诚实状态不同（政策驱动 vs 市场化 FX vs 病态尾部商品）——所有标的同样不给买卖/配置建议，只呈现 4 学派怎么看 + 战绩 + 分歧。",
  },
  "run.history": {
    en: "Run the 4 schools on this day",
    zh: "让 4 学派看这一天",
  },
  "run.custom": {
    en: "Run the 4 schools on current structure",
    zh: "让 4 学派读当前结构",
  },
  "run.event": { en: "Baseline + event modulation", zh: "常态 + 事件修正" },
  reasoning: { en: "Reasoning…", zh: "推理中…" },
  "event.input": { en: "News event (optional)", zh: "输入新闻事件（可选）" },
  "event.placeholder": {
    en: "e.g. Fed cuts 50bp in an emergency / Saudi prices oil in RMB",
    zh: "例: 美联储紧急降息 50bp / 沙特宣布石油以人民币结算",
  },
  "tl.select": { en: "Select a date", zh: "选择时点" },
  "fr.title": {
    en: "Each school's direction call",
    zh: "4 学派各自的方向判断",
  },
  "fr.research": {
    en: "research record, not investment / allocation advice",
    zh: "研究记录，非投资 / 配置建议",
  },
  votes: { en: "Votes", zh: "投票" },
  schools4: { en: "4 schools", zh: "4 学派" },
  unanimous: { en: "✓ unanimous", zh: "✓ 一致" },
  "minor.split": { en: "minor split", zh: "微分歧" },
  "split22": { en: "⚠ 2:2 tie", zh: "⚠ 2:2 平局" },
  "gt.title": {
    en: "Historical actuals (for honest calibration — not a “we predict well” pitch)",
    zh: '历史实际值（用于诚实校准，非"预测很准"的卖点）',
  },
  actual: { en: "actual", zh: "实际" },
  hit: { en: "✓ HIT", zh: "✓ HIT" },
  miss: { en: "✕ MISS", zh: "✕ MISS" },
  "fr.cards": {
    en: "Each school's call (tap to ask)",
    zh: "4 学派各自的判断（点开追问）",
  },
  failed: { en: "❌ FAILED", zh: "❌ FAILED" },
  "expand.reasoning": { en: "Show reasoning · confidence", zh: "展开推理 · confidence" },
  signals: { en: "signals", zh: "信号" },
  precedents: { en: "precedents", zh: "先例" },
  "ask.cta": {
    en: "💬 Ask this economist (consultation · not advice)",
    zh: "💬 追问这位经济学家（咨询·非投资建议）",
  },
  "ask.title": { en: "Ask", zh: "追问" },
  "ask.sub": {
    en: "Single-school view · has blind spots · for understanding only",
    zh: "单一学派视角 · 有盲区 · 仅供理解参考",
  },
  "ask.empty": {
    en: "Ask this economist: why this call? which signals matter most? how often has this kind of call been right? (it won't give buy/sell/allocation instructions — that's your decision)",
    zh: "问问这位经济学家：它为什么这么判断？哪些信号最关键？这类判断历史上多准？（它不会给买卖/配置指令——那是你自己的决定）",
  },
  "ask.placeholder": {
    en: "e.g. Why down? Which signal is key? How often right historically?",
    zh: "例：你为什么判 down？哪个信号最关键？这类你历史上多准？",
  },
  "ask.send": { en: "Ask", zh: "问" },
  "ask.failed": { en: "[consult failed]", zh: "[咨询失败]" },
  "rate.title": {
    en: "The 4 schools on the next FOMC · Fed funds",
    zh: "4 学派对下次 FOMC 的判断 · Fed funds",
  },
  "rate.aggregate": { en: "Aggregate lean", zh: "合计倾向" },
  "rate.anchor": { en: "Reference anchor", zh: "参考锚" },
  "rate.cur": { en: "Current Fed funds", zh: "当前 Fed funds" },
  "rate.taylor": { en: "Taylor-implied", zh: "Taylor 隐含" },
  "evt.title": {
    en: "Event modulation (delta on top of the baseline call — not buy/sell advice)",
    zh: "事件修正（叠加在常态判断上的 delta，非买卖建议）",
  },
  "evt.aggdelta": { en: "aggregate delta", zh: "合计 delta" },
  "evt.structural": {
    en: "⚠️ 4/4 schools call this a “structural change” → the structural-state DB may need updating (internal maintenance note, no investment meaning)",
    zh: '⚠️ 4/4 学派认为这是"结构性变化" → 结构状态库可能需更新（内部维护提示，非投资含义）',
  },
  footer: {
    en: "Hindcast · v0.5 · honest reasoning lab, not a predictor · for reference only, not investment / allocation advice (16/17/18-ADR)",
    zh: "Hindcast · 鉴往 v0.5 · 诚实推理实验室，非预测器 · 仅供参考，非投资 / 配置建议（16/17/18-ADR）",
  },
  "honest.more": {
    en: "What this product delivers · what to do with no signal",
    zh: "这产品到底交付什么 · 没信号时怎么办",
  },
  "honest.tag": { en: "Honest notice", zh: "诚实声明" },
  doctitle: {
    en: "Hindcast — how 4 economists see it · honest reasoning lab",
    zh: "Hindcast · 鉴往 — 4 个经济学家怎么看（诚实推理实验室）",
  },
  // 波动类
  "vc.exogenous_shock": { en: "🎯 Logic-driven", zh: "🎯 逻辑驱动" },
  "vc.endogenous_technical": { en: "⚡ Technical", zh: "⚡ 技术性" },
  "vc.stochastic_noise": { en: "🌫️ Noise", zh: "🌫️ 噪声" },
  "vc.structural_break": { en: "🔥 Structural break", zh: "🔥 结构断裂" },
  // 学派
  "school.austrian": { en: "Austrian", zh: "奥地利学派" },
  "school.monetarist": { en: "Monetarist", zh: "货币主义" },
  "school.keynesian": { en: "Keynesian", zh: "凯恩斯主义" },
  "school.rational_expectations": {
    en: "Rational Expectations",
    zh: "理性预期",
  },
  // 人格毒舌一句话（娱乐性，不违边界）
  "persona.austrian": {
    en: "Fiat is doomed; gold is forever",
    zh: "法币迟早完蛋，黄金永生",
  },
  "persona.monetarist": {
    en: "It's the money supply — every single time",
    zh: "都是货币的锅，盯紧 M2 就对了",
  },
  "persona.keynesian": {
    en: "When in doubt, spend — deficits won't bite",
    zh: "需求不够？花钱就完事，赤字别怕",
  },
  "persona.rational_expectations": {
    en: "Whatever you spotted, the market already priced it",
    zh: "你能想到的，市场早就 price 进去了",
  },
  // 自嘲战绩（仅历史干净时点，零成本，强化诚实调性）
  "roast.eyebrow": {
    en: "This round's report card (don't take it seriously)",
    zh: "本场战绩（别太当真）",
  },
  "roast.tally": {
    en: "{n} masters · {hit}/{tot} calls right",
    zh: "{n} 位大师 · {tot} 次判断里猜对 {hit} 次",
  },
  "roast.honest": {
    en: "By our own honest testing these “masters” are ≈ a coin flip and routinely lose to doing nothing — that's why we don't sell accuracy, just how they think and where they clash.",
    zh: "经我们自己的诚实检验，这些“大师”平均≈瞎猜、还常被“啥都不做”吊打——所以我们不卖“准”，只让你看他们怎么想、在哪儿吵。",
  },
  // C 数据洞察
  "tab.insight": { en: "Data insight", zh: "数据洞察" },
  "gap.title": {
    en: "Real-time perception vs hindsight",
    zh: "实时认知 vs 事后真相",
  },
  "gap.sub": {
    en: "US macro: first-print vs today's revised — systematic divergence. Research data, not a signal.",
    zh: "美国宏观：当时发布值 vs 今天修订值 的系统性背离。研究数据，非信号。",
  },
  "gap.tierA": {
    en: "Magnitude-credible (yoy, rebasing-invariant)",
    zh: "量级可信（yoy，换基不变）",
  },
  "gap.tierB": {
    en: "Own units — do NOT compare across series",
    zh: "各自原单位 —— 不可跨序列比大小",
  },
  "gap.tierC": {
    en: "Excluded (unit/rebasing confusion or too few samples)",
    zh: "排除（单位/换基混淆或样本过薄，不作修订幅度用）",
  },
  "gap.mean": { en: "avg |gap|", zh: "平均|差|" },
  "gap.max": { en: "max", zh: "最大" },
  "gap.cov": { en: "coverage from", zh: "覆盖起" },
  "gap.boundary": {
    en: "Honesty limits — inseparable from the data",
    zh: "诚实边界 —— 与数据不可拆",
  },
  "gap.loading": { en: "Loading…", zh: "加载中…" },
  // 事后诸葛亮（Then vs Now）
  "tab.thenVsNow": { en: "📰 Then vs Now", zh: "📰 当时 vs 事后" },
  "tvn.pickanchor": { en: "Pick a historical moment", zh: "选个历史时点看" },
  "tvn.pass1": {
    en: "With first-print data (Pass 1)",
    zh: "用「当时第一次公布」的数据",
  },
  "tvn.pass2": {
    en: "With today's revised data (Pass 2)",
    zh: "用「今天修订后」的数据",
  },
  "tvn.actual": { en: "Actual:", zh: "实际后来：" },
  "tvn.rationalize": { en: "Let them rationalize", zh: "让他圆场一下" },
  "tvn.gotit": { en: "Got it right", zh: "猜对了，无需圆场" },
  "tvn.takeaway": {
    en: "👉 Economists can only rationalize after the fact — that's the point.",
    zh: "👉 经济学家都是事后才能自圆其说——这就是重点。",
  },
  "tvn.dataEffect": {
    en: "⚡ How the data revision changed their calls",
    zh: "⚡ 数据修订对判断的影响",
  },
  "tvn.flipsCount": {
    en: "{n}/{tot} schools changed their call when the data was updated",
    zh: "数据一换，{tot} 派里有 {n} 派改了判断",
  },
  "tvn.flipped": { en: "FLIPPED", zh: "翻了" },
  "tvn.unchanged": { en: "same", zh: "没变" },
  "tvn.vintageCol": { en: "with first-print data", zh: "当时第一次公布的数据" },
  "tvn.revisedCol": { en: "with today's revised data", zh: "今天修订过的数据" },
  "tvn.dataEffectNote": {
    en: "👉 Same day, different data → different reasoning. That's what 'hindsight bias' looks like — and why economists can only rationalize after the fact.",
    zh: "👉 同一天，喂当时数 vs 喂今天的数，他们想得就不一样——这就是「事后诸葛亮」的活演示。",
  },
  "tvn.up": { en: "👍", zh: "👍" },
  "tvn.down": { en: "👎", zh: "👎" },
  // Fed 动作
  "act.hike": { en: "hike", zh: "加息" },
  "act.cut": { en: "cut", zh: "降息" },
  "act.hold": { en: "hold", zh: "按兵不动" },
  // 标的
  "t.xau": { en: "Gold XAU/USD", zh: "黄金 XAU/USD" },
  "t.fx-jpy": { en: "USD/JPY", zh: "美元兑日元 USD/JPY" },
  "t.fx-cnh": { en: "USD/CNH", zh: "美元兑人民币 USD/CNH" },
  "t.oil": { en: "Crude oil WTI", zh: "原油 WTI" },
  "t.copper": { en: "Copper", zh: "铜 COPPER" },
  "t.us2y": { en: "US 2Y yield", zh: "美债 2Y" },
  "t.us10y": { en: "US 10Y yield", zh: "美债 10Y" },
  "t.dxy": { en: "Dollar index DXY", zh: "美元指数 DXY" },
  "t.fed": { en: "Fed funds decision", zh: "Fed 利率决议" },
};

type Ctx = { lang: Lang; setLang: (l: Lang) => void };
const LangCtx = createContext<Ctx>({ lang: "en", setLang: () => {} });

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  useEffect(() => {
    const saved = localStorage.getItem(KEY) as Lang | null;
    if (saved === "en" || saved === "zh") setLangState(saved);
  }, []);
  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem(KEY, l);
  };
  return createElement(LangCtx.Provider, { value: { lang, setLang } }, children);
}

export function useT() {
  const { lang, setLang } = useContext(LangCtx);
  const t = (key: string, vars?: Record<string, string | number>) => {
    let s = STR[key]?.[lang] ?? key;
    if (vars)
      for (const k in vars) s = s.replace(`{${k}}`, String(vars[k]));
    return s;
  };
  return { lang, setLang, t };
}
