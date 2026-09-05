from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


OUT = Path("preprint")
PDF = OUT / "multiscale-correlation-mode-model-preprint-2026-08-30.pdf"
MD = OUT / "multiscale-correlation-mode-model-preprint-2026-08-30.md"


def try_register_fonts():
    candidates = [
        ("Serif", r"C:\Windows\Fonts\times.ttf"),
        ("SerifBold", r"C:\Windows\Fonts\timesbd.ttf"),
        ("Mono", r"C:\Windows\Fonts\consola.ttf"),
    ]
    for name, path in candidates:
        p = Path(path)
        if p.exists():
            pdfmetrics.registerFont(TTFont(name, str(p)))


try_register_fonts()

TITLE = "A Multiscale Correlation--Mode Model of Atomic Electronic Structure as a Probe of Effective Structural Depth"
AUTHOR = "Author: [add author name and affiliation before upload]"
DATE = "Preprint draft for ResearchGate, 30 August 2026"

sections = []


def add_section(title, paras=None, equations=None, table=None):
    sections.append({"title": title, "paras": paras or [], "equations": equations or [], "table": table})


abstract = (
    "This preprint formulates a finite-dimensional multiscale representation of atomic electronic structure. "
    "The goal is not to replace the standard quantum-mechanical description, but to use it as a probe of the "
    "minimum number of identifiable latent directions required to reproduce a chosen set of observables. The "
    "electronic state is represented by nested spatial modes, explicit inter-electronic coordinates r_ij, and "
    "low-rank couplings between internal radial modes. Hydrogen tests show that exponential modes naturally "
    "represent one-electron radial structure: circular states with l = n - 1 belong exactly to the selected "
    "function class, while nodal states are accurately approximated by short combinations of nearby exponential "
    "scales. Helium calculations separate radial and angular convergence: an essentially saturated s-sector "
    "remains about 2.47e-2 Ha above the nonrelativistic limit, whereas local electron-coalescence observables "
    "converge much more slowly than the total energy. Lithium and beryllium tests show rapid saturation of the "
    "one-particle radial sector near the Hartree--Fock limit while leaving substantially larger correlation "
    "residuals. These results motivate explicit pair coordinates and a low-rank mode-correlation layer. The "
    "central open test is whether ranks R = 1--3 can reproduce the effect of much larger orbital, CI, or "
    "partial-wave spaces for several independent observables."
)

add_section("Abstract", [abstract])

add_section("1. Problem statement", [
    "Conventional electronic-structure calculations increase accuracy by enlarging one-particle bases, the "
    "maximum angular momentum, the number of configurations, or the explicitly correlated function space. The "
    "number of mathematical functions, however, is not the same as the number of physically distinguishable "
    "directions required by the data. The inverse question addressed here is therefore: what is the smallest "
    "model whose predicted observables agree with a reference vector within a prescribed tolerance?",
    "Three counts must be kept separate: N_basis, the number of functions in the representation; N_par, the "
    "number of adjustable parameters; and N_ident, the number of directions that are actually distinguishable "
    "from the selected observables. The working hypothesis is that the effective correlation rank of small atoms "
    "can be much lower than the size of a conventional orbital or configuration expansion needed to reach the "
    "same numerical accuracy."
], equations=[
    "D = {D_1, D_2, ..., D_N},",
    "D_M \u2248 D_ref  within the target tolerance,",
    "N_ident(tau) = #{s_i > tau}."
])

