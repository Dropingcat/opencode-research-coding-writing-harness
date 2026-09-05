# A Multiscale Correlation--Mode Model of Atomic Electronic Structure as a Probe of Effective Structural Depth

Author: [add author name and affiliation before upload]

Preprint draft for ResearchGate, 30 August 2026

## Abstract

This preprint formulates a finite-dimensional multiscale representation of atomic electronic structure. The goal is not to replace the standard quantum-mechanical description, but to use it as a probe of the minimum number of identifiable latent directions required to reproduce a chosen set of observables. The electronic state is represented by nested spatial modes, explicit inter-electronic coordinates r_ij, and low-rank couplings between internal radial modes. Hydrogen tests show that exponential modes naturally represent one-electron radial structure: circular states with l = n - 1 belong exactly to the selected function class, while nodal states are accurately approximated by short combinations of nearby exponential scales. Helium calculations separate radial and angular convergence: an essentially saturated s-sector remains about 2.47e-2 Ha above the nonrelativistic limit, whereas local electron-coalescence observables converge much more slowly than the total energy. Lithium and beryllium tests show rapid saturation of the one-particle radial sector near the Hartree--Fock limit while leaving substantially larger correlation residuals. These results motivate explicit pair coordinates and a low-rank mode-correlation layer. The central open test is whether ranks R = 1--3 can reproduce the effect of much larger orbital, CI, or partial-wave spaces for several independent observables.

## 1. Problem statement

Conventional electronic-structure calculations increase accuracy by enlarging one-particle bases, the maximum angular momentum, the number of configurations, or the explicitly correlated function space. The number of mathematical functions, however, is not the same as the number of physically distinguishable directions required by the data. The inverse question addressed here is therefore: what is the smallest model whose predicted observables agree with a reference vector within a prescribed tolerance?

Three counts must be kept separate: N_basis, the number of functions in the representation; N_par, the number of adjustable parameters; and N_ident, the number of directions that are actually distinguishable from the selected observables. The working hypothesis is that the effective correlation rank of small atoms can be much lower than the size of a conventional orbital or configuration expansion needed to reach the same numerical accuracy.


D = {D_1, D_2, ..., D_N},


D_M ≈ D_ref  within the target tolerance,


N_ident(τ) = #{s_i > τ}.

## 2. Static multiscale representation and dynamic extension

The numerical evidence in this preprint concerns the static sector. A dynamic response formulation is included only to clarify how the same latent-mode idea could be tested spectroscopically. An effective field is expanded in spatial modes with time-dependent amplitudes. In linear response, measured resonances are normal modes of the coupled system rather than direct labels of independent microscopic objects.

If modes are partitioned into resolved and deeper sectors, eliminating the latter produces a self-energy. At low frequency this self-energy may only renormalize the shallow model; near the hidden sector's intrinsic scale it becomes frequency-dependent and the reduced model fails. Effective structural depth is therefore operational: it is revealed by the successive breakdown of simpler models as the resolution of the probe is increased.


Φ(r,t) = ∑_α q_α(t) φ_α(r),


M q̈ + Γ q̇ + K q = B f(t),


q(ω) = [K − ω²M − iωΓ]⁻¹ B f(ω),


χ_eff(ω) = C [K − ω²M − iωΓ]⁻¹ B,


K = ( Ω₁²   g ;  g   Ω₂² ),


ω±² = (Ω₁² + Ω₂²)/2 ± √{[(Ω₁² − Ω₂²)/2]² + g²},


𝒦(ω) = ( A(ω)   G ;  G†   F(ω) ),


A_eff(ω) = A(ω) − Σ(ω),     Σ(ω) = G F⁻¹(ω)G†.

## 3. Exponential radial modes

The basic radial primitive is an exponential mode multiplied by the appropriate angular factor. Hydrogen provides an analytic check. Its exact radial function contains an associated Laguerre polynomial. For circular states, l = n - 1, this polynomial is constant, so the exact state lies in the primitive class. States with radial nodes can be represented by a short multiscale combination of nearby exponentials. When two exponents become close, their difference approximates a scale derivative; hence several basis functions need not correspond to several identifiable physical modes.


φ_lm(r) = N_l r^l e^(-ζ r) Y_l^m(Ω),    ζ = 1/b,


