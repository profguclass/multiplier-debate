"""
Streamlit teaching app: one shock, three schools of macroeconomics. Compares the RBC, New Keynesian and
post-Keynesian models under common settings: where they agree, where they differ, and which component makes the
difference. Layout after the Fiscal Policy PBL Simulator 2.0.

Runs in the browser via stlite: build the site with  python build_stlite.py
"""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from plotly.subplots import make_subplots

import appendix
from schools import DEFAULTS, HORIZONS, SCHOOLS, multipliers, responses, similarity, solve, swaps_for

# Language: chosen at the top of the Control Panel and kept in the URL (?lang=ko).
LANGS = {"en": "English", "ko": "한국어"}
if "lang" not in st.session_state:
    st.session_state["lang"] = "ko" if st.query_params.get("lang") == "ko" else "en"
KO = st.session_state["lang"] == "ko"


def L(en, ko):
    return ko if KO else en


TITLE = L("Schools of Macroeconomics Simulator", "거시경제학파 비교 시뮬레이터")
st.set_page_config(page_title=TITLE, page_icon="\U0001F3DB️", layout="wide")
if st.query_params.get("view") == "appendix":
    appendix.render(KO)
    st.stop()

# --------------------------------------------------------------------------
# Names, units and colors
# --------------------------------------------------------------------------
NAMES = {"RBC": "RBC", "NK": "NK", "NK+ROT": L("NK + rule of thumb", "NK + 주먹구구 가계"),
         "PK1": "PK1", "PK2": "PK2", "PK3": "PK3"}
LONG = {"RBC": L("RBC: real business cycle", "RBC: 실물경기변동"),
        "NK": L("NK: New Keynesian", "NK: 뉴케인지언"),
        "NK+ROT": L("NK + rule-of-thumb households", "NK + 주먹구구(rule-of-thumb) 가계"),
        "PK1": L("PK1: post-Keynesian, demand-led output", "PK1: 포스트케인지언, 수요주도 생산"),
        "PK2": L("PK2: PK1 + accelerator investment", "PK2: PK1 + 가속도 투자"),
        "PK3": L("PK3: PK2 + credit and defaults", "PK3: PK2 + 신용과 채무불이행")}
STYLE = {"RBC": ("#868d96", "solid"), "NK": ("#2a78d6", "dash"), "NK+ROT": ("#1baf7a", "dot"),
         "PK1": ("#eda100", "dashdot"), "PK2": ("#eb6834", "solid"), "PK3": ("#6250d6", "dash")}
OF_Y, PP = L("% of output", "산출량 대비 %"), L("annual %p", "연율 %p")
VARS = {"y": L(f"Output Y ({OF_Y})", f"산출량 Y ({OF_Y})"),
        "c": L(f"Consumption C ({OF_Y})", f"소비 C ({OF_Y})"),
        "inve": L(f"Investment I ({OF_Y})", f"투자 I ({OF_Y})"),
        "g": L(f"Government purchases G ({OF_Y})", f"정부구매 G ({OF_Y})"),
        "h": L("Hours H (%)", "노동시간 H (%)"),
        "w": L("Real wage w (%)", "실질임금 w (%)"),
        "pi": L(f"Inflation π ({PP})", f"인플레이션 π ({PP})"),
        "R": L(f"Nominal interest rate R ({PP})", f"명목이자율 R ({PP})"),
        "real": L(f"Real interest rate ({PP})", f"실질이자율 ({PP})"),
        "b": L("Public debt B (% of annual output)", "정부부채 B (연간 산출량 대비 %)")}
COMPARED = ("y", "c", "inve", "h", "w", "pi", "real")   # variables in the similarity score
SHOCKS = {"g": L("Government spending", "정부지출"), "tfp": L("Productivity", "생산성"),
          "mon": L("Monetary policy", "통화정책"), "thrift": L("Thrift", "절약")}
# size control of each shock: label, default (the size used in the paper), bound, step
SIZE = {"g": (L("B2. Size (% of government purchases)", "B2. 크기 (정부구매 대비 %)"), 10.0, 20.0, 1.0),
        "tfp": (L("B2. Size (% of productivity)", "B2. 크기 (생산성 대비 %)"), 1.0, 3.0, 0.25),
        "mon": (L("B2. Size (policy rate, annual %p)", "B2. 크기 (정책금리, 연율 %p)"), 1.0, 3.0, 0.25),
        "thrift": (L("B2. Size (% less weight on consuming now)", "B2. 크기 (현재 소비 가중치 감소 %)"), 10.0, 20.0, 1.0)}
SWAP_NAMES = {"sticky": L("sticky prices and wages", "경직적 가격과 임금"),
              "rot": L("rule-of-thumb households", "주먹구구 가계"),
              "accelerator": L("accelerator investment", "가속도 투자"),
              "credit": L("credit and defaults", "신용과 채무불이행"),
              "current_demand": L("output meets current demand", "생산이 현재 수요를 충족"),
              "optimizing": L("workers consume like savers", "노동자가 저축자처럼 소비")}

# --------------------------------------------------------------------------
# Sidebar: the Control Panel
# --------------------------------------------------------------------------
st.session_state.setdefault("reset_version", 0)


def wkey(name):
    """Widget key with the reset counter: Reset remounts every widget at its default."""
    return f"{name}_{st.session_state['reset_version']}"


def dflt(name, default):
    """A widget's starting value: its value before the last language switch, if any."""
    return st.session_state.get("carry", {}).get(name, default)