add_section("2. Static multiscale representation and dynamic extension", [
    "The numerical evidence in this preprint concerns the static sector. A dynamic response formulation is "
    "included only to clarify how the same latent-mode idea could be tested spectroscopically. An effective field "
    "is expanded in spatial modes with time-dependent amplitudes. In linear response, measured resonances are "
    "normal modes of the coupled system rather than direct labels of independent microscopic objects.",
    "If modes are partitioned into resolved and deeper sectors, eliminating the latter produces a self-energy. "
    "At low frequency this self-energy may only renormalize the shallow model; near the hidden sector's intrinsic "
    "scale it becomes frequency-dependent and the reduced model fails. Effective structural depth is therefore "
    "operational: it is revealed by the successive breakdown of simpler models as the resolution of the probe is "
    "increased."
], equations=[
    "Phi(r,t) = sum_alpha q_alpha(t) phi_alpha(r),",
    "M q_ddot + Gamma q_dot + K q = B f(t),",
    "q(omega) = [K - omega^2 M - i omega Gamma]^(-1) B f(omega),",
    "chi_eff(omega) = C [K - omega^2 M - i omega Gamma]^(-1) B,",
    "K = [[Omega_1^2, g], [g, Omega_2^2]],",
    "omega_pm^2 = (Omega_1^2 + Omega_2^2)/2 +/- sqrt(((Omega_1^2 - Omega_2^2)/2)^2 + g^2),",
    "Kcal(omega) = [[A(omega), G], [G^dagger, F(omega)]],",
    "A_eff(omega) = A(omega) - Sigma(omega),    Sigma(omega) = G F^(-1)(omega) G^dagger."
])

add_section("3. Exponential radial modes", [
    "The basic radial primitive is an exponential mode multiplied by the appropriate angular factor. Hydrogen "
    "provides an analytic check. Its exact radial function contains an associated Laguerre polynomial. For "
    "circular states, l = n - 1, this polynomial is constant, so the exact state lies in the primitive class. "
    "States with radial nodes can be represented by a short multiscale combination of nearby exponentials. When "
    "two exponents become close, their difference approximates a scale derivative; hence several basis functions "
    "need not correspond to several identifiable physical modes."
], equations=[
    "phi_lm(r) = N_l r^l exp(-zeta r) Y_l^m(Omega),    zeta = 1/b,",
    "R_nl(r) proportional to r^l L_{n-l-1}^{2l+1}(2r/(n a_0)) exp[-r/(n a_0)],",
    "R_{n,n-1}(r) proportional to r^{n-1} exp[-r/(n a_0)],",
    "R_l(r) = r^l sum_{k=1}^M c_k exp(-zeta_k r),",
    "exp[-(zeta+delta)r] - exp[-(zeta-delta)r] = -2 delta r exp(-zeta r) + O(delta^3)."
])

add_section("4. One-electron validation", [
    "A geometric set of exponential functions reproduces the low-lying hydrogen spectrum with errors from about "
    "10^-8 to 10^-6 Ha for the lowest states. The error grows for high and diffuse states when the scale range "
    "and grid density are fixed. This is interpreted as incomplete coverage of the existing radial space, not as "
    "evidence for a new physical coordinate. Nodal states are accurately represented by a few nearly coincident "
    "scales, but the resulting Gram matrices are ill-conditioned; this again supports the distinction between "
    "basis size and identifiable rank."
], table={
    "headers": ["State", "E_exact (Ha)", "E_calc (Ha)", "|Delta E| (Ha)"],
    "rows": [
        ["1s", "-0.5000000000", "-0.4999999532", "4.68e-8"],
        ["2s", "-0.1250000000", "-0.1249998700", "1.30e-7"],
        ["3s", "-0.0555555556", "-0.0555546496", "9.06e-7"],
        ["2p", "-0.1250000000", "-0.1249981200", "1.88e-6"],
        ["6d", "-0.0138888889", "-0.0137458889", "1.43e-4"],
    ]
})

