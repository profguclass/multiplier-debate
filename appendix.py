"""The Appendix: every equation, parameter and steady-state value of the models, in words and in symbols. app.py shows
it on its own page (?view=appendix). The numbers in A.9-A.11 are read from the solved models, not typed in."""
import streamlit as st

from schools import DEFAULTS, SCHOOLS, SIZES, solve

NAMES = {"NK+ROT": "NK + ROT"}

# tag: (English label, Korean label, equation)
EQ = {
    "E1": ("Production", "생산", r"y_t v^{p}_t=A_t k_{t-1}^{\alpha}h_t^{1-\alpha}"),
    "E2": ("Real wage", "실질임금", r"w_t=mc_t A_t(1-\alpha)\left(\frac{k_{t-1}}{h_t}\right)^{\alpha}"),
    "E3": ("Rental rate of capital", "자본 임대료", r"r^{k}_t=mc_t A_t\alpha\left(\frac{h_t}{k_{t-1}}\right)^{1-\alpha}"),
    "E4": ("Consumption of forward-looking households, with habits", "앞을 내다보는 가계의 소비 (습관 포함)",
           r"Z_t(c^{o}_t-\theta c^{o}_{t-1})^{-\sigma}-\beta\theta E_t\left[Z_{t+1}(c^{o}_{t+1}-\theta c^{o}_t)^{-\sigma}\right]"
           r"=(1+\tau^{c})\lambda_t"),
    "E5": ("Saving in government bonds", "국채 저축", r"\lambda_t=\beta E_t\left[\lambda_{t+1}\frac{R_t}{\pi_{t+1}}\right]"),
    "F1": ("Government budget", "정부 예산", r"g_t+\frac{b_{t-1}}{\pi_t}=\frac{b_t}{R_t}+T_t"),
    "F2": ("Tax revenue", "조세수입",
           r"T_t=\tau^{c}c_t+\tau^{i}\left[(r^{k}_t-\delta)k_{t-1}+w_t h_t+\Pi^{f}_t\right]+\tau^{LS}_t"),
    "F3": ("Government purchases", "정부구매",
           r"g_t=\bar g^{1-\rho_g}g_{t-1}^{\rho_g}\left(\frac{1+b_{t-1}}{1+\bar b}\right)^{-\gamma_{br}}(1+\varepsilon^{g}_t)"),
    "F4": ("Lump-sum tax", "정액세", r"\tau^{LS}_t=\bar\tau^{LS}+\chi(b_{t-1}-\bar b)"),
    "Q1": ("Value of installed capital", "설치된 자본의 가치",
           r"\mu_t=\beta E_t\left[(1-\delta)\mu_{t+1}+\lambda_{t+1}(1-\tau^{i})(r^{k}_{t+1}-\delta)\right]"),
    "Q2": ("Investment", "투자",
           r"\lambda_t=\mu_t\left[1-\frac{\kappa}{2}(\xi_t-1)^2-\kappa(\xi_t-1)\xi_t\right]"
           r"+\beta\kappa E_t\left[\mu_{t+1}(\xi_{t+1}-1)\xi_{t+1}^2\right]"),
    "Q3": ("Capital accumulation", "자본 축적", r"k_t=(1-\delta)k_{t-1}+\left[1-\frac{\kappa}{2}(\xi_t-1)^2\right]i_t"),
    "R1": ("Labor supply", "노동공급", r"\alpha_{\ell}h_t^{1/\varphi}=\lambda_t w_t(1-\tau^{i})"),
    "R2": ("Goods market", "재화시장", r"y_t=c_t+i_t+g_t"),
    "R3": ("Constant price level", "일정한 물가", r"\pi_t=1"),
    "N1": ("Price setting: discounted costs", "가격 설정: 할인된 비용",
           r"x^{1}_t=\lambda_t mc_t y_t+\beta\theta_p E_t\left[\left(\frac{\pi_t^{\iota_p}}{\pi_{t+1}}\right)^{-\epsilon_p}x^{1}_{t+1}\right]"),
    "N2": ("Price setting: discounted revenue", "가격 설정: 할인된 수입",
           r"x^{2}_t=\lambda_t y_t+\beta\theta_p E_t\left[\left(\frac{\pi_t^{\iota_p}}{\pi_{t+1}}\right)^{1-\epsilon_p}x^{2}_{t+1}\right]"),
    "N3": ("Price chosen by firms that can reset", "가격을 다시 정하는 기업의 가격", r"p^{*}_t x^{2}_t=\mu_p x^{1}_t"),
    "N4": ("Inflation from the price index", "물가지수와 인플레이션",
           r"1=\theta_p\left(\frac{\pi_{t-1}^{\iota_p}}{\pi_t}\right)^{1-\epsilon_p}+(1-\theta_p)(p^{*}_t)^{1-\epsilon_p}"),
    "N5": ("Output lost to price dispersion", "가격 분산에 따른 산출 손실",
           r"v^{p}_t=(1-\theta_p)(p^{*}_t)^{-\epsilon_p}+\theta_p\left(\frac{\pi_{t-1}^{\iota_p}}{\pi_t}\right)^{-\epsilon_p}v^{p}_{t-1}"),
    "N6": ("Wage chosen by unions that can reset", "임금을 다시 정하는 노조의 임금", r"w^{*}_t G^{2}_t=\mu_w G^{1}_t"),
    "N7": ("Wage setting: discounted disutility of work", "임금 설정: 할인된 노동의 비효용",
           r"G^{1}_t=\alpha_{\ell}n_t^{1+1/\varphi}+\beta\theta_w E_t\left[\left(\frac{\pi_{t+1}}{\pi_t^{\iota_w}}"
           r"\frac{w^{*}_{t+1}}{w^{*}_t}\right)^{\epsilon_w(1+1/\varphi)}G^{1}_{t+1}\right]"),
    "N8": ("Wage setting: discounted after-tax income", "임금 설정: 할인된 세후 소득",
           r"G^{2}_t=\bar\lambda_t(1-\tau^{i})n_t+\beta\theta_w E_t\left[\left(\frac{\pi_{t+1}}{\pi_t^{\iota_w}}\right)^{\epsilon_w-1}"
           r"\left(\frac{w^{*}_{t+1}}{w^{*}_t}\right)^{\epsilon_w}G^{2}_{t+1}\right]"),
    "N9": ("Wage index", "임금지수",
           r"w_t^{1-\epsilon_w}=(1-\theta_w)(w^{*}_t)^{1-\epsilon_w}+\theta_w\left(\frac{w_{t-1}\pi_{t-1}^{\iota_w}}{\pi_t}\right)^{1-\epsilon_w}"),
    "N10": ("Rule-of-thumb consumption", "주먹구구 가계의 소비", r"(1+\tau^{c})c^{r}_t=(1-\tau^{i})w_t h_t"),
    "N11": ("Rule-of-thumb marginal utility", "주먹구구 가계의 한계효용", r"(1+\tau^{c})\lambda^{r}_t=(c^{r}_t)^{-\sigma}"),
    "N12": ("Total consumption", "총소비", r"c_t=(1-\omega)c^{o}_t+\omega c^{r}_t"),
    "N13": ("Interest-rate rule", "금리 준칙",
            r"\ln R_t=\rho_R\ln R_{t-1}+(1-\rho_R)\left[\ln\bar R+\phi_\pi\ln\pi_t+\phi_y\ln\frac{y_t}{\bar y}\right]+\varepsilon^{R}_t"),
    "P1": ("Production plan", "생산 계획", r"y_t=y_{t-1}+\nu(d_{t-1}-y_{t-1})"),
    "P2": ("Demand", "수요", r"d_t=c_t+i_t+g_t"),
    "P3": ("Total consumption", "총소비", r"c_t=c^{o}_t+c^{W}_t"),
    "P4": ("Workers' spending", "노동자의 지출",
           r"(1+\tau^{c})c^{W}_t=c_w y^{W}_t+c_r(R_{t-1}-1)a^{W}_{t-1}+c_n(1+\tau^{c})c^{W}_{t-1}+c_a(a^{W}_{t-1}-L^{h}_{t-1})"),
    "P5": ("Workers' deposits", "노동자의 예금",
           r"a^{W}_t=y^{W}_t+\frac{R_{t-1}a^{W}_{t-1}}{\pi_t}+\ell_t-(1+\tau^{c})c^{W}_t"),
    "P6": ("Inflation from unemployment", "실업과 인플레이션",
           r"\pi_t-1=\frac{\omega_1}{\omega_2+u_t}-\frac{\omega_1}{\omega_2+\bar u}+\frac{\omega_1}{\omega_2+\bar u}(\pi_{t-1}-1)"),
    "P7": ("Interest-rate rule", "금리 준칙",
           r"R_t=\bar R+\rho_R(R_{t-1}-\bar R)+(1-\rho_R)\phi_\pi(\pi_t-1)+\varepsilon^{R}_t"),
    "P8": ("Accelerator investment", "가속도 투자",
           r"i_t=k_{t-1}\left[\gamma_1+\gamma_2\tilde\Pi_{t-1}+\gamma_3(u^{K}_{t-1}-\bar u^{K})\right]"),
    "P9": ("Capital accumulation", "자본 축적", r"k_t=(1-\delta)k_{t-1}+i_t"),
    "P10": ("Profit share", "이윤몫", r"\tilde\Pi_t=\frac{d_t-w_t h_t}{y_t}"),
    "P11": ("Capacity utilization", "가동률", r"u^{K}_t=\frac{y_t}{X^{K}k_{t-1}}"),
    "P12": ("Share of due loan payments in default", "만기 상환액 중 채무불이행 비율",
            r"\phi_t=\bar\phi\left(\frac{u_t}{\bar u}\right)^{\eta_d}"),
    "P13": ("Loans to workers", "노동자 대출", r"L^{h}_t=\bar\kappa\left[1-\psi_c(\phi_t-\bar\phi)\right]y^{W}_t"),
    "X1": ("Productivity", "생산성", r"\ln A_t=\rho_A\ln A_{t-1}+\varepsilon^{A}_t"),
    "X2": ("Weight on current consumption (thrift)", "현재 소비의 가중치 (절약)", r"\ln Z_t=\rho_Z\ln Z_{t-1}+\varepsilon^{Z}_t"),
    "W1": ("Firms meet current demand", "기업이 현재 수요를 충족", r"y_t=d_t"),
    "W2": ("Workers consume in step with savers", "노동자의 소비가 저축자를 따라감", r"c^{W}_t=\frac{\bar c^{W}}{\bar c^{o}}c^{o}_t"),
    "W3": ("Workers' deposits stay constant", "노동자의 예금이 일정", r"a^{W}_t=\bar a^{W}"),
}
# tag: (representative paper, English note, Korean note); a note says where our equation differs from the paper
BOTTA = "Botta, Caverzasi and Russo (2025)"
SOURCE = {
    "E1": ("Cobb and Douglas (1928)", "price dispersion: see N5", "가격 분산은 N5 참조"),
    "E2": ("King, Plosser and Rebelo (1988)", "", ""),
    "E3": ("King, Plosser and Rebelo (1988)", "", ""),
    "E4": ("Christiano, Eichenbaum and Evans (2005)", "", ""),
    "E5": ("Lucas (1978)", "here for a nominal bond", "여기서는 명목채권에 적용"),
    "F1": ("Leeper (1991)", "", ""),
    "F2": ("Trabandt and Uhlig (2011)", "", ""),
    "F3": ("Corsetti, Meier and Müller (2012)", "", ""),
    "F4": ("Leeper (1991)", "", ""),
    "Q1": ("Hayashi (1982)", "depreciation counted twice, as in the original code", "원래 코드처럼 감가상각을 두 번 뺌"),
    "Q2": ("Christiano, Eichenbaum and Evans (2005)", "", ""),
    "Q3": ("Christiano, Eichenbaum and Evans (2005)", "", ""),
    "R1": ("MaCurdy (1981)", "", ""),
    "R2": ("Baxter and King (1993)", "", ""),
    "R3": ("Kydland and Prescott (1982)", "a model without money or prices", "화폐와 물가가 없는 모형"),
    "N1": ("Schmitt-Grohé and Uribe (2007)", "", ""),
    "N2": ("Schmitt-Grohé and Uribe (2007)", "", ""),
    "N3": ("Calvo (1983)", "", ""),
    "N4": ("Smets and Wouters (2003)", "", ""),
    "N5": ("Yun (1996)", "indexation added", "물가 연동을 추가"),
    "N6": ("Erceg, Henderson and Levin (2000)", "", ""),
    "N7": ("Erceg, Henderson and Levin (2000)", "indexation added", "물가 연동을 추가"),
    "N8": ("Erceg, Henderson and Levin (2000)", "indexation and two household types added", "물가 연동과 두 유형의 가계를 추가"),
    "N9": ("Smets and Wouters (2003)", "", ""),
    "N10": ("Galí, López-Salido and Vallés (2007)", "", ""),
    "N11": ("Galí, López-Salido and Vallés (2007)", "", ""),
    "N12": ("Galí, López-Salido and Vallés (2007)", "", ""),
    "N13": ("Taylor (1993)", "smoothing: Clarida, Galí and Gertler (2000)", "평활화: Clarida, Galí and Gertler (2000)"),
    "P1": (BOTTA, "eq. 1", "식 1"),
    "P2": (BOTTA, "eq. B2", "식 B2"),
    "P3": ("Kaldor (1956)", "two classes with different spending behavior", "지출 행태가 다른 두 계층"),
    "P4": (BOTTA, "eq. 16", "식 16"),
    "P5": (BOTTA, "eq. 15, simplified to deposits and loans", "식 15, 예금과 대출로 단순화"),
    "P6": (BOTTA, "eq. 8, which is for wages; here for prices", "식 8은 임금에 대한 식, 여기서는 물가에 적용"),
    "P7": (BOTTA, "eq. 24", "식 24"),
    "P8": (BOTTA, "eqs. 12-13", "식 12-13"),
    "P9": (BOTTA, "eq. 14", "식 14"),
    "P10": (BOTTA, "in eq. 12", "식 12에 포함"),
    "P11": (BOTTA, "eq. B10", "식 B10"),
    "P12": (BOTTA, "the idea; this formula is ours, fitted to our replication", "발상만 인용. 이 식은 우리의 재현 결과에 맞춘 것"),
    "P13": (BOTTA, "eq. 30, adapted", "식 30을 변형"),
    "X1": ("King, Plosser and Rebelo (1988)", "", ""),
    "X2": ("Smets and Wouters (2003)", "", ""),
    "W1": ("Blanchard and Kiyotaki (1987)", "closest precedent", "가장 가까운 선행연구"),
    "W2": ("Merz (1995)", "closest precedent: consumption insurance", "가장 가까운 선행연구: 소비 보험"),
    "W3": (None, "our own assumption, needed to close the model with W2; no source paper",
           "W2와 함께 모형을 닫기 위한 우리의 가정이며 출처 논문이 없음"),
}
REFERENCES = """
- Baxter, M. and R. G. King (1993). Fiscal Policy in General Equilibrium. *American Economic Review* 83(3), 315-334.
- Blanchard, O. J. and C. M. Kahn (1980). The Solution of Linear Difference Models under Rational Expectations. *Econometrica* 48(5), 1305-1311.
- Blanchard, O. J. and N. Kiyotaki (1987). Monopolistic Competition and the Effects of Aggregate Demand. *American Economic Review* 77(4), 647-666.
- Botta, A., E. Caverzasi and A. Russo (2025). Back to fiscal rules: The insanity of normality, unless the rich pay for it! *Industrial and Corporate Change*, doi:10.1093/icc/dtaf014.
- Calvo, G. A. (1983). Staggered Prices in a Utility-Maximizing Framework. *Journal of Monetary Economics* 12(3), 383-398.
- Christiano, L. J., M. Eichenbaum and C. L. Evans (2005). Nominal Rigidities and the Dynamic Effects of a Shock to Monetary Policy. *Journal of Political Economy* 113(1), 1-45.
- Clarida, R., J. Galí and M. Gertler (2000). Monetary Policy Rules and Macroeconomic Stability: Evidence and Some Theory. *Quarterly Journal of Economics* 115(1), 147-180.
- Cobb, C. W. and P. H. Douglas (1928). A Theory of Production. *American Economic Review* 18(1), Supplement, 139-165.
- Corsetti, G., A. Meier and G. J. Müller (2012). Fiscal Stimulus with Spending Reversals. *Review of Economics and Statistics* 94(4), 878-895.
- Erceg, C. J., D. W. Henderson and A. T. Levin (2000). Optimal Monetary Policy with Staggered Wage and Price Contracts. *Journal of Monetary Economics* 46(2), 281-313.
- Galí, J., J. D. López-Salido and J. Vallés (2007). Understanding the Effects of Government Spending on Consumption. *Journal of the European Economic Association* 5(1), 227-270.
- Hayashi, F. (1982). Tobin's Marginal q and Average q: A Neoclassical Interpretation. *Econometrica* 50(1), 213-224.
- Kaldor, N. (1956). Alternative Theories of Distribution. *Review of Economic Studies* 23(2), 83-100.
- King, R. G., C. I. Plosser and S. T. Rebelo (1988). Production, Growth and Business Cycles: I. The Basic Neoclassical Model. *Journal of Monetary Economics* 21(2-3), 195-232.
- Klein, P. (2000). Using the Generalized Schur Form to Solve a Multivariate Linear Rational Expectations Model. *Journal of Economic Dynamics and Control* 24(10), 1405-1423.
- Kydland, F. E. and E. C. Prescott (1982). Time to Build and Aggregate Fluctuations. *Econometrica* 50(6), 1345-1370.
- Leeper, E. M. (1991). Equilibria under 'Active' and 'Passive' Monetary and Fiscal Policies. *Journal of Monetary Economics* 27(1), 129-147.
- Lucas, R. E. (1978). Asset Prices in an Exchange Economy. *Econometrica* 46(6), 1429-1445.
- MaCurdy, T. E. (1981). An Empirical Model of Labor Supply in a Life-Cycle Setting. *Journal of Political Economy* 89(6), 1059-1085.
- Merz, M. (1995). Search in the Labor Market and the Real Business Cycle. *Journal of Monetary Economics* 36(2), 269-300.
- Schmitt-Grohé, S. and M. Uribe (2007). Optimal Simple and Implementable Monetary and Fiscal Rules. *Journal of Monetary Economics* 54(6), 1702-1725.
- Smets, F. and R. Wouters (2003). An Estimated Dynamic Stochastic General Equilibrium Model of the Euro Area. *Journal of the European Economic Association* 1(5), 1123-1175.
- Taylor, J. B. (1993). Discretion versus Policy Rules in Practice. *Carnegie-Rochester Conference Series on Public Policy* 39, 195-214.
- Trabandt, M. and H. Uhlig (2011). The Laffer Curve Revisited. *Journal of Monetary Economics* 58(4), 305-327.
- Yun, T. (1996). Nominal Price Rigidity, Money Supply Endogeneity, and Business Cycles. *Journal of Monetary Economics* 37(2-3), 345-370.
"""
# shorthand used inside the equations above
DEFINITIONS = {
    "xi": r"\xi_t=\frac{i_t}{i_{t-1}}",
    "Pf": r"\Pi^{f}_t=y_t-w_t h_t-r^{k}_t k_{t-1}",
    "n": r"n_t=\left(\frac{w_t}{w^{*}_t}\right)^{\epsilon_w}h_t",
    "lbar": r"\bar\lambda_t=(1-\omega)\lambda_t+\omega\lambda^{r}_t",
    "yW": r"y^{W}_t=(1-\tau^{i})w_t h_t",
    "u": r"u_t=1-\frac{h_t}{h^{max}}",
    "ell": r"\ell_t=L^{h}_t-\left(1+i^{L}_t-\varepsilon\phi_t\right)\frac{L^{h}_{t-1}}{\pi_t}",
    "iL": r"i^{L}_t=(R_{t-1}-1)(1+\iota_h\bar\kappa)",
}