R_nl(r) ∝ r^l L_{n-l-1}^{2l+1}(2r/(n a_0)) e^[-r/(n a_0)],


R_{n,n-1}(r) ∝ r^{n-1} e^[-r/(n a_0)],


R_l(r) = r^l ∑_{k=1}^M c_k e^(-ζ_k r),


e^[-(ζ+δ)r] − e^[-(ζ-δ)r] = -2 δ r e^(-ζ r) + O(δ³).

## 4. One-electron validation

A geometric set of exponential functions reproduces the low-lying hydrogen spectrum with errors from about 10^-8 to 10^-6 Ha for the lowest states. The error grows for high and diffuse states when the scale range and grid density are fixed. This is interpreted as incomplete coverage of the existing radial space, not as evidence for a new physical coordinate. Nodal states are accurately represented by a few nearly coincident scales, but the resulting Gram matrices are ill-conditioned; this again supports the distinction between basis size and identifiable rank.

| State | E_exact (Ha) | E_calc (Ha) | |Delta E| (Ha) |
|---|---|---|---|
| 1s | -0.5000000000 | -0.4999999532 | 4.68e-8 |
| 2s | -0.1250000000 | -0.1249998700 | 1.30e-7 |
| 3s | -0.0555555556 | -0.0555546496 | 9.06e-7 |
| 2p | -0.1250000000 | -0.1249981200 | 1.88e-6 |
| 6d | -0.0138888889 | -0.0137458889 | 1.43e-4 |

## 5. Helium: separating radial and correlation complexity

For helium, the single-scale product wave function has a simple analytic variational minimum. It improves the gross orbital scale but leaves a large correlation residual. Expanding only the radial s-sector brings the energy close to the saturated J = 0 benchmark, but the remaining difference to the full nonrelativistic energy is about 2.47e-2 Ha. Thus the main missing contribution is not removed by adding more purely radial s-exponentials.

The partial-wave sequence shows where this residual goes. The p, d, and f channels recover roughly 98.4% of the angular correlation energy. At the same time, the electron-electron contact density converges much more slowly. This demonstrates that structural depth is not a property of an atom alone; it is a property of the pair consisting of the system and the observable.


Ψ_ζ = e^[-ζ(r_1+r_2)],


E(ζ) = ζ² − 4 ζ + (5/8) ζ = ζ² − (27/8) ζ,


ζ_opt = 27/16 = 1.6875,    E_1scale = -729/256 = -2.84765625 Ha,


E_NR(He) = -2.90372437703412 Ha,


E_{s-only} ≈ -2.878987151 Ha,    E_{J=0} = -2.879028766 Ha,


E_{J=0} − E_NR ≈ 0.024695611 Ha = 24.696 mHa,


Δ E_L ~ A_E/(L+1/2)⁴ + B_E/(L+1/2)⁵ + ...,


Δ D_L ~ A_δ/(L+1/2)² + ...,    D_ee = <δ(r_1-r_2)> .

| L_max | E_L (Ha) | Energy error (mHa) | D_ee rel. error |
|---|---|---|---|
| 0 | -2.879028766 | 24.696 | 46.47% |
| 1 | -2.900516246 | 3.208 | 20.79% |
| 2 | -2.902766852 | 0.958 | 13.64% |
| 3 | -2.903321084 | 0.403 | 10.17% |
| 12 | -2.903712882 | 0.0115 | 3.10% |

## 6. Explicit inter-electronic coordinates

The slow partial-wave convergence near electron-electron coalescence motivates using r_ij as an explicit pair coordinate. For opposite-spin electrons, Kato's cusp condition fixes the linear term of the wave function at r_12 = 0. A Padé Jastrow factor can impose this local structure analytically, leaving only the longer-range correlation scales variational. The pair coordinate should therefore be treated as a state coordinate of an electron pair, not as another one-electron radial scale.


r_12 = |r_1 − r_2|,


Ψ = Ψ_0 e^[J_2],    J_2 = ∑_{i<j} u_{sigma_i sigma_j}(r_ij),


(∂ ln Ψ / ∂ r_12)_{r_12=0} = 1/2  for opposite-spin pairs,


u_{up down}(r) = (r/2)/(1 + b_{up down} r),