add_section("5. Helium: separating radial and correlation complexity", [
    "For helium, the single-scale product wave function has a simple analytic variational minimum. It improves "
    "the gross orbital scale but leaves a large correlation residual. Expanding only the radial s-sector brings "
    "the energy close to the saturated J = 0 benchmark, but the remaining difference to the full nonrelativistic "
    "energy is about 2.47e-2 Ha. Thus the main missing contribution is not removed by adding more purely radial "
    "s-exponentials.",
    "The partial-wave sequence shows where this residual goes. The p, d, and f channels recover roughly 98.4% "
    "of the angular correlation energy. At the same time, the electron-electron contact density converges much "
    "more slowly. This demonstrates that structural depth is not a property of an atom alone; it is a property of "
    "the pair consisting of the system and the observable."
], equations=[
    "Psi_zeta = exp[-zeta(r_1+r_2)],",
    "E(zeta) = zeta^2 - 4 zeta + (5/8) zeta = zeta^2 - (27/8) zeta,",
    "zeta_opt = 27/16 = 1.6875,    E_1scale = -729/256 = -2.84765625 Ha,",
    "E_NR(He) = -2.90372437703412 Ha,",
    "E_{s-only} ~= -2.878987151 Ha,    E_{J=0} = -2.879028766 Ha,",
    "E_{J=0} - E_NR ~= 0.024695611 Ha = 24.696 mHa,",
    "Delta E_L ~ A_E/(L+1/2)^4 + B_E/(L+1/2)^5 + ...,",
    "Delta D_L ~ A_delta/(L+1/2)^2 + ...,    D_ee = <delta(r_1-r_2)> ."
], table={
    "headers": ["L_max", "E_L (Ha)", "Energy error (mHa)", "D_ee rel. error"],
    "rows": [
        ["0", "-2.879028766", "24.696", "46.47%"],
        ["1", "-2.900516246", "3.208", "20.79%"],
        ["2", "-2.902766852", "0.958", "13.64%"],
        ["3", "-2.903321084", "0.403", "10.17%"],
        ["12", "-2.903712882", "0.0115", "3.10%"],
    ]
})

add_section("6. Explicit inter-electronic coordinates", [
    "The slow partial-wave convergence near electron-electron coalescence motivates using r_ij as an explicit "
    "pair coordinate. For opposite-spin electrons, Kato's cusp condition fixes the linear term of the wave "
    "function at r_12 = 0. A Padé Jastrow factor can impose this local structure analytically, leaving only the "
    "longer-range correlation scales variational. The pair coordinate should therefore be treated as a state "
    "coordinate of an electron pair, not as another one-electron radial scale."
], equations=[
    "r_12 = |r_1 - r_2|,",
    "Psi = Psi_0 exp[J_2],    J_2 = sum_{i<j} u_{sigma_i sigma_j}(r_ij),",
    "(partial ln Psi / partial r_12)_{r_12=0} = 1/2  for opposite-spin pairs,",
    "u_{up down}(r) = (r/2)/(1 + b_{up down} r),",
    "u_{up up}(r) = (r/4)/(1 + b_{up up} r)."
])

add_section("7. Low-rank mode correlation", [
    "The stronger hypothesis is not merely that correlation can be expanded in a sufficiently large set of "
    "functions; that is a completeness statement. The nontrivial claim is that the observed correlation response "
    "may have small effective rank. If the internal radial probes are f_alpha(r), a full quadratic mode-coupling "
    "matrix contains O(M^2) coefficients. A low-rank factorization replaces it by a few collective directions. "
    "The rank R, not the original number of primitives, is the candidate physically meaningful complexity measure.",
    "The mode-correlation layer is chosen cusp-neutral so that it does not re-fit the short-range electron-electron "
    "cusp already imposed by J_2. This separation is important: otherwise an apparent gain from J_mode might be "
    "only another short-range Jastrow improvement rather than evidence for a low-rank coupling among internal modes."
], equations=[
    "J_mode = sum_{i<j} sum_{p=1}^R lambda_p h_p(r_i) h_p(r_j) g_p(r_ij),",
    "h_p(r) = sum_alpha v_{p alpha} f_alpha(r),",
    "C_{alpha beta} = sum_{p=1}^R lambda_p v_{p alpha} v_{p beta},    R << M,",
    "g_p(r_ij) = r_ij^2 exp(-gamma_p r_ij),    g_p'(0) = 0."
])