def switch_language():
    st.query_params["lang"] = st.session_state["lang"]
    tail = f"_{st.session_state['reset_version']}"
    st.session_state["carry"] = {k[:-len(tail)]: v for k, v in st.session_state.items()
                                 if isinstance(k, str) and k.endswith(tail)}
    st.session_state["reset_version"] += 1


st.sidebar.markdown("""<style>
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top: 0; padding-bottom: 1rem;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: 0.4rem;}
section[data-testid="stSidebar"] h2 {font-size: 1.25rem; line-height: 1.3; padding: 0 0 0.2rem; margin: 0; text-align: center;}
section[data-testid="stSidebar"] h3 {font-size: 1rem; line-height: 1.3; padding: 0.4rem 0 0.1rem; margin: 0;}
section[data-testid="stSidebar"] [data-testid="stHeading"] [data-testid="stMarkdownContainer"] {margin-bottom: 0;}
section[data-testid="stSidebar"] [data-testid="stSliderTickBar"] {display: none;}
section[data-testid="stSidebar"] .stButton button {min-height: 2.1rem; padding: 0.1rem 0.3rem; white-space: nowrap;}
@media (forced-colors: active) {  /* Windows high-contrast mode removes the colors that show the selection */
  [data-testid="stRadio"] label:has(input:checked) p {font-weight: 700; text-decoration: underline;}
  [role="slider"] {outline: 2px solid;}
  [role="tab"][aria-selected="true"] p {font-weight: 700; text-decoration: underline;}
}
</style>""", unsafe_allow_html=True)
st.sidebar.header(L("Control Panel", "제어판"))
st.sidebar.radio("Language / 언어", list(LANGS), format_func=LANGS.get, horizontal=True, key="lang",
                 on_change=switch_language, label_visibility="collapsed")
col1, col2 = st.sidebar.columns(2)
if col1.button(L("↺ Reset", "↺ 초기화"), use_container_width=True,
               help=L("Return to the paper's settings", "논문의 설정으로 되돌립니다")):
    st.session_state["reset_version"] += 1
    st.session_state.pop("applied", None)
    st.session_state.pop("carry", None)
    st.rerun()
run_clicked = col2.button(L("▶ Run", "▶ 실행"), type="primary", use_container_width=True,
                          help=L("Solve the models with these settings", "이 설정으로 모형을 풉니다"))
run_note = st.sidebar.empty()

st.sidebar.subheader(L("A. Schools", "A. 학파"))
box = st.sidebar.container(border=True)
chosen = [k for k in SCHOOLS if box.checkbox(LONG[k], dflt(f"on_{k}", k in ("RBC", "NK", "PK1", "PK2")),
                                             key=wkey(f"on_{k}"))]

st.sidebar.subheader(L("B. The shock", "B. 충격"))
box = st.sidebar.container(border=True)
shock = box.selectbox(L("B1. Kind of shock", "B1. 충격의 종류"), list(SHOCKS), format_func=SHOCKS.get,
                      index=list(SHOCKS).index(dflt("shock", "g")), key=wkey("shock"), help=L(
    "**Government spending**: purchases rise, financed by debt. **Productivity**: the same inputs make more goods. "
    "**Monetary policy**: the central bank raises its interest rate above its rule for one quarter. **Thrift**: "
    "households value consuming today less and want to save more.",
    "**정부지출**: 정부구매가 늘고 국채로 조달합니다. **생산성**: 같은 투입으로 더 많은 재화를 만듭니다. "
    "**통화정책**: 중앙은행이 한 분기 동안 준칙보다 금리를 높입니다. **절약**: 가계가 현재 소비의 가치를 낮게 "
    "평가하여 더 저축하려 합니다."))
size_label, size0, bound, step = SIZE[shock]
size = box.number_input(size_label, -bound, bound, dflt(f"size_{shock}", size0), step, key=wkey(f"size_{shock}"),
                        help=L("Negative values reverse the shock. The models are linear, so doubling the size doubles "
                               "every response and leaves multipliers unchanged.",
                               "음수이면 충격이 반대 방향입니다. 모형이 선형이므로 크기를 두 배로 하면 모든 반응이 두 배가 "
                               "되고 승수는 변하지 않습니다."))
rho_g = DEFAULTS["rho_g"]
if shock == "g":
    rho_g = box.slider(L("B3. Persistence per quarter", "B3. 분기당 지속성"), 0.0, 0.95, dflt("rho_g", rho_g), 0.05,
                       key=wkey("rho_g"), help=L(
        "The share of the rise in spending that remains one quarter later, before the debt rule acts. The other "
        "shocks' persistence is fixed at 0.9; the monetary shock lasts through the rule's smoothing.",
        "부채 준칙이 작용하기 전, 지출 증가분 중 한 분기 뒤에 남는 비율입니다. 다른 충격의 지속성은 0.9로 고정되며, "
        "통화정책 충격은 금리 준칙의 평활화를 통해 지속됩니다."))

st.sidebar.subheader(L("C. Policy rules", "C. 정책 준칙"))
box = st.sidebar.container(border=True)
fiscal = box.radio(L("C1. What stabilizes public debt", "C1. 정부부채를 안정시키는 수단"), ["spending", "taxes"],
                   index=["spending", "taxes"].index(dflt("fiscal", "spending")), horizontal=True, key=wkey("fiscal"),
                   format_func=lambda x: {"spending": L("Spending cuts", "지출 삭감"),
                                          "taxes": L("Lump-sum taxes", "정액세")}[x], help=L(
    "Spending cuts: purchases fall as debt rises, so a spending increase is later partly reversed. Lump-sum taxes: "
    "purchases follow their own path and taxes repay the debt.",
    "지출 삭감: 부채가 늘면 정부구매가 줄어, 지출 증가가 나중에 일부 되돌려집니다. 정액세: 정부구매는 정해진 경로를 "
    "따르고 세금으로 부채를 갚습니다."))