u_{up up}(r) = (r/4)/(1 + b_{up up} r).

## 7. Low-rank mode correlation

The stronger hypothesis is not merely that correlation can be expanded in a sufficiently large set of functions; that is a completeness statement. The nontrivial claim is that the observed correlation response may have small effective rank. If the internal radial probes are f_alpha(r), a full quadratic mode-coupling matrix contains O(M^2) coefficients. A low-rank factorization replaces it by a few collective directions. The rank R, not the original number of primitives, is the candidate physically meaningful complexity measure.

The mode-correlation layer is chosen cusp-neutral so that it does not re-fit the short-range electron-electron cusp already imposed by J_2. This separation is important: otherwise an apparent gain from J_mode might be only another short-range Jastrow improvement rather than evidence for a low-rank coupling among internal modes.


J_mode = ∑_{i<j} ∑_{p=1}^R λ_p h_p(r_i) h_p(r_j) g_p(r_ij),


h_p(r) = ∑_α v_{p α} f_α(r),


C_{α β} = ∑_{p=1}^R λ_p v_{p α} v_{p β},    R ≪ M,


g_p(r_ij) = r_ij² e^(-γ_p r_ij),    g_p'(0) = 0.

## 8. Lithium and beryllium: radial saturation near the Hartree--Fock sector

Lithium and beryllium test whether the same separation persists in atoms with distinct shell structure. Two-scale core-valence models already identify compact and diffuse radial scales. Enlarging the purely radial SCF space brings the energy close to the Hartree--Fock benchmarks, while the residual between the Hartree--Fock limit and the high-accuracy nonrelativistic energy remains much larger. The lithium sequence contains small negative signed gaps at large N; these points are treated as a numerical-conditioning warning, not as proof of microhartree variational accuracy. The robust conclusion is scale separation, not the last digits of the SCF energies.


Δ_HF(N) = E_SCF(N) − E_HF,


E_HF^Li = -7.432726930729758 Ha,    E_NR^Li = -7.47806032310 Ha,


Δ E_corr^Li = E_HF^Li − E_NR^Li = 0.045333392370242365 Ha,


E_HF^Be = -14.5730231683164 Ha,    E_NR^Be = -14.6673564949 Ha,


Δ E_corr^Be = E_HF^Be − E_NR^Be = 0.09433332658359994 Ha.

| System | radial / HF-sector residual | correlation residual |
|---|---|---|
| He | ~0.042 mHa to saturated J=0 | ~24.70 mHa |
| Li | ~0.138 mHa at N=10; larger N conditioned | 45.333 mHa |
| Be | 0.00417 mHa at N=14 | 94.333 mHa |

## 9. Observable-dependent structural depth and identifiability

A model should be judged by a vector of observables, not by the ground-state energy alone. The local energy variance, one-electron density, pair distributions, contact density, polarizability, oscillator strengths, and response sum rules provide independent constraints. The identifiable rank can be estimated from the spectrum of the sensitivity matrix after scaling observables by their uncertainty or target tolerance.

If the residual has a component orthogonal to the current model tangent space, parameter re-optimization cannot remove it. A new structural direction is justified only when its sensitivity projects onto that orthogonal residual. This prevents mechanical basis growth from being mistaken for structural explanation.


O = {E, Var(E_L), rho(r), P_updown(r), P_upup(r), <δ(r_ij)>, α, f_n, ...},


E_L(R) = H Ψ(R) / Ψ(R),    Var(E_L) = 0 for an exact eigenstate,


r_k = D_ref − D(M_k),    R_k = √(r_k^T C_D⁻¹ r_k),


J_ij = ∂ D_i / ∂ θ_j,    J_tilde = C_D^{-1/2} J,


J_tilde = U Σ V^T,    N_ident(τ) = #{s_i > τ},


N_O^* = min{N : |O_N − O_ref| < τ_O},


D_eff = D(q_max, ω_max, Δ q, Δ ω, {O_j}).

## 10. Nested tests and falsification criteria

The proposed static validation sequence is A -> B -> C_1 -> C_2 -> C_3 -> C_4 for He, Li, and Be. Model A contains antisymmetrized multiscale orbitals only. Model B adds a cusp-correct pair coordinate. Model C_R adds a rank-R cusp-neutral mode-correlation layer. For each transition, the direct contribution of the new structure should be separated from the energy lowering caused by re-optimizing older parameters.