add_section("8. Lithium and beryllium: radial saturation near the Hartree--Fock sector", [
    "Lithium and beryllium test whether the same separation persists in atoms with distinct shell structure. "
    "Two-scale core-valence models already identify compact and diffuse radial scales. Enlarging the purely "
    "radial SCF space brings the energy close to the Hartree--Fock benchmarks, while the residual between the "
    "Hartree--Fock limit and the high-accuracy nonrelativistic energy remains much larger. The lithium sequence "
    "contains small negative signed gaps at large N; these points are treated as a numerical-conditioning warning, "
    "not as proof of microhartree variational accuracy. The robust conclusion is scale separation, not the last "
    "digits of the SCF energies."
], equations=[
    "Delta_HF(N) = E_SCF(N) - E_HF,",
    "E_HF^Li = -7.432726930729758 Ha,    E_NR^Li = -7.47806032310 Ha,",
    "Delta E_corr^Li = E_HF^Li - E_NR^Li = 0.045333392370242365 Ha,",
    "E_HF^Be = -14.5730231683164 Ha,    E_NR^Be = -14.6673564949 Ha,",
    "Delta E_corr^Be = E_HF^Be - E_NR^Be = 0.09433332658359994 Ha."
], table={
    "headers": ["System", "radial / HF-sector residual", "correlation residual"],
    "rows": [
        ["He", "~0.042 mHa to saturated J=0", "~24.70 mHa"],
        ["Li", "~0.138 mHa at N=10; larger N conditioned", "45.333 mHa"],
        ["Be", "0.00417 mHa at N=14", "94.333 mHa"],
    ]
})

add_section("9. Observable-dependent structural depth and identifiability", [
    "A model should be judged by a vector of observables, not by the ground-state energy alone. The local energy "
    "variance, one-electron density, pair distributions, contact density, polarizability, oscillator strengths, "
    "and response sum rules provide independent constraints. The identifiable rank can be estimated from the "
    "spectrum of the sensitivity matrix after scaling observables by their uncertainty or target tolerance.",
    "If the residual has a component orthogonal to the current model tangent space, parameter re-optimization "
    "cannot remove it. A new structural direction is justified only when its sensitivity projects onto that "
    "orthogonal residual. This prevents mechanical basis growth from being mistaken for structural explanation."
], equations=[
    "O = {E, Var(E_L), rho(r), P_updown(r), P_upup(r), <delta(r_ij)>, alpha, f_n, ...},",
    "E_L(R) = H Psi(R) / Psi(R),    Var(E_L) = 0 for an exact eigenstate,",
    "r_k = D_ref - D(M_k),    R_k = sqrt(r_k^T C_D^{-1} r_k),",
    "J_ij = partial D_i / partial theta_j,    J_tilde = C_D^{-1/2} J,",
    "J_tilde = U Sigma V^T,    N_ident(tau) = #{s_i > tau},",
    "N_O^* = min{N : |O_N - O_ref| < tau_O},",
    "D_eff = D(q_max, omega_max, Delta q, Delta omega, {O_j})."
])