monetary = box.radio(L("C2. Interest-rate rule", "C2. 금리 준칙"), ["own", "common"],
                     index=["own", "common"].index(dflt("monetary", "own")), horizontal=True, key=wkey("monetary"),
                     format_func=lambda x: {"own": L("Each school's own", "학파별 준칙"),
                                            "common": L("One common rule", "공통 준칙")}[x], help=L(
    "Each school's own: RBC has constant prices and no policy rate; NK responds to inflation (1.5) and output "
    "(0.125); PK responds to inflation (1.8). One common rule: every school responds only to inflation, with the "
    "coefficient in C3. A monetary shock always uses the common rule, because RBC has no policy rate without it.",
    "학파별 준칙: RBC는 물가가 일정하고 정책금리가 없습니다. NK는 인플레이션(1.5)과 산출량(0.125)에, PK는 인플레이션"
    "(1.8)에 반응합니다. 공통 준칙: 모든 학파가 C3의 계수로 인플레이션에만 반응합니다. 공통 준칙이 없으면 RBC에 "
    "정책금리가 없으므로 통화정책 충격에는 항상 공통 준칙을 씁니다."))
phi_pi = DEFAULTS["phi_pi"]
if monetary == "common" or shock == "mon":
    phi_pi = box.slider(L("C3. Response to inflation", "C3. 인플레이션에 대한 반응"), 1.1, 3.0, dflt("phi_pi", phi_pi),
                        0.1, key=wkey("phi_pi"))

st.sidebar.subheader(L("D. Behavior", "D. 행태"))
box = st.sidebar.container(border=True)
theta = box.slider(L("D1. Consumption habits, θ (all)", "D1. 소비 습관, θ (모두)"), 0.0, 0.95,
                   dflt("theta", DEFAULTS["theta"]), 0.05, key=wkey("theta"),
                   help=L("How strongly forward-looking households resist changing consumption quickly. 0.9 is the "
                          "original code's value; 0.65 is closer to published estimates (paper, Section 12.1). PK2 and "
                          "PK3 have no stable solution near the top of the range.",
                          "앞을 내다보는 가계가 소비를 빠르게 바꾸지 않으려는 정도입니다. 0.9는 원래 코드의 값이고, 0.65는 "
                          "기존 추정치에 더 가깝습니다(논문 12.1절). 값이 아주 높으면 PK2와 PK3에는 안정적인 해가 없습니다."))
varphi = box.slider(L("D2. Labor-supply elasticity, φ (RBC, NK)", "D2. 노동공급 탄력성, φ (RBC, NK)"), 0.1, 4.0,
                    dflt("varphi", DEFAULTS["varphi"]), 0.1, key=wkey("varphi"),
                    help=L("Not used in PK, where firms decide how many hours are worked.",
                           "PK에서는 기업이 노동시간을 정하므로 쓰이지 않습니다."))
sticky = box.slider(L("D3. Price and wage stickiness (NK)", "D3. 가격과 임금의 경직성 (NK)"), 0.0, 0.9,
                    dflt("sticky", DEFAULTS["sticky"]), 0.05, key=wkey("sticky"),
                    help=L("The share of prices and wages that cannot be reset in a quarter.",
                           "한 분기에 다시 정할 수 없는 가격과 임금의 비율입니다."))
omega = box.slider(L("D4. Rule-of-thumb share, ω (NK + rule of thumb)", "D4. 주먹구구 가계의 비중, ω"), 0.05, 0.5,
                   dflt("omega", DEFAULTS["omega"]), 0.05, key=wkey("omega"),
                   help=L("The share of households that spend their current after-tax wages.",
                          "현재의 세후 임금을 모두 쓰는 가계의 비중입니다."))
elas_u = box.slider(L("D5. Accelerator strength (PK2, PK3)", "D5. 가속도의 세기 (PK2, PK3)"), 0.5, 4.0,
                    dflt("elas_u", DEFAULTS["elas_u"]), 0.1, key=wkey("elas_u"), format="%.2f",
                    help=L("The % rise in the investment rate when capacity utilization rises by 1%. Also used when S4 "
                           "adds the accelerator to another school.",
                           "가동률이 1% 오를 때 투자율이 오르는 %입니다. S4에서 다른 학파에 가속도 원리를 더할 때도 쓰입니다."))

# Results use the settings last applied with Run.
current = dict(chosen=chosen, shock=shock, size=size, scale=size / size0, fiscal=fiscal, monetary=monetary,
               rho_g=rho_g, phi_pi=phi_pi, theta=theta, varphi=varphi, sticky=sticky, omega=omega, elas_u=elas_u)
if run_clicked or "applied" not in st.session_state:
    st.session_state["applied"] = current
A = st.session_state["applied"]
if A != current:
    run_note.warning(L("Settings changed. Click **▶ Run** to update the results.",
                       "설정이 바뀌었습니다. 결과를 갱신하려면 **▶ 실행**을 누르세요."))