The model is not confirmed if the required mode rank grows as fast as the conventional basis or if energy improves while independent local observables remain poor. A strong positive result would require small residuals for several observables, stable correlation directions under changes of basis and optimizer, and N_ident(model) much smaller than N_ident(conventional) at the same tolerance.


Ψ_A = D[φ_a^multi],


Ψ_B = Ψ_A e^(J_2),


Ψ_C = Ψ_A e^(J_2 + J_mode),


Δ E_new = E_k − E_{k+1}^{frozen},


Δ E_relax = E_{k+1}^{frozen} − E_{k+1}^{relaxed},


C_corr(τ) = N_ident^conventional(τ) / N_ident^{r_ij}(τ),


Positive test: R_mode^* ≪ N_conventional.  Negative test: R_mode^* ~ N_basis or R_mode^* ~ N_pair.

## 11. Conclusion

The current calculations support a restricted, testable conclusion. Multiscale exponential functions compactly represent one-electron radial structure, including nodal states. In many-electron atoms, radial saturation by itself does not remove the main correlation residual. Helium demonstrates that global energy and local electron coalescence resolve different structural depths: a space nearly saturated for energy can still be inadequate for the contact density. Lithium and beryllium show the same separation between the radial Hartree--Fock sector and the correlation residual.

The next decisive experiment is the optimized A/B/C_R sequence for He, Li, and Be with several observables. If a small and stable rank R reproduces the effect of a much larger conventional representation, the model acts as a low-rank structural probe. If the required rank grows with the number of primitives, electron pairs, or configurations, that outcome defines the natural boundary of the approach. The central question is thus not what an electron shell is made of, but what minimum dimension of interacting latent structure is required by the observables at a specified resolution.

## References

1. Kato, T. (1957). On the eigenfunctions of many-particle systems in quantum mechanics. Communications on Pure and Applied Mathematics, 10, 151--177. https://doi.org/10.1002/cpa.3160100201
2. Schwartz, C. (1962). Importance of angular correlations between atomic electrons. Physical Review, 126, 1015. https://doi.org/10.1103/PhysRev.126.1015
3. Schwartz, C. (1962). Ground state of the helium atom. Physical Review, 128, 1146. https://doi.org/10.1103/PhysRev.128.1146
4. Sims, J. S., & Hagstrom, S. A. (2002). High precision Hy-CI variational calculations for the ground state of neutral helium and helium-like ions. International Journal of Quantum Chemistry, 90.
5. Yan, Z.-C., & Drake, G. W. F. (1995). Eigenvalues and expectation values for the 1s^2 2s 2S, 1s^2 2p 2P, and 1s^2 3d 2D states of lithium. Physical Review A, 52, 3711--3717. https://doi.org/10.1103/PhysRevA.52.3711
6. King, F. W. (1999). High-precision calculations for the lithium atom. Advances in Atomic, Molecular, and Optical Physics, 40, 57--112. https://doi.org/10.1016/S1049-250X(08)60111-1
7. Hatano, Y., & Yamamoto, S. (2025). Accuracy of Hartree--Fock energies and physical properties calculated using Lambda functions for helium, lithium, and beryllium atoms. Journal of Computer Chemistry, Japan - International Edition, 11, Article 2024-0032. https://doi.org/10.2477/jccjie.2024-0032
8. Puchalski, M., Pachucki, K., & Komasa, J. (2013). Testing quantum electrodynamics in the lowest singlet states of beryllium atom. Physical Review A, 87, 030502(R). https://doi.org/10.1103/PhysRevA.87.030502
9. Puchalski, M., Piszczatowski, K., Komasa, J., Jeziorski, B., & Szalewicz, K. (2016). Theoretical determination of the polarizability dispersion and the refractive index of helium. Physical Review A, 93, 032515. https://doi.org/10.1103/PhysRevA.93.032515

## Source and status note
This manuscript is a cleaned English preprint draft based on the supplied Russian source file. Some numerical values are model outputs supplied by the author and should be accompanied by reproducible calculation files before formal journal submission.