add_section("10. Nested tests and falsification criteria", [
    "The proposed static validation sequence is A -> B -> C_1 -> C_2 -> C_3 -> C_4 for He, Li, and Be. Model A "
    "contains antisymmetrized multiscale orbitals only. Model B adds a cusp-correct pair coordinate. Model C_R "
    "adds a rank-R cusp-neutral mode-correlation layer. For each transition, the direct contribution of the new "
    "structure should be separated from the energy lowering caused by re-optimizing older parameters.",
    "The model is not confirmed if the required mode rank grows as fast as the conventional basis or if energy "
    "improves while independent local observables remain poor. A strong positive result would require small "
    "residuals for several observables, stable correlation directions under changes of basis and optimizer, and "
    "N_ident(model) much smaller than N_ident(conventional) at the same tolerance."
], equations=[
    "Psi_A = D[phi_a^multi],",
    "Psi_B = Psi_A exp(J_2),",
    "Psi_C = Psi_A exp(J_2 + J_mode),",
    "Delta E_new = E_k - E_{k+1}^{frozen},",
    "Delta E_relax = E_{k+1}^{frozen} - E_{k+1}^{relaxed},",
    "C_corr(tau) = N_ident^conventional(tau) / N_ident^{r_ij}(tau),",
    "Positive test: R_mode^* << N_conventional.  Negative test: R_mode^* ~ N_basis or R_mode^* ~ N_pair."
])

add_section("11. Conclusion", [
    "The current calculations support a restricted, testable conclusion. Multiscale exponential functions compactly "
    "represent one-electron radial structure, including nodal states. In many-electron atoms, radial saturation by "
    "itself does not remove the main correlation residual. Helium demonstrates that global energy and local "
    "electron coalescence resolve different structural depths: a space nearly saturated for energy can still be "
    "inadequate for the contact density. Lithium and beryllium show the same separation between the radial "
    "Hartree--Fock sector and the correlation residual.",
    "The next decisive experiment is the optimized A/B/C_R sequence for He, Li, and Be with several observables. "
    "If a small and stable rank R reproduces the effect of a much larger conventional representation, the model "
    "acts as a low-rank structural probe. If the required rank grows with the number of primitives, electron pairs, "
    "or configurations, that outcome defines the natural boundary of the approach. The central question is thus "
    "not what an electron shell is made of, but what minimum dimension of interacting latent structure is required "
    "by the observables at a specified resolution."
])

refs = [
    "Kato, T. (1957). On the eigenfunctions of many-particle systems in quantum mechanics. Communications on Pure and Applied Mathematics, 10, 151--177. https://doi.org/10.1002/cpa.3160100201",
    "Schwartz, C. (1962). Importance of angular correlations between atomic electrons. Physical Review, 126, 1015. https://doi.org/10.1103/PhysRev.126.1015",
    "Schwartz, C. (1962). Ground state of the helium atom. Physical Review, 128, 1146. https://doi.org/10.1103/PhysRev.128.1146",
    "Sims, J. S., & Hagstrom, S. A. (2002). High precision Hy-CI variational calculations for the ground state of neutral helium and helium-like ions. International Journal of Quantum Chemistry, 90.",
    "Yan, Z.-C., & Drake, G. W. F. (1995). Eigenvalues and expectation values for the 1s^2 2s 2S, 1s^2 2p 2P, and 1s^2 3d 2D states of lithium. Physical Review A, 52, 3711--3717. https://doi.org/10.1103/PhysRevA.52.3711",
    "King, F. W. (1999). High-precision calculations for the lithium atom. Advances in Atomic, Molecular, and Optical Physics, 40, 57--112. https://doi.org/10.1016/S1049-250X(08)60111-1",
    "Hatano, Y., & Yamamoto, S. (2025). Accuracy of Hartree--Fock energies and physical properties calculated using Lambda functions for helium, lithium, and beryllium atoms. Journal of Computer Chemistry, Japan - International Edition, 11, Article 2024-0032. https://doi.org/10.2477/jccjie.2024-0032",
    "Puchalski, M., Pachucki, K., & Komasa, J. (2013). Testing quantum electrodynamics in the lowest singlet states of beryllium atom. Physical Review A, 87, 030502(R). https://doi.org/10.1103/PhysRevA.87.030502",
    "Puchalski, M., Piszczatowski, K., Komasa, J., Jeziorski, B., & Szalewicz, K. (2016). Theoretical determination of the polarizability dispersion and the refractive index of helium. Physical Review A, 93, 032515. https://doi.org/10.1103/PhysRevA.93.032515",
]