shock, common = A["shock"], A["monetary"] == "common" or A["shock"] == "mon"
SETTINGS = dict(tax_rule=A["fiscal"] == "taxes", common_rule=common,
                **{k: A[k] for k in ("rho_g", "phi_pi", "theta", "varphi", "sticky", "omega", "elas_u")})


# --------------------------------------------------------------------------
# Solve
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=L("Solving the models...", "모형을 푸는 중..."), max_entries=300)
def run(parts, settings, shock, scale):
    """(responses, multipliers or None, None), or (None, None, reason) if the model has no unique stable path."""
    try:
        v = solve(set(parts), dict(settings))
    except (RuntimeError, ValueError) as err:
        return None, None, str(err)
    r = responses(v, shock, scale)
    return r, multipliers(r, v.p["R"]) if shock == "g" else None, None


def run_parts(parts):
    return run(tuple(sorted(parts)), tuple(sorted(SETTINGS.items())), shock, A["scale"])


st.title(TITLE)
st.caption(L("RBC, New Keynesian and post-Keynesian models under one shock · Prof. Dr. Gyun Cheol Gu",
             "하나의 충격, 세 학파: RBC, 뉴케인지언, 포스트케인지언 · 구균철 교수"))
if len(A["chosen"]) < 2:
    st.info(L("Choose at least two schools in item A, then click ▶ Run.", "항목 A에서 학파를 둘 이상 고르고 ▶ 실행을 누르세요."))
    st.stop()
if A["size"] == 0:
    st.info(L("The shock's size (item B2) is 0, so nothing happens. Change it, then click ▶ Run.",
              "충격의 크기(항목 B2)가 0이므로 아무 일도 일어나지 않습니다. 값을 바꾸고 ▶ 실행을 누르세요."))
    st.stop()

results = {k: run_parts(SCHOOLS[k]) for k in A["chosen"]}
NO_PATH = L(
    "has no unique stable path at these settings, so it is left out. In PK2 and PK3 this usually means that "
    "investment and demand feed on each other: more demand raises utilization, which raises investment, which raises "
    "demand again. With a strong accelerator, strong habits, a very persistent shock or a strong response to "
    "inflation, the swings grow instead of dying out. Lower the accelerator (D5), habits (D1) or persistence (B3), or "
    "let lump-sum taxes stabilize the debt (C1).",
    "은(는) 이 설정에서 유일한 안정 경로가 없어 제외했습니다. PK2와 PK3에서는 대개 투자와 수요가 서로를 키운다는 "
    "뜻입니다. 수요가 늘면 가동률이 올라 투자가 늘고, 다시 수요가 늘어납니다. 가속도나 습관이 강하거나, 충격이 매우 "
    "오래가거나, 금리가 인플레이션에 강하게 반응하면 진동이 줄지 않고 커집니다. 가속도(D5), 습관(D1), 지속성(B3)을 "
    "낮추거나 정액세로 부채를 안정시키세요(C1).")
for k, res in results.items():
    if res[2]:
        st.warning(f"⚠️ **{NAMES[k]}** {NO_PATH}")
R = {k: res[0] for k, res in results.items() if res[0] is not None}
if len(R) < 2:
    st.stop()
keys = list(R)


def names(ks):
    return ", ".join(NAMES[k] for k in ks)


# --------------------------------------------------------------------------
# What is being compared
# --------------------------------------------------------------------------
st.subheader(L("What Is Being Compared", "무엇을 비교하는가"))
unit = {"g": "%", "tfp": "%", "mon": "%p", "thrift": "%"}[shock]
st.markdown(L(
    f"**The same shock hits every school:** {SHOCKS[shock].lower()}, {A['size']:+g}{unit}"
    + (f", persistence {A['rho_g']:g}" if shock == "g" else "") + ". "
    f"**Policy:** {'lump-sum taxes stabilize' if SETTINGS['tax_rule'] else 'spending cuts stabilize'} the debt; "
    + (f"one common interest-rate rule (response to inflation {A['phi_pi']:g})." if common else
       "each school keeps its own interest-rate rule."),
    f"**모든 학파에 같은 충격을 줍니다:** {SHOCKS[shock]}, {A['size']:+g}{unit}"
    + (f", 지속성 {A['rho_g']:g}" if shock == "g" else "") + ". "
    f"**정책:** {'정액세' if SETTINGS['tax_rule'] else '지출 삭감'}으로 부채를 안정시키고, "
    + (f"공통 금리 준칙(인플레이션 반응 {A['phi_pi']:g})을 씁니다." if common else "학파마다 자신의 금리 준칙을 씁니다.")))