@st.cache_data(show_spinner=False)
def solved():
    """Calibration, number of equations and roots of every school at the default settings."""
    out = {}
    for name, parts in SCHOOLS.items():
        v = solve(parts, DEFAULTS)
        stable = v.roots[v.roots < 1]
        out[name] = dict(p=v.p, stable=float(stable.max()), unstable=float(v.roots[v.roots >= 1].min()))
    return out


def render(ko=False):
    def T(en, kr):
        return kr if ko else en

    def equations(*tags):
        with st.container(border=True):
            for tag in tags:
                paper, *note = SOURCE[tag]
                st.markdown(f"**{tag}. {EQ[tag][ko]}** · 📄 " + "; ".join(x for x in (paper, note[ko]) if x))
                st.latex(EQ[tag][2] + rf"\tag{{{tag}}}")

    def table(header, rows):
        st.markdown("\n".join(["| " + " | ".join(header) + " |", "|---" * len(header) + "|"]
                              + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]))

    def switch():
        st.session_state["lang"] = "en" if ko else "ko"
        st.query_params["lang"] = st.session_state["lang"]

    # Windows high-contrast mode draws a box behind each accent, which hides the letter under a bar or hat.
    st.markdown("<style>@media (forced-colors: active) {.katex {forced-color-adjust: none; color: CanvasText;}}</style>",
                unsafe_allow_html=True)
    st.title(T("Appendix: The models, school by school", "부록: 학파별로 본 모형"))
    st.button(T("🌐 한국어로 보기", "🌐 View in English"), on_click=switch)
    st.markdown(T(
        "This appendix lists every equation, parameter and steady-state value behind the app. Each part is told first "
        "in words, then in symbols. A.1 defines the symbols, A.2-A.6 give the equations, A.7 shows which school uses "
        "which, A.8 explains the shocks and policy choices, A.9-A.11 give the numbers, and A.12 explains how the "
        "results are computed. 📄 marks a representative paper for each equation: a well-known source for that kind of "
        "equation, not always the first one or one with exactly the same form. The full references are at the end.",
        "이 부록에는 앱에 쓰인 모든 방정식, 모수, 정상상태 값이 있습니다. 각 부분을 먼저 말로, 이어서 기호로 설명합니다. A.1은 "
        "기호, A.2-A.6은 방정식, A.7은 학파별로 쓰는 방정식, A.8은 충격과 정책 선택, A.9-A.11은 수치, A.12는 결과를 계산하는 "
        "방법입니다. 📄는 방정식마다 대표 논문을 표시합니다. 그런 종류의 방정식에 대해 널리 알려진 출처이며, 반드시 최초의 논문이거나 "
        "형태가 똑같은 것은 아닙니다. 전체 참고문헌은 맨 끝에 있습니다."))

    # ------------------------------------------------------------------ A.1
    st.subheader(T("A.1 Symbols", "A.1 기호"))
    st.markdown(T(
        "One period is a quarter. A subscript $t-1$ means the last quarter and $E_t$ the value expected for the next "
        "one. A bar marks the steady state. Quantities are real; $k_t$, $b_t$, $a^W_t$ and $L^h_t$ are measured at the "
        "end of the quarter, so production uses $k_{t-1}$. Interest and inflation are gross: $R=1.007$ means 0.7% a quarter.",
        "한 기간은 한 분기입니다. 아래첨자 $t-1$은 지난 분기, $E_t$는 다음 분기에 기대하는 값, 윗줄은 정상상태를 뜻합니다. 수량은 "
        "실질 단위입니다. $k_t$, $b_t$, $a^W_t$, $L^h_t$는 분기 말의 값이므로 생산에는 $k_{t-1}$이 쓰입니다. 이자율과 "
        "인플레이션은 총비율입니다. $R=1.007$은 분기당 0.7%입니다."))
    table((T("Symbol", "기호"), T("Meaning", "뜻"), T("Used in", "쓰이는 곳")), [
        (r"$y,\ c,\ i,\ g$", T("output, consumption, investment, government purchases", "산출량, 소비, 투자, 정부구매"), T("all", "모두")),
        (r"$k,\ h$", T("capital, hours worked", "자본, 노동시간"), T("all", "모두")),
        (r"$w,\ r^k$", T("real wage, rental rate of capital", "실질임금, 자본 임대료"), T("all", "모두")),
        (r"$R,\ \pi$", T("nominal interest rate, inflation", "명목이자율, 인플레이션"), T("all", "모두")),
        (r"$b,\ T,\ \tau^{LS}$", T("public debt, tax revenue, lump-sum tax", "정부부채, 조세수입, 정액세"), T("all", "모두")),
        (r"$c^o$", T("consumption of forward-looking households: per household in NK, all savers together in PK "
                     "($c^S$ in the paper)", "앞을 내다보는 가계의 소비. NK에서는 가계당, PK에서는 저축자 전체 (논문의 $c^S$)"), T("all", "모두")),
        (r"$\lambda,\ \mu$", T("value to them of one more unit of income, and of installed capital",
                               "그 가계가 소득 한 단위, 설치된 자본 한 단위에 두는 가치"), T("all; $\\mu$: not PK2, PK3", "모두, $\\mu$는 PK2·PK3 제외")),
        (r"$\xi$", T("growth of investment", "투자의 증가율(비율)"), "RBC, NK, PK1"),
        (r"$A,\ Z$", T("productivity, weight on current consumption", "생산성, 현재 소비의 가중치"), T("all", "모두")),
        (r"$\varepsilon^g,\varepsilon^A,\varepsilon^R,\varepsilon^Z$", T("shocks (A.8)", "충격 (A.8)"), T("all", "모두")),
        (r"$mc,\ p^*,\ v^p$", T("real marginal cost, reset price, price dispersion", "실질 한계비용, 재설정 가격, 가격 분산"), "NK"),
        (r"$w^*,\ n$", T("reset wage, hours of a union that resets", "재설정 임금, 임금을 다시 정하는 노조의 노동시간"), "NK"),
        (r"$x^1,x^2,G^1,G^2$", T("discounted sums used in price and wage setting", "가격과 임금 설정에 쓰는 할인 합"), "NK"),
        (r"$\Pi^f$", T("monopoly profits", "독점이윤"), "NK"),
        (r"$c^r,\ \lambda^r$", T("consumption and marginal utility of a rule-of-thumb household",
                                 "주먹구구 가계의 소비와 한계효용"), "NK + ROT"),
        (r"$d,\ u$", T("demand, unemployment rate", "수요, 실업률"), "PK"),
        (r"$c^W,\ y^W,\ a^W$", T("workers' consumption, after-tax wages, deposits", "노동자의 소비, 세후 임금, 예금"), "PK"),
        (r"$\tilde\Pi,\ u^K$", T("profit share, capacity utilization", "이윤몫, 가동률"), "PK2, PK3"),
        (r"$L^h,\ \ell,\ i^L,\ \phi$", T("workers' loans, net cash from borrowing, loan rate, default share",
                                         "노동자의 대출, 차입의 순현금, 대출금리, 채무불이행 비율"), "PK3")])

    # ------------------------------------------------------------------ A.2
    st.subheader(T("A.2 What all schools share", "A.2 모든 학파가 공유하는 것"))
    st.markdown(T(
        "Firms make goods from capital and hours, and pay each its marginal product. Forward-looking households "
        "dislike changing consumption quickly (habits) and compare consuming now with saving in government bonds. The "
        "government taxes consumption and income at fixed rates, buys goods and borrows the difference. Interest is "
        "paid on nominal bonds, so unexpected inflation lowers the real value of the debt. When debt rises, the "
        "government cuts purchases (F3) or raises the lump-sum tax (F4), as chosen in C1. Income tax falls on capital "
        "income after depreciation, wages and, in NK, monopoly profits.",
        "기업은 자본과 노동시간으로 재화를 만들고 각각에 한계생산물만큼 지급합니다. 앞을 내다보는 가계는 소비를 빠르게 바꾸기를 "
        "싫어하고(습관), 지금 소비하는 것과 국채로 저축하는 것을 비교합니다. 정부는 고정된 세율로 소비와 소득에 과세하고 재화를 사며 "
        "부족분을 빌립니다. 국채가 명목이므로 예상하지 못한 인플레이션은 부채의 실질가치를 낮춥니다. 부채가 늘면 정부는 C1의 선택에 "
        "따라 구매를 줄이거나(F3) 정액세를 올립니다(F4). 소득세는 감가상각을 뺀 자본소득과 임금, NK에서는 독점이윤에도 부과됩니다."))
    equations("E1", "E2", "E3", "E4", "E5", "F1", "F2", "F3", "F4")
    st.markdown(T("Outside NK, $mc_t=v^p_t=1$ and $\\Pi^f_t=0$. In NK, profits are", "NK 밖에서는 $mc_t=v^p_t=1$, "
                  "$\\Pi^f_t=0$입니다. NK의 이윤은 다음과 같습니다."))
    st.latex(DEFINITIONS["Pf"])

    st.subheader(T("A.3 Investment by Tobin's q (RBC, NK, PK1)", "A.3 토빈의 q에 따른 투자 (RBC, NK, PK1)"))
    st.markdown(T(
        "Forward-looking households own the capital. They invest until the expected return on capital matches the "
        "return on bonds, and changing investment quickly is costly. Q1 follows the project's original Dynare code, "
        "which charges depreciation twice: once in $(1-\\delta)$ and once in $(r^k-\\delta)$. The steady-state rental "
        "rate is therefore higher, and capital lower, than if depreciation were counted once.",
        "앞을 내다보는 가계가 자본을 소유합니다. 자본의 기대 수익이 채권 수익과 같아질 때까지 투자하며, 투자를 빠르게 바꾸면 비용이 "
        "듭니다. Q1은 이 연구의 원래 Dynare 코드를 따르는데, 감가상각을 $(1-\\delta)$와 $(r^k-\\delta)$에서 두 번 뺍니다. 그래서 "
        "한 번만 뺄 때보다 정상상태의 임대료가 높고 자본이 적습니다."))
    equations("Q1", "Q2", "Q3")
    st.latex(DEFINITIONS["xi"])

    # ------------------------------------------------------------------ A.4
    st.subheader(T("A.4 RBC: supply decides", "A.4 RBC: 공급이 정한다"))
    st.markdown(T(
        "Prices and wages are flexible, so all markets clear. Households choose hours by weighing leisure against the "
        "after-tax wage, and all households look ahead ($c_t=c^o_t$). With its own rule the price level is constant "
        "(R3) and $R_t$ is the real rate. With the common rule, or a monetary shock, N13 with $\\phi_y=0$ replaces R3. "
        "Monetary policy then moves inflation but not quantities, with one exception: if spending cuts stabilize the "
        "debt, inflation changes the debt's real value and so government purchases.",
        "가격과 임금이 신축적이어서 모든 시장이 청산됩니다. 가계는 여가와 세후 임금을 저울질해 노동시간을 고르며, 모든 가계가 앞을 "
        "내다봅니다($c_t=c^o_t$). 자체 준칙에서는 물가가 일정하고(R3) $R_t$가 실질이자율입니다. 공통 준칙이나 통화정책 충격에서는 "
        "$\\phi_y=0$인 N13이 R3을 대신합니다. 이때 통화정책은 인플레이션만 움직이고 실물은 움직이지 않습니다. 예외가 하나 있습니다. "
        "지출 삭감으로 부채를 안정시키면 인플레이션이 부채의 실질가치를 바꾸어 정부구매도 바꿉니다."))
    equations("R1", "R2", "R3")

    # ------------------------------------------------------------------ A.5
    st.subheader(T("A.5 NK: demand decides while prices are stuck", "A.5 NK: 가격이 묶여 있는 동안 수요가 정한다"))
    st.markdown(T(
        "**Prices.** Each firm sells its own variety and sets a markup over cost. In a quarter a share $1-\\theta_p$ "
        "of firms can choose a new price; the others raise theirs by a fraction $\\iota_p$ of last quarter's "
        "inflation. Firms that reset look ahead to the quarters in which the price may still be in force (N1-N3).",
        "**가격.** 기업마다 자기만의 상품을 팔고 비용에 마크업을 붙입니다. 한 분기에 비율 $1-\\theta_p$의 기업만 가격을 새로 정하고, "
        "나머지는 지난 분기 인플레이션의 일부($\\iota_p$)만큼 올립니다. 가격을 새로 정하는 기업은 그 가격이 유지될 수 있는 앞날의 "
        "분기들을 고려합니다(N1-N3)."))
    equations("N1", "N2", "N3", "N4", "N5")
    st.markdown(T("Together, for small changes, N1-N4 give the New Keynesian Phillips curve (hats: % deviations):",
                  "작은 변화에서 N1-N4를 합치면 뉴케인지언 필립스곡선이 됩니다(모자: % 편차)."))
    st.latex(r"\hat\pi_t-\iota_p\hat\pi_{t-1}=\beta E_t[\hat\pi_{t+1}-\iota_p\hat\pi_t]"
             r"+\frac{(1-\theta_p)(1-\beta\theta_p)}{\theta_p}\widehat{mc}_t")
    st.markdown(T(
        "**Wages.** Unions set wages in the same way, and workers supply the hours firms ask for. A union compares the "
        "burden of work (N7) with the value of the after-tax pay (N8). N6-N9 replace the labor supply R1.",
        "**임금.** 노동조합도 같은 방식으로 임금을 정하고, 노동자는 기업이 요구하는 시간만큼 일합니다. 노조는 노동의 부담(N7)과 세후 "
        "임금의 가치(N8)를 비교합니다. N6-N9가 노동공급 R1을 대신합니다."))
    equations("N6", "N7", "N8", "N9")
    st.latex(DEFINITIONS["n"] + r",\qquad " + DEFINITIONS["lbar"])
    st.markdown(T(
        "**Households and policy.** In NK + ROT a share $\\omega$ of households spends all its after-tax wages each "
        "quarter; the others look ahead, receive the profits and pay the lump-sum tax. In NK $\\omega=0$. The goods "
        "market R2 clears every quarter, because firms sell what is demanded at posted prices.",
        "**가계와 정책.** NK + ROT에서는 비중 $\\omega$의 가계가 매 분기 세후 임금을 모두 쓰고, 나머지는 앞을 내다보며 이윤을 받고 "
        "정액세를 냅니다. NK에서는 $\\omega=0$입니다. 기업이 정해 둔 가격에서 수요만큼 팔기 때문에 재화시장 R2는 매 분기 청산됩니다."))
    equations("N10", "N11", "N12", "N13")

    # ------------------------------------------------------------------ A.6
    st.subheader(T("A.6 PK: demand decides, and workers can be unemployed", "A.6 PK: 수요가 정하고, 노동자는 실업할 수 있다"))
    st.markdown(T(
        "**PK1: demand-led output.** Firms plan output from last quarter's demand and hire the hours that E1 requires; "
        "the rest of the workforce is unemployed. Workers spend out of wages, interest, past spending and wealth, and "
        "hold deposits. Savers look ahead as in RBC and invest by Tobin's q. Unsold goods lower the firms' profits, "
        "which go to savers. Low unemployment slowly raises inflation. P1 replaces R1, P2 replaces R2, and P6 and P7 "
        "replace R3.",
        "**PK1: 수요주도 생산.** 기업은 지난 분기의 수요를 보고 생산을 계획하고 E1에 필요한 만큼 고용하며, 나머지 노동력은 실업 "
        "상태입니다. 노동자는 임금, 이자, 과거의 지출, 자산에 따라 쓰고 예금을 보유합니다. 저축자는 RBC에서처럼 앞을 내다보고 토빈의 "
        "q에 따라 투자합니다. 팔리지 않은 재화는 저축자에게 가는 기업 이윤을 줄입니다. 실업이 낮으면 인플레이션이 천천히 오릅니다. "
        "P1이 R1을, P2가 R2를, P6과 P7이 R3을 대신합니다."))
    equations("P1", "P2", "P3", "P4", "P5", "P6", "P7")
    st.latex(DEFINITIONS["yW"] + r",\qquad " + DEFINITIONS["u"])
    st.markdown(T("In PK1 and PK2 workers have no loans: $L^h_t=\\ell_t=0$.", "PK1과 PK2에서는 노동자의 대출이 없습니다: $L^h_t=\\ell_t=0$."))
    st.markdown(T(
        "**PK2: accelerator investment.** Firms invest when profits and capacity utilization were high last quarter. "
        "Interest rates and expectations play no role. P8 and P9 replace Q1-Q3.",
        "**PK2: 가속도 투자.** 기업은 지난 분기의 이윤과 가동률이 높았을 때 투자합니다. 이자율과 기대는 영향을 주지 않습니다. P8과 P9가 "
        "Q1-Q3을 대신합니다."))
    equations("P8", "P9", "P10", "P11")
    st.markdown(T(
        "**PK3: credit with defaults.** Workers also borrow from savers. A share $\\varepsilon$ of each loan falls due "
        "every quarter, and a share $\\phi_t$ of that is not repaid. Defaults rise with unemployment and reduce new "
        "lending.",
        "**PK3: 신용과 채무불이행.** 노동자가 저축자에게서 돈도 빌립니다. 매 분기 대출의 비율 $\\varepsilon$만큼 만기가 되고, 그중 "
        "$\\phi_t$는 갚지 않습니다. 채무불이행은 실업과 함께 늘고 새 대출을 줄입니다."))
    equations("P12", "P13")
    st.latex(DEFINITIONS["ell"])
    st.latex(DEFINITIONS["iL"])
    st.markdown(T("**Savers' budget.** It follows from the other equations, so it is not a separate one:",
                  "**저축자의 예산.** 다른 방정식에서 도출되므로 별도의 방정식이 아닙니다."))
    st.latex(r"\begin{aligned}(1+\tau^c)c^o_t+i_t+\frac{b_t}{R_t}-a^W_t={}&(1-\tau^i)(r^k_t-\delta)k_{t-1}+\delta k_{t-1}+(d_t-y_t)\\"
             r"&+\frac{b_{t-1}}{\pi_t}-\frac{R_{t-1}a^W_{t-1}}{\pi_t}-\tau^{LS}_t-\ell_t\end{aligned}")

    # ------------------------------------------------------------------ A.7
    st.subheader(T("A.7 Which school uses which equation", "A.7 학파별로 쓰는 방정식"))
    table((T("Block", "부분"), "RBC", "NK, NK + ROT", "PK1", "PK2", "PK3"), [
        (T("Shared", "공통"), *["E1-E5, F1-F4"] * 5),
        (T("Output and hours", "산출량과 노동시간"), "R1, R2", "R2, N6-N9", "P1, P2", "P1, P2", "P1, P2"),
        (T("Consumption", "소비"), "$c=c^o$", "N10-N12", "P3-P5", "P3-P5", "P3-P5"),
        (T("Investment", "투자"), "Q1-Q3", "Q1-Q3", "Q1-Q3", "P8-P11", "P8-P11"),
        (T("Inflation", "인플레이션"), "R3", "N1-N5", "P6", "P6", "P6"),
        (T("Interest rate", "이자율"), T("E5 (N13 with the common rule)", "E5 (공통 준칙이면 N13)"), "N13", "P7", "P7", "P7"),
        (T("Credit", "신용"), "–", "–", "–", "–", "P12, P13"),
        (T("Size of the system in the paper", "논문의 연립방정식 수"), 18, 29, 22, 22, 24)])
    st.caption(T(
        "The size also counts the two constant tax rates and, with Tobin's q, the ratio λ/μ. The app adds A and Z (X1, "
        "X2), and solves RBC as the NK system with its frictions switched off, which gives the same responses.",
        "방정식 수에는 일정한 두 세율과, 토빈의 q가 있는 모형에서는 λ/μ 비율도 들어갑니다. 앱은 A와 Z(X1, X2)를 더하고, RBC를 마찰을 끈 "
        "NK 연립방정식으로 풉니다. 반응은 같습니다."))

    # ------------------------------------------------------------------ A.8
    st.subheader(T("A.8 Shocks, policy choices and component switches", "A.8 충격, 정책 선택, 구성요소 바꾸기"))
    st.markdown(T("**Shocks (item B).** Each is a surprise in quarter 0; no other surprise follows. The government "
                  "spending shock enters F3, and the monetary shock enters N13 or P7.",
                  "**충격(항목 B).** 모두 0분기에 한 번 일어나는 예상하지 못한 변화입니다. 정부지출 충격은 F3에, 통화정책 충격은 N13 또는 "
                  "P7에 들어갑니다."))
    equations("X1", "X2")
    table((T("Shock", "충격"), T("Default size", "기본 크기"), T("Persistence", "지속성")), [
        (T("Government spending", "정부지출"), rf"$\varepsilon^g_0={SIZES['g']}$ (+10%)", rf"$\rho_g={DEFAULTS['rho_g']}$ (B3)"),
        (T("Productivity", "생산성"), rf"$\varepsilon^A_0={SIZES['tfp']}$ (+1%)", r"$\rho_A=0.9$"),
        (T("Monetary policy", "통화정책"), rf"$\varepsilon^R_0={SIZES['mon']}$ " + T("(+1 point a year)", "(연 +1%p)"),
         T("none of its own; the rule smooths it with", "자체 지속성은 없고 준칙이 평활화:") + r" $\rho_R=0.8$"),
        (T("Thrift", "절약"), rf"$\varepsilon^Z_0={SIZES['thrift']}$ (−10%)", r"$\rho_Z=0.9$")])
    st.markdown(T("""
**Policy choices (item C).**
- *C1, spending cuts:* $\\gamma_{br}=0.15$ and $\\chi=0$. *C1, lump-sum taxes:* $\\gamma_{br}=0$ and $\\chi=0.05$. This
  exceeds the quarterly interest rate of 0.7%, so debt stays stable. Forward-looking households pay the tax.
- *C2, each school's own rule:* R3 in RBC; N13 with $\\phi_\\pi=1.5$, $\\phi_y=0.125$ in NK; P7 with $\\phi_\\pi=1.8$ in PK.
- *C2, one common rule:* $\\phi_\\pi$ is the value in C3 and $\\phi_y=0$ in every school. N13 is in logs and P7 in levels,
  which makes almost no difference. A monetary shock always uses this rule.

**Component switches (S4).** The checked components replace equations as follows; everything else stays the same.
""", """
**정책 선택(항목 C).**
- *C1, 지출 삭감:* $\\gamma_{br}=0.15$, $\\chi=0$. *C1, 정액세:* $\\gamma_{br}=0$, $\\chi=0.05$. 분기 이자율 0.7%보다 크므로 부채가
  안정됩니다. 세금은 앞을 내다보는 가계가 냅니다.
- *C2, 학파별 준칙:* RBC는 R3, NK는 $\\phi_\\pi=1.5$, $\\phi_y=0.125$인 N13, PK는 $\\phi_\\pi=1.8$인 P7.
- *C2, 공통 준칙:* 모든 학파에서 $\\phi_\\pi$는 C3의 값이고 $\\phi_y=0$입니다. N13은 로그, P7은 수준으로 쓰지만 차이는 거의 없습니다.
  통화정책 충격에는 항상 이 준칙을 씁니다.

**구성요소 바꾸기(S4).** 선택한 구성요소는 다음과 같이 방정식을 바꾸며, 나머지는 그대로입니다.
"""))
    table((T("Component", "구성요소"), T("Starting from", "출발 학파"), T("Change", "바뀌는 것")), [
        (T("Sticky prices and wages", "경직적 가격과 임금"), "RBC, NK, NK + ROT", T(
            r"on: $\theta_p=\theta_w$ as in D3 with 20% markups; off: $\theta_p=\theta_w=0$, $\mu_p=\mu_w=1$ and RBC's rule",
            r"켜면 $\theta_p=\theta_w$는 D3의 값, 마크업 20%. 끄면 $\theta_p=\theta_w=0$, $\mu_p=\mu_w=1$이고 RBC의 준칙")),
        (T("Rule-of-thumb households", "주먹구구 가계"), "RBC, NK, NK + ROT", T(r"$\omega$ as in D4, or 0", r"$\omega$는 D4의 값 또는 0")),
        (T("Accelerator investment", "가속도 투자"), T("all", "모두"), T(
            r"P8-P11 instead of Q1-Q3; without PK's demand block, sales equal output ($d=y$)",
            r"Q1-Q3 대신 P8-P11. PK의 수요 부분이 없으면 판매가 산출량과 같음($d=y$)")),
        (T("Credit with defaults", "신용과 채무불이행"), "PK", T("adds P12, P13 and the loan terms", "P12, P13과 대출 항을 추가")),
        (T("Firms meet current demand", "기업이 현재 수요를 충족"), "PK", T("W1 instead of P1", "P1 대신 W1")),
        (T("Workers optimize like savers", "노동자도 저축자처럼 최적화"), "PK", T("W2, W3 instead of P4, P5", "P4, P5 대신 W2, W3"))])
    equations("W1", "W2", "W3")

    # ------------------------------------------------------------------ A.9
    models = solved()
    nk, rot, pk = models["NK"]["p"], models["NK+ROT"]["p"], models["PK3"]["p"]
    st.subheader(T("A.9 Parameters", "A.9 모수"))
    st.markdown(T(
        "Quarterly values at the default settings; ↺ Reset restores them. The letters D1-D5, B3 and C3 mark values you can "
        "change in the Control Panel. *Original code* is the project's Dynare model. *Botta* is Botta, Caverzasi and "
        "Russo (2025), an agent-based model; *our replication* is this project's version of it.",
        "기본 설정의 분기 값이며, ↺ 초기화를 누르면 이 값으로 돌아갑니다. D1-D5, B3, C3은 제어판에서 바꿀 수 있는 값입니다. *원래 코드*는 "
        "이 연구의 Dynare 모형이고, *Botta*는 행위자 기반 모형인 Botta, Caverzasi and Russo(2025), *우리의 재현*은 이 연구가 그 "
        "모형을 다시 만든 것입니다."))
    code, botta, ours = T("original code", "원래 코드"), "Botta", T("our replication", "우리의 재현")
    derived, std = T("derived, see A.10", "도출, A.10 참조"), T("standard quarterly value", "표준적인 분기 값")
    head = (T("Symbol", "기호"), T("Meaning", "뜻"), T("Value", "값"), T("Source", "출처"))
    st.markdown(T("**All schools**", "**모든 학파**"))
    table(head, [
        (r"$\beta$", T("discount factor", "할인인자"), nk["beta"], code),
        (r"$\sigma$", T("curvature of utility (1 = log)", "효용의 곡률 (1 = 로그)"), f"{nk['sigma']:g}", code),
        (r"$\theta$", T("consumption habits (D1)", "소비 습관 (D1)"), nk["theta"], code),
        (r"$\alpha$", T("capital share", "자본 몫"), nk["alpha"], code),
        (r"$\delta$", T("depreciation", "감가상각률"), nk["delta"], code),
        (r"$\kappa$", T("investment adjustment cost (not PK2, PK3)", "투자조정비용 (PK2·PK3 제외)"), nk["kappa"], code),
        (r"$\varphi$", T("labor-supply elasticity (D2; RBC, NK)", "노동공급 탄력성 (D2, RBC·NK)"), f"{nk['varphi']:g}", code),
        (r"$\bar h$", T("steady-state hours", "정상상태 노동시간"), nk["h"], code),
        (r"$\tau^c,\ \tau^i$", T("consumption tax, income tax", "소비세율, 소득세율"), f"{nk['tau_c']}, {nk['tau_i']}", code),
        (r"$\gamma_g$", T("purchases / output", "정부구매/산출량"), nk["gamma_g"], code),
        (r"$\gamma_b$", T("debt / quarterly output (48% of annual)", "부채/분기 산출량 (연간의 48%)"), f"{nk['gamma_b']:g}", code),
        (r"$\gamma_{br}$", T("response of purchases to debt (C1)", "부채에 대한 구매의 반응 (C1)"), nk["gamma_br"], code),
        (r"$\chi$", T("response of the lump-sum tax to debt, if chosen in C1", "부채에 대한 정액세의 반응 (C1에서 선택할 때)"), 0.05,
         T("set for this project", "이 연구에서 정함")),
        (r"$\rho_g$", T("persistence of spending (B3)", "정부지출의 지속성 (B3)"), nk["rho_g"], T("set for this project", "이 연구에서 정함")),
        (r"$\rho_A,\ \rho_Z$", T("persistence of productivity and thrift", "생산성과 절약의 지속성"), "0.9, 0.9",
         T("set for this project", "이 연구에서 정함")),
        (r"$\rho_R$", T("smoothing of the interest rate (NK, PK)", "금리 평활화 (NK, PK)"), nk["rho_R"], T("standard; Botta", "표준값, Botta"))])
    st.markdown("**NK**")
    table(head, [
        (r"$\epsilon_p,\ \epsilon_w$", T("substitutability of goods, of labor", "재화, 노동의 대체탄력성"),
         f"{nk['eps_p']:g}, {nk['eps_w']:g}", std),
        (r"$\mu_p,\ \mu_w$", T("markups, $\\epsilon/(\\epsilon-1)$", "마크업, $\\epsilon/(\\epsilon-1)$"), f"{nk['mu_p']:.2f}, {nk['mu_w']:.2f}", derived),
        (r"$\theta_p,\ \theta_w$", T("share of prices, wages not reset (D3)", "다시 정하지 못하는 가격, 임금의 비율 (D3)"),
         f"{nk['theta_p']}, {nk['theta_w']}", std),
        (r"$\iota_p,\ \iota_w$", T("indexation to past inflation", "과거 인플레이션 연동"), f"{nk['iota_p']}, {nk['iota_w']}", std),
        (r"$\phi_\pi,\ \phi_y$", T("policy response to inflation, output", "인플레이션, 산출량에 대한 금리 반응"),
         f"{nk['phi_pi']}, {nk['phi_y']}", std),
        (r"$\omega$", T("rule-of-thumb share in NK + ROT (D4)", "NK + ROT의 주먹구구 가계 비중 (D4)"), rot["omega"], std)])
    st.markdown("**PK**")
    table(head, [
        (r"$\nu$", T("speed at which output follows demand", "산출량이 수요를 따라가는 속도"), pk["nu"], botta),
        (r"$\bar u$", T("steady-state unemployment", "정상상태 실업률"), pk["u_bar"], botta),
        (r"$c_w,\ c_r,\ c_n$", T("workers' spending out of wages, interest, past spending", "임금, 이자, 과거 지출에 대한 노동자의 지출 성향"),
         f"{pk['c_w']}, {pk['c_r']}, {pk['c_n']}", botta),
        (r"$c_a$", T("... out of net wealth ($c_{wealth}$ in the paper)", "순자산에 대한 지출 성향 (논문의 $c_{wealth}$)"), pk["c_wealth"], ours),
        (r"$\omega_1,\ \omega_2$", T("inflation and unemployment", "인플레이션과 실업의 관계"), f"{pk['omega1']}, {pk['omega2']}", botta),
        (r"$\phi_\pi$", T("policy response to inflation ($1+\\rho_\\pi$ in the paper)", "인플레이션에 대한 금리 반응 (논문의 $1+\\rho_\\pi$)"),
         f"{1 + pk['rho_pi']:g}", botta),
        (r"$\bar u^K$", T("steady-state utilization (PK2, PK3)", "정상상태 가동률 (PK2, PK3)"), pk["util_ss"], botta),
        (r"$e_u$", T("elasticity of the investment rate to utilization (D5)", "투자율의 가동률 탄력성 (D5)"), pk["elas_u"], ours),
        (r"$e_\Pi$", T("elasticity of the investment rate to the profit share", "투자율의 이윤몫 탄력성"), pk["elas_prof"], ours),
        (r"$\gamma_1,\ \gamma_2,\ \gamma_3$", T("accelerator coefficients", "가속도 식의 계수"),
         f"{pk['gamma1']:.4f}, {pk['gamma2']:.4f}, {pk['gamma3']:.4f}", derived),
        (r"$\varepsilon$", T("share of a loan due each quarter (PK3)", "분기마다 만기가 되는 대출 비율 (PK3)"), pk["eps_l"], botta),
        (r"$\iota_h$", T("loan-rate markup (PK3)", "대출금리 가산 (PK3)"), pk["iota_h"], botta),
        (r"$\bar\phi$", T("steady-state default share (PK3)", "정상상태 채무불이행 비율 (PK3)"), pk["phi_bar"], botta),
        (r"$\eta_d$", T("elasticity of defaults to unemployment (PK3)", "채무불이행의 실업 탄력성 (PK3)"), pk["eta_d"], ours),
        (r"$\bar\kappa$", T("loans / after-tax wages (PK3)", "대출/세후 임금 (PK3)"), pk["kappa_l"], botta),
        (r"$\psi_c$", T("cut in lending when defaults rise (PK3)", "채무불이행이 늘 때 대출의 감소 (PK3)"), f"{pk['psi_c']:g}", botta)])

    # ------------------------------------------------------------------ A.10
    st.subheader(T("A.10 Steady state", "A.10 정상상태"))
    st.markdown(T(
        "Without shocks, inflation is zero and all variables are constant. The values follow one after another. "
        "Outside NK, $\\mu_p=\\mu_w=1$; outside NK + ROT, $\\omega=0$.",
        "충격이 없으면 인플레이션은 0이고 모든 변수가 일정합니다. 값은 차례로 구해집니다. NK 밖에서는 $\\mu_p=\\mu_w=1$, NK + ROT "
        "밖에서는 $\\omega=0$입니다."))
    with st.container(border=True):
        for eq in (
            r"\bar R=\frac1\beta,\qquad \bar r^k=\delta+\frac{1-\beta(1-\delta)}{\beta(1-\tau^i)},\qquad \overline{mc}=\frac1{\mu_p}",
            r"\bar w=\left[\overline{mc}\,(1-\alpha)^{1-\alpha}\left(\frac{\alpha}{\bar r^k}\right)^{\alpha}\right]^{\frac1{1-\alpha}},\qquad"
            r"\bar k=\frac{\alpha}{1-\alpha}\frac{\bar w}{\bar r^k}\bar h,\qquad \bar y=\bar k^{\alpha}\bar h^{1-\alpha}",
            r"\bar\imath=\delta\bar k,\qquad \bar g=\gamma_g\bar y,\qquad \bar c=\bar y-\bar\imath-\bar g,\qquad \bar b=\gamma_b\bar y",
            r"\bar\tau^{LS}=\bar g+\left(1-\frac1{\bar R}\right)\bar b-\tau^c\bar c-\tau^i(\bar y-\delta\bar k)",
            r"\bar c^r=\frac{(1-\tau^i)\bar w\bar h}{1+\tau^c},\qquad \bar c^o=\frac{\bar c-\omega\bar c^r}{1-\omega}",
            r"\bar\lambda=\bar\mu=\frac{(1-\beta\theta)[(1-\theta)\bar c^o]^{-\sigma}}{1+\tau^c},\qquad \bar\lambda^r=\frac{(\bar c^r)^{-\sigma}}{1+\tau^c}",
            r"\alpha_\ell=\frac{[(1-\omega)\bar\lambda+\omega\bar\lambda^r]\,\bar w(1-\tau^i)}{\mu_w\,\bar h^{1/\varphi}}",
        ):
            st.latex(eq)
    st.markdown(T(
        "The last line sets the weight on the disutility of work so that hours equal $\\bar h$. In PK the aggregates "
        "are those of RBC, demand equals output, and workers and savers divide consumption:",
        "마지막 줄은 노동시간이 $\\bar h$가 되도록 노동의 비효용 가중치를 정합니다. PK에서 총량은 RBC와 같고 수요가 산출량과 같으며, "
        "노동자와 저축자가 소비를 나눕니다."))
    with st.container(border=True):
        for eq in (
            r"h^{max}=\frac{\bar h}{1-\bar u},\qquad X^K=\frac{\bar y}{\bar u^K\bar k}",
            r"\gamma_3=e_u\frac{\delta}{\bar u^K},\qquad \gamma_2=e_\Pi\frac{\delta}{\overline{\tilde\Pi}},\qquad "
            r"\gamma_1=\delta-\gamma_2\overline{\tilde\Pi},\qquad \overline{\tilde\Pi}=1-\frac{\bar w\bar h}{\bar y}",
            r"\bar L^h=\bar\kappa\,\bar y^W,\qquad \overline{DS}=\left[(\bar R-1)(1+\iota_h\bar\kappa)-\varepsilon\bar\phi\right]\bar L^h",
            r"\bar a^W=\frac{[c_w-(1-c_n)]\bar y^W+(1-c_n)\overline{DS}-c_a\bar L^h}{(1-c_n-c_r)(\bar R-1)-c_a}",
            r"\bar c^W=\frac{\bar y^W+(\bar R-1)\bar a^W-\overline{DS}}{1+\tau^c},\qquad \bar c^o=\bar c-\bar c^W",
        ):
            st.latex(eq)
    st.markdown(T("$\\overline{DS}$ is net debt service, zero in PK1 and PK2. The values at the default settings are:",
                  "$\\overline{DS}$는 순부채상환액이며 PK1과 PK2에서는 0입니다. 기본 설정에서의 값은 다음과 같습니다."))
    is_pk = {"PK1", "PK2", "PK3"}
    every = set(SCHOOLS)
    rows = [
        (T("Output", "산출량"), r"\bar y", "y", every), (T("Consumption", "소비"), r"\bar c", "c", every),
        (T("Investment", "투자"), r"\bar\imath", "i", every), (T("Government purchases", "정부구매"), r"\bar g", "g", every),
        (T("Capital", "자본"), r"\bar k", "k", every), (T("Hours", "노동시간"), r"\bar h", "h", every),
        (T("Real wage", "실질임금"), r"\bar w", "w", every), (T("Rental rate", "자본 임대료"), r"\bar r^k", "rk", every),
        (T("Interest rate", "이자율"), r"\bar R", "R", every), (T("Public debt", "정부부채"), r"\bar b", "b", every),
        (T("Lump-sum tax", "정액세"), r"\bar\tau^{LS}", "tau_LS", every), (T("Tax revenue", "조세수입"), r"\bar T", "tax", every),
        (T("Marginal cost", "한계비용"), r"\overline{mc}", "mc", every),
        (T("Value of income", "소득의 가치"), r"\bar\lambda", "lam", every),
        (T("Weight on work", "노동의 가중치"), r"\alpha_\ell", "alpha_ell", every - is_pk),
        (T("Forward-looking consumption", "앞을 내다보는 가계의 소비"), r"\bar c^o", None, every),
        (T("Rule-of-thumb consumption", "주먹구구 가계의 소비"), r"\bar c^r", "cr", {"NK+ROT"}),
        (T("Workers' consumption", "노동자의 소비"), r"\bar c^W", "cw", is_pk),
        (T("Workers' deposits", "노동자의 예금"), r"\bar a^W", "aw", is_pk),
        (T("Workers' loans", "노동자의 대출"), r"\bar L^h", "lh", {"PK3"}),
        (T("Largest possible hours", "최대 노동시간"), r"h^{max}", "h_max", is_pk),
        (T("Output per unit of capital at full use", "완전 가동 시 자본 단위당 산출량"), "X^K", "x_k", {"PK2", "PK3"})]
    table((T("Variable", "변수"), T("Symbol", "기호"), *[NAMES.get(m, m) for m in SCHOOLS]), [
        (label, f"${symbol}$", *[f"{models[m]['p'][key or ('cs' if m in is_pk else 'co')]:.4f}" if m in users else "–"
                                 for m in SCHOOLS]) for label, symbol, key, users in rows])
    st.caption(T("Negative lump-sum tax: a transfer to households. In NK, monopoly markups make output and capital smaller. "
                 "Changes in D1-D5 change some of these values; the app recomputes them.",
                 "정액세가 음수이면 가계에 주는 이전지출입니다. NK에서는 독점 마크업 때문에 산출량과 자본이 더 적습니다. D1-D5를 바꾸면 "
                 "이 값의 일부가 바뀌며 앱이 다시 계산합니다."))

    # ------------------------------------------------------------------ A.11
    st.subheader(T("A.11 Solution", "A.11 풀이"))
    st.markdown(T(
        "Each system is written as $E_t f(x_{t-1},x_t,x_{t+1},\\varepsilon_t)=0$ and linearized around its steady state "
        "with numerical derivatives (step $10^{-6}$). Positive quantities and prices are in logs; $R$, $\\pi$, $b$, "
        "taxes, deposits, the default share, the profit share and utilization are in levels. A QZ decomposition (Klein, 2000) then "
        "gives the unique stable path:",
        "각 연립방정식을 $E_t f(x_{t-1},x_t,x_{t+1},\\varepsilon_t)=0$으로 쓰고 수치 미분(간격 $10^{-6}$)으로 정상상태 주위에서 "
        "선형화합니다. 양의 수량과 가격은 로그로, $R$, $\\pi$, $b$, 세금, 예금, 채무불이행 비율, 이윤몫, 가동률은 수준으로 씁니다. "
        "그다음 QZ 분해(Klein, 2000)로 유일한 안정 경로를 구합니다."))
    st.latex(r"x_t-\bar x=P\,(x_{t-1}-\bar x)+Q\,\varepsilon_t")
    st.markdown(T(
        "A model is accepted only if it has exactly as many stable roots as variables (Blanchard and Kahn, 1980). Otherwise the "
        "app leaves it out and says so. The closer the largest stable root is to 1, the longer the effects last:",
        "안정근의 수가 변수의 수와 정확히 같을 때만 모형을 받아들입니다(Blanchard and Kahn, 1980). 그렇지 않으면 앱이 그 모형을 빼고 알려 줍니다. "
        "가장 큰 안정근이 1에 가까울수록 효과가 오래갑니다."))
    table((T("At the default settings", "기본 설정에서"), *[NAMES.get(m, m) for m in SCHOOLS]), [
        (T("Largest stable root", "가장 큰 안정근"), *[f"{models[m]['stable']:.4f}" for m in SCHOOLS]),
        (T("Smallest unstable root", "가장 작은 불안정근"), *[f"{models[m]['unstable']:.4f}" for m in SCHOOLS])])

    # ------------------------------------------------------------------ A.12
    st.subheader(T("A.12 From the solution to the page", "A.12 풀이에서 화면까지"))
    st.markdown(T("""
- **Units.** $Y$, $C$, $I$ and $G$ are changes in % of steady-state output; hours and the real wage in %; debt in % of
  annual output; inflation and interest rates in annual percentage points (four times the quarterly change).
- **Real interest rate:** the nominal rate minus the inflation expected for the next quarter.
- **Multipliers (S3).** On impact, $\\Delta Y_0/\\Delta G_0$. Over $H$ quarters, in present value:
""", """
- **단위.** $Y$, $C$, $I$, $G$는 정상상태 산출량 대비 % 변화, 노동시간과 실질임금은 % 변화, 부채는 연간 산출량 대비 %, 인플레이션과 이자율은
  연율 %p(분기 변화의 4배)입니다.
- **실질이자율:** 명목이자율에서 다음 분기의 기대 인플레이션을 뺀 값입니다.
- **승수(S3).** 충격 시점은 $\\Delta Y_0/\\Delta G_0$이고, $H$분기 동안은 현재가치로 계산합니다.
"""))
    st.latex(r"M_H=\frac{\sum_{t=0}^{H-1}\bar R^{-t}\,\Delta Y_t}{\sum_{t=0}^{H-1}\bar R^{-t}\,\Delta G_t}")
    st.markdown(T("""
  It is not shown when the denominator has fallen below half of its largest value so far.
- **Similarity (S1, S4)** of schools $a$ and $b$ over $n$ quarters, averaged over $Y$, $C$, $I$, hours, the real wage,
  inflation and the real rate. It is 100 for identical paths and 0 if they never move in the same direction:
""", """
  분모가 그때까지의 최댓값의 절반 아래로 떨어지면 표시하지 않습니다.
- **유사도(S1, S4).** 학파 $a$와 $b$의 $n$분기 경로를 $Y$, $C$, $I$, 노동시간, 실질임금, 인플레이션, 실질이자율에 대해 평균합니다. 경로가
  같으면 100, 한 번도 같은 방향으로 움직이지 않으면 0입니다.
"""))
    st.latex(r"100\left(1-\frac17\sum_{x}\frac{\sum_{t<n}|x^a_t-x^b_t|}{\sum_{t<n}(|x^a_t|+|x^b_t|)}\right)")

    st.subheader(T("Sources", "출처"))
    st.markdown(T("""
- **RBC:** the project's original Dynare model (`Fiscal_Shock.mod`).
- **NK:** Calvo prices; wage setting as in Erceg, Henderson and Levin (2000); rule-of-thumb households as in Galí,
  López-Salido and Vallés (2007).
- **PK:** mechanisms of Botta, Caverzasi and Russo (2025), added to the RBC model. Their accelerator coefficients refer to a
  different period length and capital-output ratio, so the elasticities are kept instead of the coefficients.
- The paper of this project gives the derivations and a discussion of the results (Sections 12 and 13, Appendix E).
""", """
- **RBC:** 이 연구의 원래 Dynare 모형(`Fiscal_Shock.mod`).
- **NK:** Calvo 가격, Erceg, Henderson and Levin(2000)의 임금 설정, Galí, López-Salido and Vallés(2007)의 주먹구구 가계.
- **PK:** Botta, Caverzasi and Russo(2025)의 메커니즘을 RBC 모형에 더했습니다. 그들의 가속도 계수는 기간의 길이와 자본/산출량 비율이
  다르므로 계수 대신 탄력성을 유지했습니다.
- 도출 과정과 결과의 논의는 이 연구의 논문에 있습니다(12절과 13절, 부록 E).
"""))
    st.subheader(T("References", "참고문헌"))
    st.markdown(REFERENCES)