def build_markdown():
    lines = [f"# {TITLE}", "", AUTHOR, "", DATE, ""]
    for sec in sections:
        lines.append(f"## {sec['title']}")
        lines.append("")
        for p in sec["paras"]:
            lines.append(p)
            lines.append("")
        for e in sec["equations"]:
            lines += ["", pretty_formula(e), ""]
        if sec.get("table"):
            h = sec["table"]["headers"]
            lines.append("| " + " | ".join(h) + " |")
            lines.append("|" + "|".join(["---"] * len(h)) + "|")
            for row in sec["table"]["rows"]:
                lines.append("| " + " | ".join(row) + " |")
            lines.append("")
    lines.append("## References")
    lines.append("")
    for i, r in enumerate(refs, 1):
        lines.append(f"{i}. {r}")
    lines.append("")
    lines.append("## Source and status note")
    lines.append("This manuscript is a cleaned English preprint draft based on the supplied Russian source file. Some numerical values are model outputs supplied by the author and should be accompanied by reproducible calculation files before formal journal submission.")
    MD.write_text("\n".join(lines), encoding="utf-8")


def para(text, style):
    return Paragraph(escape(text), style)


def pretty_formula(s: str) -> str:
    """Turn the internal ASCII equation notes into readable display math for PDF."""
    replacements = {
        "Phi": "Φ", "phi": "φ", "Psi": "Ψ", "psi": "ψ", "Omega": "Ω",
        "omega": "ω", "Gamma": "Γ", "Sigma": "Σ", "Delta": "Δ", "delta": "δ",
        "alpha": "α", "beta": "β", "gamma": "γ", "zeta": "ζ", "lambda": "λ",
        "theta": "θ", "tau": "τ", "epsilon": "ε", "nabla": "∇", "partial": "∂",
        "dagger": "†", "proportional to": "∝", "~=": "≈", "!=": "≠", "<<": "≪",
        ">>": "≫", "->": "→", "+/-": "±", "sum_": "∑_", "sqrt": "√",
        "exp": "e^", "within the target tolerance": "within the target tolerance",
    }
    out = s
    special = {
        "M q_ddot + Gamma q_dot + K q = B f(t),": "M q̈ + Γ q̇ + K q = B f(t),",
        "q(omega) = [K - omega^2 M - i omega Gamma]^(-1) B f(omega),": "q(ω) = [K − ω²M − iωΓ]⁻¹ B f(ω),",
        "chi_eff(omega) = C [K - omega^2 M - i omega Gamma]^(-1) B,": "χ_eff(ω) = C [K − ω²M − iωΓ]⁻¹ B,",
        "K = [[Omega_1^2, g], [g, Omega_2^2]],": "K = ( Ω₁²   g ;  g   Ω₂² ),",
        "Kcal(omega) = [[A(omega), G], [G^dagger, F(omega)]],": "𝒦(ω) = ( A(ω)   G ;  G†   F(ω) ),",
        "A_eff(omega) = A(omega) - Sigma(omega),    Sigma(omega) = G F^(-1)(omega) G^dagger.": "A_eff(ω) = A(ω) − Σ(ω),     Σ(ω) = G F⁻¹(ω)G†.",
        "omega_pm^2 = (Omega_1^2 + Omega_2^2)/2 +/- sqrt(((Omega_1^2 - Omega_2^2)/2)^2 + g^2),": "ω±² = (Ω₁² + Ω₂²)/2 ± √{[(Ω₁² − Ω₂²)/2]² + g²},",
        "Phi(r,t) = sum_alpha q_alpha(t) phi_alpha(r),": "Φ(r,t) = ∑_α q_α(t) φ_α(r),",
    }
    if out in special:
        return special[out]
    for a, b in replacements.items():
        out = out.replace(a, b)
    out = out.replace("^2", "²").replace("^3", "³").replace("^4", "⁴").replace("^5", "⁵")
    out = out.replace("^(-1)", "⁻¹").replace("^{-1}", "⁻¹")
    out = out.replace(" - ", " − ").replace(" ~= ", " ≈ ")
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Serif" if "Serif" in pdfmetrics.getRegisteredFontNames() else "Times-Roman", 9)
    canvas.drawString(2.0 * cm, 1.2 * cm, "Preprint draft")
    canvas.drawRightString(19.0 * cm, 1.2 * cm, str(canvas.getPageNumber()))
    canvas.restoreState()