def component_table():
    """What each school assumes, row by row; cells that differ from the first school are highlighted."""
    def row(en, ko, f):
        return L(en, ko), [f(k, SCHOOLS[k]) for k in keys]
    pk = lambda c: "demand" in c
    rows = [
        row("Capital, production function, public sector", "자본, 생산함수, 정부부문", lambda k, c: L("same", "같음")),
        row("What sets output", "산출량을 정하는 것", lambda k, c:
            L("Demand of last quarter; firms adjust gradually", "지난 분기의 수요, 기업이 점진적으로 조정") if pk(c) else
            L("Demand of this quarter, at sticky prices", "이번 분기의 수요, 경직적 가격") if "sticky" in c else
            L("Supply: labor and capital fully used", "공급: 노동과 자본의 완전 이용")),
        row("What sets hours", "노동시간을 정하는 것", lambda k, c:
            L("Firms' need for workers; some stay unemployed", "기업의 필요 인력, 일부는 실업") if pk(c) else
            L("Firms' demand at sticky wages", "경직적 임금에서의 노동수요") if "sticky" in c else
            L("Households' choice at the market wage", "시장임금에서 가계의 선택")),
        row("Who consumes", "소비하는 사람", lambda k, c:
            L("Workers who follow income + forward-looking savers", "소득을 따르는 노동자 + 앞을 보는 저축자") if pk(c) else
            L("Forward-looking households + some who spend current wages", "앞을 보는 가계 + 현재 임금을 쓰는 가계")
            if "rot" in c else L("Forward-looking households", "앞을 보는 가계")),
        row("What sets investment", "투자를 정하는 것", lambda k, c:
            L("Accelerator: past sales and profits", "가속도 원리: 과거의 판매와 이윤") if "accelerator" in c else
            L("Tobin's q: expected returns and interest", "토빈의 q: 기대 수익과 이자율")),
        row("What sets inflation", "인플레이션을 정하는 것", lambda k, c:
            L("Unemployment and past inflation", "실업과 과거의 인플레이션") if pk(c) else
            L("Expected costs of price setters", "가격 설정자의 예상 비용") if "sticky" in c else
            L("The policy rule; prices are flexible", "정책 준칙, 가격은 신축적") if common else
            L("Nothing: prices are constant", "없음: 물가가 일정")),
        row("Credit", "신용", lambda k, c: L("Workers borrow and may default", "노동자가 빌리고 채무불이행 가능")
            if "credit" in c else L("None", "없음"))]
    head = "".join(f"<th style='border-bottom:3px solid {STYLE[k][0]}'>{NAMES[k]}</th>" for k in keys)
    body = "".join(f"<tr><td class='item'>{item}</td>" + "".join(
        f"<td class='{'diff' if c != cells[0] else ''}'>{'≠ ' if c != cells[0] else ''}{c}</td>" for c in cells) + "</tr>"
        for item, cells in rows)
    st.markdown(
        "<style>.cmp{width:100%;border-collapse:collapse;font-size:0.92rem;}.cmp th,.cmp td{padding:0.35rem 0.6rem;"
        "text-align:center;}.cmp .item{text-align:left;font-weight:600;}.cmp td.diff{background:rgba(255,170,0,0.22);"
        "font-weight:600;}"
        f"</style><table class='cmp'><tr><th class='item'></th>{head}</tr>{body}</table>", unsafe_allow_html=True)
    st.caption(L(f"Cells marked ≠ differ from {NAMES[keys[0]]}, the first school shown.",
                 f"≠ 표시가 있는 칸은 첫 번째 학파인 {NAMES[keys[0]]}와 다른 가정입니다."))


component_table()
st.info(L("**What this page shows.** **S1** lists where the schools agree and disagree, and scores how similar each "
          "pair is. **S2** follows each variable quarter by quarter. **S3** compares government-spending multipliers. "
          "**S4** changes one component of one school at a time, to see what makes the difference.",
          "**이 페이지가 보여 주는 것.** **S1**은 학파들이 어디에서 일치하고 어디에서 다른지 정리하고 학파 쌍마다 유사도를 "
          "매깁니다. **S2**는 각 변수를 분기별로 따라갑니다. **S3**은 정부지출 승수를 비교합니다. **S4**는 한 학파의 "
          "구성요소를 하나씩 바꾸어 무엇이 차이를 만드는지 봅니다."))

# --------------------------------------------------------------------------
# S1. Similarities and differences
# --------------------------------------------------------------------------
st.subheader(L("S1. Similarities and Differences", "S1. 유사점과 차이점"))
n = st.radio(L("Average over the first", "평균을 내는 기간"), HORIZONS, index=1, horizontal=True, key="horizon",
             format_func=lambda h: L(f"{h} quarters", f"{h}분기"))
SMALL = 0.005    # responses that round to 0.00 count as "no change"
avg = pd.DataFrame({k: R[k].iloc[:n].mean() for k in keys})
sign = avg.map(lambda x: 0 if abs(x) < SMALL else int(np.sign(x)))


def verdict(x):
    s = set(sign.loc[x])
    if s == {1}:
        return L("▲ All rise", "▲ 모두 증가")
    if s == {-1}:
        return L("▼ All fall", "▼ 모두 감소")
    if s == {0}:
        return L("• No change", "• 변화 없음")
    return L("⇅ They differ", "⇅ 서로 다름") if {1, -1} <= s else L("◐ Some do not respond", "◐ 일부는 반응 없음")


AGREE, SPREAD, VAR = L("Direction", "방향"), L("Largest gap", "최대 차이"), L("Variable", "변수")
table = pd.DataFrame({VAR: [VARS[x] for x in VARS], **{NAMES[k]: [avg.loc[x, k] for x in VARS] for k in keys},
                      AGREE: [verdict(x) for x in VARS],
                      SPREAD: [avg.loc[x].max() - avg.loc[x].min() for x in VARS]})
short = {x: v.rsplit(" (", 1)[0] for x, v in VARS.items()}
same = [short[x] for x in COMPARED if len(set(sign.loc[x])) == 1]
split = [short[x] for x in COMPARED if {1, -1} <= set(sign.loc[x])]
pairs = {(a, b): similarity(R[a], R[b], COMPARED, n) for a, b in combinations(keys, 2)}
(a1, b1), (a2, b2) = max(pairs, key=pairs.get), min(pairs, key=pairs.get)
none = L("none", "없음")
c1, c2 = st.columns(2)
c1.success(L(f"**Similarities.** All schools move in the same direction: {', '.join(same) or none}. "
             f"The most similar pair is **{NAMES[a1]} and {NAMES[b1]}** ({pairs[a1, b1]:.0f} out of 100).",
             f"**유사점.** 모든 학파가 같은 방향인 변수: {', '.join(same) or none}. 가장 비슷한 쌍은 "
             f"**{NAMES[a1]}와 {NAMES[b1]}**입니다(100점 만점에 {pairs[a1, b1]:.0f}점)."))
c2.warning(L(f"**Differences.** Schools move in opposite directions: {', '.join(split) or none}. "
             f"The least similar pair is **{NAMES[a2]} and {NAMES[b2]}** ({pairs[a2, b2]:.0f} out of 100).",
             f"**차이점.** 학파들이 반대 방향인 변수: {', '.join(split) or none}. 가장 다른 쌍은 "
             f"**{NAMES[a2]}와 {NAMES[b2]}**입니다(100점 만점에 {pairs[a2, b2]:.0f}점)."))
st.dataframe(table, hide_index=True, use_container_width=True, column_config={
    col: st.column_config.NumberColumn(format="%.2f") for col in [NAMES[k] for k in keys] + [SPREAD]})
st.caption(L(f"Average change from the steady state over the first {n} quarters. Changes smaller than {SMALL} count as "
             "no change. An average can hide a change of direction within the period: see S2.",
             f"처음 {n}분기 동안 정상상태로부터의 평균 변화입니다. {SMALL}보다 작은 변화는 변화 없음으로 봅니다. 평균은 "
             "기간 안에서 방향이 바뀌는 것을 가릴 수 있으니 S2를 함께 보세요."))

matrix = [[100.0 if a == b else pairs[(a, b) if (a, b) in pairs else (b, a)] for b in keys] for a in keys]
labels = [NAMES[k] for k in keys]
heat = go.Figure(go.Heatmap(z=matrix, x=labels, y=labels, zmin=0, zmax=100, xgap=2, ygap=2, showscale=False,
                            text=[[f"{v:.0f}" for v in line] for line in matrix], texttemplate="%{text}",
                            colorscale=[[0, "#f3f7fc"], [1, "#86b6ef"]], textfont=dict(color="#111827", size=14),
                            hovertemplate="%{y} · %{x}: %{z:.0f}<extra></extra>"))
heat.update_yaxes(autorange="reversed")
heat.update_layout(title=L("Similarity of each pair (100 = identical)", "학파 쌍별 유사도 (100 = 동일)"),
                   height=110 + 48 * len(keys), margin=dict(t=50, b=20))
st.plotly_chart(heat, use_container_width=True, key="heat")
st.caption(L("The score compares the paths of " + ", ".join(short[x] for x in COMPARED) + f" over the first {n} "
             "quarters: 100 × (1 − Σ|a − b| / Σ(|a| + |b|)), averaged over these variables. It is 100 if two paths are "
             "identical and 0 if they never move in the same direction. It is a summary for this page, not a "
             "statistical test, and every variable counts equally however small its response.",
             "점수는 처음 " + f"{n}분기 동안 " + ", ".join(short[x] for x in COMPARED) + "의 경로를 비교합니다: "
             "100 × (1 − Σ|a − b| / Σ(|a| + |b|))을 이 변수들에 대해 평균한 값입니다. 두 경로가 같으면 100, 한 번도 같은 "
             "방향으로 움직이지 않으면 0입니다. 이 페이지를 위한 요약일 뿐 통계적 검정이 아니며, 반응이 아무리 작아도 모든 "
             "변수를 똑같이 셉니다."))

# --------------------------------------------------------------------------
# S2. Responses over time
# --------------------------------------------------------------------------
st.subheader(L("S2. Responses Quarter by Quarter", "S2. 분기별 반응"))