def build_pdf():
    styles = getSampleStyleSheet()
    base = "Serif" if "Serif" in pdfmetrics.getRegisteredFontNames() else "Times-Roman"
    bold = "SerifBold" if "SerifBold" in pdfmetrics.getRegisteredFontNames() else "Times-Bold"
    mono = "Mono" if "Mono" in pdfmetrics.getRegisteredFontNames() else "Courier"
    styles.add(ParagraphStyle(name="TitleX", parent=styles["Title"], fontName=bold, fontSize=17, leading=21, alignment=TA_CENTER, spaceAfter=12))
    styles.add(ParagraphStyle(name="Author", parent=styles["Normal"], fontName=base, fontSize=11, leading=14, alignment=TA_CENTER, spaceAfter=6))
    styles.add(ParagraphStyle(name="BodyX", parent=styles["BodyText"], fontName=base, fontSize=10.6, leading=14.2, alignment=TA_JUSTIFY, firstLineIndent=0.35 * cm, spaceAfter=6))
    styles.add(ParagraphStyle(name="HeadingX", parent=styles["Heading1"], fontName=bold, fontSize=13, leading=16, spaceBefore=12, spaceAfter=8))
    eq_style = ParagraphStyle(name="Eq", fontName=base, fontSize=10.2, leading=13, alignment=TA_CENTER, leftIndent=0.5 * cm, rightIndent=0.5 * cm, spaceBefore=4, spaceAfter=7, backColor=colors.whitesmoke, borderColor=colors.lightgrey, borderWidth=0.3, borderPadding=5)
    doc = SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=2.0 * cm, leftMargin=2.0 * cm, topMargin=2.0 * cm, bottomMargin=1.8 * cm, title=TITLE, author=AUTHOR)
    story = [Paragraph(escape(TITLE), styles["TitleX"]), Paragraph(escape(AUTHOR), styles["Author"]), Paragraph(escape(DATE), styles["Author"]), Spacer(1, 0.4 * cm)]
    for sec in sections:
        story.append(Paragraph(escape(sec["title"]), styles["HeadingX"]))
        for p in sec["paras"]:
            story.append(para(p, styles["BodyX"]))
        for e in sec["equations"]:
            story.append(Paragraph(escape(pretty_formula(e)), eq_style))
        if sec.get("table"):
            data = [sec["table"]["headers"]] + sec["table"]["rows"]
            tbl = Table(data, repeatRows=1, hAlign="LEFT")
            tbl.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, 0), bold),
                ("FONTNAME", (0, 1), (-1, -1), base),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]))
            story += [Spacer(1, 0.15 * cm), tbl, Spacer(1, 0.25 * cm)]
    story.append(PageBreak())
    story.append(Paragraph("References", styles["HeadingX"]))
    for i, r in enumerate(refs, 1):
        story.append(para(f"{i}. {r}", styles["BodyX"]))
    story.append(Paragraph("Source and status note", styles["HeadingX"]))
    story.append(para("This manuscript is a cleaned English preprint draft based on the supplied Russian source file. Some numerical values are model outputs supplied by the author and should be accompanied by reproducible calculation files before formal journal submission. The formula blocks are kept in explicit mathematical notation to avoid ambiguity in the PDF generator.", styles["BodyX"]))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build_markdown()
    build_pdf()
    print(PDF.resolve())
    print(MD.resolve())