def panels(paths, variables, quarters):
    """One panel per variable with every path in `paths`: {label: (responses, color, dash)}."""
    rows = -(-len(variables) // 2)
    fig = make_subplots(rows=rows, cols=2, subplot_titles=[VARS[x] for x in variables], horizontal_spacing=0.1,
                        vertical_spacing=0.3 / rows)
    for i, x in enumerate(variables):
        row, col = i // 2 + 1, i % 2 + 1
        for label, (r, color, dash) in paths.items():
            fig.add_trace(go.Scatter(x=np.arange(quarters + 1), y=r[x][:quarters + 1], name=label, legendgroup=label,
                                     showlegend=i == 0, line=dict(color=color, dash=dash, width=2.2),
                                     hovertemplate="%{y:+.3f}"), row=row, col=col)
        fig.add_hline(y=0, line_color="gray", line_width=1, row=row, col=col)
        if max(np.abs(r[x][:quarters + 1]).max() for r, _, _ in paths.values()) < 1e-6:
            fig.update_yaxes(range=[-1, 1], row=row, col=col)
    fig.update_xaxes(title_text=L("Quarters after the shock", "충격 후 분기"), row=rows)
    fig.update_annotations(font_size=13)
    fig.update_layout(height=280 * rows + 90, margin=dict(t=80, b=20), hovermode="x unified",
                      legend=dict(orientation="h", y=1 + 0.28 / rows, x=0))
    return fig


quarters = st.slider(L("Quarters to display", "표시할 분기 수"), 8, 80, 32, 4, key="quarters")
lines = {NAMES[k]: (R[k], *STYLE[k]) for k in keys}
tabs = {L("Goods market", "생산물시장"): ("y", "c", "inve", "g"),
        L("Labor market", "노동시장"): ("h", "w"),
        L("Prices and interest rates", "물가와 이자율"): ("pi", "R", "real"),
        L("Public debt", "정부부채"): ("b", "g")}
for tab, (label, variables) in zip(st.tabs(list(tabs)), tabs.items()):
    with tab:
        st.plotly_chart(panels(lines, variables, quarters), use_container_width=True, key=f"s2_{label}")
st.caption(L("Changes from each model's own steady state. In PK the output line starts at zero because firms plan "
             "production from last quarter's demand.",
             "각 모형의 정상상태로부터의 변화입니다. PK에서는 기업이 지난 분기의 수요를 보고 생산을 계획하므로 산출량이 0에서 "
             "출발합니다."))

# --------------------------------------------------------------------------
# S3. Multipliers
# --------------------------------------------------------------------------
st.subheader(L("S3. Multiplier Effect of Government Spending", "S3. 정부지출의 승수효과"))
if shock != "g":
    st.info(L("Multipliers need a government-spending shock (item B1).", "승수를 보려면 정부지출 충격(항목 B1)을 고르세요."))
else:
    st.write(L("The change in output per dollar of extra government purchases: on impact, and added up over the "
               "following quarters in present value.",
               "정부구매가 1원 늘 때 산출량의 변화입니다. 충격 시점의 값과, 이후 분기까지 현재가치로 누적한 값입니다."))
    mult = {k: results[k][1] for k in keys}
    head = {0: L("On impact", "충격 시점"), **{h: L(f"{h} quarters", f"{h}분기") for h in HORIZONS}}
    st.dataframe(pd.DataFrame({L("School", "학파"): [LONG[k] for k in keys],
                               **{head[h]: [mult[k][h] for k in keys] for h in head}}),
                 hide_index=True, use_container_width=True,
                 column_config={v: st.column_config.NumberColumn(format="%.2f") for v in head.values()})
    fig = go.Figure([go.Scatter(x=list(head.values()), y=[mult[k][h] for h in head], name=NAMES[k],
                                mode="lines+markers", line=dict(color=STYLE[k][0], dash=STYLE[k][1], width=2.2),
                                marker=dict(size=8), hovertemplate="%{y:.2f}") for k in keys])
    fig.add_hline(y=1, line_dash="dot", line_color="gray")
    fig.update_layout(yaxis_title="ΔY / ΔG", height=380, margin=dict(t=30, b=20), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True, key="s3")
    st.caption(L("Above the dotted line, a dollar of spending raises output by more than a dollar. A missing value means "
                 "that later spending cuts have already offset at least half of the extra spending, so the ratio no "
                 "longer says much. For the same reason, read the values at long horizons with care.",
                 "점선 위에서는 지출 1원이 산출량을 1원보다 많이 늘립니다. 값이 비어 있으면 나중의 지출 삭감이 추가 지출의 절반 "
                 "이상을 이미 상쇄하여 비율의 의미가 약해졌다는 뜻입니다. 같은 이유로 긴 기간의 값은 주의해서 읽으세요."))

# --------------------------------------------------------------------------
# S4. One component at a time
# --------------------------------------------------------------------------
st.subheader(L("S4. Which Component Makes the Difference?", "S4. 어떤 구성요소가 차이를 만드는가?"))
st.write(L("Start from one school, switch components on or off, and see how close it comes to another school. Results "
           "here update at once, with the settings last applied with ▶ Run.",
           "한 학파에서 출발해 구성요소를 켜거나 끄고, 다른 학파에 얼마나 가까워지는지 보세요. 여기의 결과는 마지막으로 "
           "▶ 실행한 설정으로 바로 갱신됩니다."))
c1, c2 = st.columns(2)
start = c1.selectbox(L("Start from", "출발 학파"), list(SCHOOLS), format_func=LONG.get, key="s4_start")
target = c2.selectbox(L("Compare with", "비교 학파"), [k for k in SCHOOLS if k != start], format_func=LONG.get,
                      index=3 if start == "RBC" else 0, key=f"s4_target_{start}")
st.markdown(L("Components of the new model:", "새 모형의 구성요소:"))
options = swaps_for(start)
parts = set(SCHOOLS[start]) - set(options)
for col, o in zip(st.columns(len(options)), options):
    name = SWAP_NAMES[o][:1].upper() + SWAP_NAMES[o][1:]
    if col.checkbox(name, (o in SCHOOLS[start]) != (start == "RBC" and o == "accelerator"), key=f"s4_{start}_{o}"):
        parts.add(o)
base, new, goal = run_parts(SCHOOLS[start]), run_parts(parts), run_parts(SCHOOLS[target])
changes = [("+ " if o in parts else "− ") + SWAP_NAMES[o] for o in options if (o in parts) != (o in SCHOOLS[start])]
new_name = f"{NAMES[start]} " + ", ".join(changes)
failed = [name for name, res in ((NAMES[start], base), (new_name, new), (NAMES[target], goal)) if res[2]]
if failed:
    st.warning(f"⚠️ **{'; '.join(failed)}** {NO_PATH}")
elif not changes:
    st.info(L("Switch at least one component to see its effect.", "구성요소를 하나 이상 바꾸면 그 효과를 볼 수 있습니다."))
else:
    before, after = (similarity(m[0], goal[0], COMPARED, n) for m in (base, new))
    m1, m2 = st.columns(2)
    m1.metric(L(f"Similarity of {NAMES[start]} to {NAMES[target]}", f"{NAMES[start]}와 {NAMES[target]}의 유사도"),
              f"{before:.0f}")
    m2.metric(L("After the change", "바꾼 뒤"), f"{after:.0f}", f"{after - before:+.0f}")
    trio = {NAMES[start]: (base[0], *STYLE[start]), new_name: (new[0], "#e0399a", "dot"),
            NAMES[target]: (goal[0], *STYLE[target])}
    st.plotly_chart(panels(trio, ("y", "inve", "h", "real"), quarters), use_container_width=True, key="s4")
    st.dataframe(pd.DataFrame({VAR: [VARS[x] for x in COMPARED],
                               **{name: [r[x][:n].mean() for x in COMPARED] for name, (r, _, _) in trio.items()}}),
                 hide_index=True, use_container_width=True,
                 column_config={name: st.column_config.NumberColumn(format="%.2f") for name in trio})
    st.caption(L(f"Averages and similarity over the first {n} quarters, as chosen in S1.",
                 f"S1에서 고른 처음 {n}분기의 평균과 유사도입니다."))

# --------------------------------------------------------------------------
# Notes, Appendix, emblem
# --------------------------------------------------------------------------
st.divider()
with st.expander(L("ℹ️ Methodology notes", "ℹ️ 방법론 노트")):
    st.markdown(L("""
- **One family of models.** All schools share the RBC model's production function, taxes, debt and most of its
  calibration. NK and PK replace some of its equations. That is why differences here can be traced to components.
- **Post-Keynesian here** means the RBC model with mechanisms from Botta, Caverzasi and Russo (2025). Its savers still
  look ahead, so it is a bridge between the traditions, not a full post-Keynesian model.
- **Solution.** Each model is linearized around its steady state and solved for its unique stable path
  (Blanchard-Kahn conditions, QZ decomposition). Results are most reliable for small shocks, and there is no lower
  bound on interest rates.
- **Thrift** hits all forward-looking households: everyone in RBC and NK, but only the savers in PK, who account for
  about a third of consumption. Compare its direction across schools, not its size.
- **A known weak spot.** In PK2 and PK3 a rise in the policy rate can raise output slightly, because workers spend part
  of their extra interest income and investment does not depend on the interest rate. Read this as a limit of the
  model, not a prediction.
- **These are model properties, not evidence.** The app shows what each school's assumptions imply under one
  calibration, not which school fits the data.
""", """
- **한 계열의 모형.** 모든 학파는 RBC 모형의 생산함수, 조세, 부채와 대부분의 보정값을 공유합니다. NK와 PK는 그 방정식 중
  일부를 바꾼 것입니다. 그래서 여기의 차이를 구성요소로 추적할 수 있습니다.
- **여기서 포스트케인지언**은 Botta, Caverzasi and Russo(2025)의 메커니즘을 더한 RBC 모형입니다. 저축자는 여전히 앞을
  내다보므로, 완전한 포스트케인지언 모형이 아니라 두 전통을 잇는 모형입니다.
- **풀이.** 각 모형을 정상상태 주위에서 선형화하고 유일한 안정 경로를 구합니다(Blanchard-Kahn 조건, QZ 분해). 작은 충격일수록
  결과를 믿을 수 있으며, 이자율의 하한은 없습니다.
- **절약 충격**은 앞을 내다보는 가계에 작용합니다. RBC와 NK에서는 모두이지만 PK에서는 소비의 약 3분의 1을 차지하는 저축자뿐입니다.
  학파 사이에서는 크기가 아니라 방향을 비교하세요.
- **알려진 약점.** PK2와 PK3에서는 정책금리가 오를 때 산출량이 약간 늘 수 있습니다. 노동자가 늘어난 이자소득의 일부를 쓰고 투자가
  이자율에 의존하지 않기 때문입니다. 예측이 아니라 모형의 한계로 읽으세요.
- **모형의 성질이지 증거가 아닙니다.** 이 앱은 하나의 보정 아래에서 각 학파의 가정이 뜻하는 바를 보여 줄 뿐, 어느 학파가 자료에
  맞는지를 보여 주지 않습니다.
"""))

QUERY = "?view=appendix" + ("&lang=ko" if KO else "")
components.html("""
<button id="open" style="width:100%; padding:14px; font-size:22px; font-weight:600;
  font-family:'Source Sans Pro',sans-serif; color:#fff; background:#1f6feb; border:none; border-radius:8px; cursor:pointer;">
  📖 """ + L("Appendix: The models, school by school", "부록: 학파별로 본 모형") + """ &nbsp;↗</button>
<script>
document.getElementById("open").onclick = () => {
  let url = \"""" + QUERY + """\";
  try { const u = new URL(window.parent.location.href); u.search = url; u.hash = ""; url = u.href; } catch (e) {}
  window.open(url, "schools_appendix", "popup,width=900,height=1000");
};
</script>""", height=72)
st.caption(L(f"Opens in a separate window. If nothing opens, allow pop-ups or use [this link]({QUERY}).",
             f"별도의 창으로 열립니다. 열리지 않으면 팝업을 허용하거나 [이 링크]({QUERY})를 사용하세요."))
_, middle, _ = st.columns(3)
middle.image(str(Path(__file__).parent / "kgu_emblem.png"), use_container_width=True)
