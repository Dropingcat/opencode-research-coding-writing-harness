# Supplementary Appendix: Numerical Checks and Calculation Workflow for the Multiscale Correlation--Mode Model

Author: [add author name and affiliation before upload]

Supplementary preprint appendix, 30 August 2026

## A.1 Purpose and status of this appendix

This appendix records the calculation logic behind the main preprint. Its role is to make clear which claims are analytical checks, which are numerical model outputs, and which are literature benchmarks used for comparison. It is not presented as a complete reproducibility package: source code, input files, random seeds, quadrature settings, convergence thresholds, and optimizer logs should still be deposited separately before journal submission.

The central numerical question is whether radial multiscale flexibility saturates earlier than the correlation sector, and whether an explicit pair-coordinate and low-rank mode-correlation layer can later compress the larger conventional partial-wave or configuration space. The calculations below support the first part of this separation. The low-rank C_R test is deliberately marked as not yet completed.

## A.2 Error definitions and sign conventions

For a calculated energy E_M and a reference energy E_ref, the absolute energy error and the error in millihartree are defined in the usual way. For Hartree--Fock convergence in Li and Be, the signed gap is retained rather than replaced by an absolute value, because a negative value flags either conditioning error, benchmark mismatch, or a non-variational detail of the finite implementation. Such points must not be described as strict variational convergence from above.

For nested models, a negative increment Delta E_k = E_k - E_{k-1} means that the variational energy has improved. For local observables, relative error is used because the absolute scale depends on the observable.


eψlon_E = |E_M − E_ref|,


eψlon_E^{mHa} = 10³ |E_M − E_ref|,


Δ_HF(N) = E_SCF(N) − E_HF,


Δ E_k = E_k − E_{k-1},


F_k = (E_{M0} − E_{Mk})/(E_{M0} − E_ref),


eψlon_O = |O_M − O_ref|/|O_ref|.

## A.3 Hydrogen one-electron benchmark

Hydrogen is used as a one-electron sanity check. In atomic units the Hamiltonian and exact energy spectrum are known analytically. The exponential primitive r^l exp(-zeta r) exactly contains all circular hydrogenic states with l = n - 1 when zeta = 1/(n a_0). Nodal states are represented by short combinations of nearby exponential scales. This validates the radial function class before electron-electron correlation is introduced.

The geometric multiscale grid used in the preliminary run contained about 36 exponential scales over roughly b = 0.08 to 80 a_0, with zeta = 1/b. Errors increase for more diffuse high-n states because the finite grid does not cover all large radii with equal density. This is a basis-coverage issue, not evidence for a missing correlation coordinate.


H = −(1/2)∇² − 1/r,


E_n = -1/(2 n²),


R_{l,ζ}(r) = r^l e^(-ζ r),


R_nl(r) ∝ r^l L_{n-l-1}^{2l+1}(2r/(n a_0)) e^[-r/(n a_0)],


For l = n − 1:  R_{n,n-1}(r) ∝ r^{n-1} e^[-r/(n a_0)].

**Hydrogen energy checks**

| State | E_exact (Ha) | E_calc (Ha) | |Delta E| (Ha) |
|---|---|---|---|
| 1s | -0.5000000000 | -0.4999999532 | 4.68e-8 |
| 2s | -0.1250000000 | -0.1249998700 | 1.30e-7 |
| 3s | -0.0555555556 | -0.0555546496 | 9.06e-7 |
| 4s | -0.0312500000 | -0.0312475400 | 2.46e-6 |
| 2p | -0.1250000000 | -0.1249981200 | 1.88e-6 |
| 3p | -0.0555555556 | -0.0555531956 | 2.36e-6 |
| 4p | -0.0312500000 | -0.0312424000 | 7.60e-6 |
| 5p | -0.0200000000 | -0.0199667000 | 3.33e-5 |
| 3d | -0.0555555556 | -0.0555184556 | 3.71e-5 |
| 6d | -0.0138888889 | -0.0137458889 | 1.43e-4 |

## A.4 Representation of radial nodes

Nodal states were fitted with sums of nearby exponentials. The small L2 errors show that the class is flexible enough, while the very large Gram condition numbers warn that basis count and identifiable rank are not the same quantity. Close exponents generate derivative-like directions rather than clearly independent physical modes.


R_nl^{(M)}(r) = r^l ∑_{k=1}^M c_k e^(-r/b_k),


e^[-(ζ+δ)r] − e^[-(ζ-δ)r] = -2 δ r e^(-ζ r) + O(δ³),


N_basis ≠ N_ident.

**Nodal-state fits and conditioning**

| State | M | L2 error | optimized b_k (a0) | Gram condition |
|---|---|---|---|---|
| 2s | 2 | 8.446e-11 | 1.99999019; 2.00000981 | 5.54e10 |
| 3p | 2 | 5.215e-11 | 2.99998652; 3.00001348 | 3.96e10 |
| 3s | 3 | 1.767e-8 | 2.99946905; 3.00010011; 3.00043087 | ~1e15 |

## A.5 Helium one-scale variational check

The one-scale helium product function is included because it gives a transparent analytic baseline. It optimizes the shared radial scale but cannot describe electron-electron correlation. The remaining error relative to the high-accuracy nonrelativistic energy is about 56.07 mHa.


Ψ_ζ = e^[-ζ(r_1+r_2)],


E(ζ) = ζ² − 4 ζ + (5/8) ζ = ζ² − (27/8) ζ,


dE/dζ = 2 ζ − 27/8 = 0,


ζ_opt = 27/16 = 1.6875,


E_1scale = -729/256 = -2.84765625 Ha,


E_NR(He) = -2.90372437703412 Ha,


eψlon = 0.0560681270 Ha = 56.07 mHa.

## A.6 Helium radial s-sector saturation

The next check asks whether the helium error is merely radial. A two-electron CI expansion in a multiscale s-exponential basis approaches the saturated J = 0 benchmark to about 4.16e-5 Ha at N = 14. The remaining difference between the saturated J = 0 energy and the full nonrelativistic energy is about 24.696 mHa, almost 600 times larger than the residual radial error in the reported N = 14 calculation. This is the main numerical separation motivating explicit correlation coordinates.


E_{J=0} = -2.879028766 Ha,


|E_{N=14} − E_{J=0}| = |-2.878987151 + 2.879028766| = 4.1615e-5 Ha = 0.0416 mHa,


E_{J=0} − E_NR = 0.0246956110 Ha = 24.696 mHa,


24.696/0.0416 ≈ 594.

**Helium s-sector radial sequence**

| N primitives | E_N (Ha) |
|---|---|
| 4 | -2.862892 |
| 6 | -2.878018 |
| 8 | -2.878812 |
| 10 | -2.878965 |
| 12 | -2.878974 |
| 14 | -2.878987151 |

## A.7 Helium partial-wave energy convergence

Published radial-saturated partial-wave values show that the first angular channels remove most of the missing global correlation energy. The p channel alone recovers about 87.0% of the angular correction relative to J = 0; p+d+f recover about 98.4%. This suggests that the total energy has a comparatively low effective angular depth.


Δ E_{L=1} = -2.900516246 − (-2.879028766) = -0.021487480 Ha,


Δ E_L ~ A_E/(L+1/2)⁴ + B_E/(L+1/2)⁵ + ...,


Fit over L=6...12: A_E ≈ -0.074304, B_E ≈ -0.02873.

**Helium partial-wave energy sequence**

| L_max | E_L (Ha) | error to E_NR (mHa) | recovered from L=0 (%) |
|---|---|---|---|
| 0 | -2.879028766 | 24.6956 | 0.00 |
| 1 | -2.900516246 | 3.2081 | 87.01 |
| 2 | -2.902766852 | 0.9575 | 96.12 |
| 3 | -2.903321084 | 0.4033 | 98.37 |
| 4 | -2.903518601 | 0.2058 | 99.17 |
| 5 | -2.903605710 | 0.1187 | 99.52 |
| 6 | -2.903649884 | 0.0745 | 99.70 |
| 7 | -2.903674609 | 0.0498 | 99.80 |
| 8 | -2.903689506 | 0.0349 | 99.86 |
| 9 | -2.903699007 | 0.0254 | 99.90 |
| 10 | -2.903705349 | 0.0190 | 99.92 |
| 11 | -2.903709741 | 0.0146 | 99.94 |
| 12 | -2.903712882 | 0.0115 | 99.95 |

## A.8 Helium electron-electron contact density

The same partial-wave spaces converge much more slowly for the local contact observable D_ee = <delta(r_1-r_2)>. At L_max = 3 the energy has recovered more than 98% of the angular correction, but the contact-density error is still about 10.17%. Even at L_max = 12 it remains about 3.10%. This directly supports observable-dependent structural depth.


D_ee = <δ(r_1-r_2)>,


D_ee^{ref} ≈ 0.106345371 a_0^{-3},


Δ D_L ~ A_δ/(L+1/2)² + ...,


Fit: A_δ ≈ -0.04299.

**Helium contact-density convergence**

| L_max | D_ee (a0^-3) | relative error (%) |
|---|---|---|
| 0 | 0.155763804 | 46.47 |
| 1 | 0.128451020 | 20.79 |
| 2 | 0.120845876 | 13.64 |
| 3 | 0.117159843 | 10.17 |
| 4 | 0.114973165 | 8.11 |
| 5 | 0.113523543 | 6.75 |
| 6 | 0.112491488 | 5.78 |
| 7 | 0.111719074 | 5.05 |
| 8 | 0.111119165 | 4.49 |
| 9 | 0.110639719 | 4.04 |
| 10 | 0.110247727 | 3.67 |
| 11 | 0.109921236 | 3.36 |
| 12 | 0.109645079 | 3.10 |

## A.9 Higher-order physical scales for helium

The partial-wave residual can be compared with leading relativistic and QED energy scales. This comparison does not validate the wave function by itself, but it gives a physically meaningful stopping criterion for a purely nonrelativistic angular expansion. In the listed sequence, L_max = 6 is the first level below the leading relativistic scale, and L_max = 10 is the first level below the leading QED energy scale.


|δ E_rel| ≈ 1.04e-4 Ha = 0.104 mHa,


|δ E_QED| ≈ 2.23e-5 Ha = 0.0223 mHa,


At L=6: energy residual ≈ 0.0745 mHa < 0.104 mHa,


At L=10: energy residual ≈ 0.0190 mHa < 0.0223 mHa.

## A.10 Lithium radial model and Hartree--Fock gap

Lithium introduces a core-valence shell structure. A two-scale model gives compact and diffuse exponents and an external radial node. Increasing the radial SCF space rapidly approaches the Hartree--Fock region, but the large-N sequence contains small negative signed gaps. These are explicitly treated as numerical conditioning or implementation limitations rather than physical improvement below the HF benchmark.


ζ_c = 2.673714,    ζ_v = 0.342989,


b_c = 1/ζ_c ≈ 0.3740 a_0,    b_v = 1/ζ_v ≈ 2.9155 a_0,


r_node ≈ 0.7329 a_0,


E_2scale^Li = -7.400344 Ha,


E_HF^Li = -7.432726930729758 Ha,


E_NR^Li = -7.47806032310 Ha,


Δ E_corr^Li = E_HF^Li − E_NR^Li = 0.045333392370242365 Ha = 45.333392370242365 mHa.

**Li radial SCF signed gaps**

| N | E_SCF (Ha) | Delta_HF (mHa) |
|---|---|---|
| 4 | -7.401342 | 31.38493072975823 |
| 6 | -7.328530 | 104.19693072975811 |
| 8 | -7.425241 | 7.485930729758117 |
| 10 | -7.432589 | 0.13793072975776255 |
| 12 | -7.432743 | -0.016069270242446976 |
| 14 | -7.432746 | -0.01906927024197813 |
| 18 | -7.432744 | -0.017069270241698575 |

## A.11 Beryllium radial model and Hartree--Fock gap

Beryllium shows the same qualitative separation but without negative signed gaps in the listed sequence. The best listed radial SCF point is extremely close to the chosen HF benchmark in energy, whereas the HF-to-nonrelativistic correlation residual is about 94.333 mHa. The ratio should not be overinterpreted as full wave-function accuracy; it only shows that the energy error of the one-particle radial sector is much smaller than the missing correlation energy.


ζ_c = 3.645330,    ζ_v = 0.529716,


b_c ≈ 0.2743 a_0,    b_v ≈ 1.8878 a_0,


r_node ≈ 0.5358 a_0,


E_2scale^Be = -14.502728 Ha,


E_HF^Be = -14.5730231683164 Ha,


E_NR^Be = -14.6673564949 Ha,


Δ E_corr^Be = 0.09433332658359994 Ha = 94.33332658359994 mHa.

**Be radial SCF signed gaps**

| N | E_SCF (Ha) | Delta_HF (mHa) |
|---|---|---|
| 4 | -13.660794 | 912.2291683164008 |
| 6 | -14.314647 | 258.37616831639923 |
| 8 | -14.572447 | 0.5761683163996167 |
| 10 | -14.572133 | 0.8901683164008745 |
| 12 | -14.573009 | 0.014168316399221226 |
| 14 | -14.573019 | 0.004168316399599803 |
| 18 | -14.573003 | 0.020168316400059894 |

## A.12 Summary of the radial/correlation scale separation

Across He, Li, and Be the robust observation is not the last digit of any preliminary implementation, but the separation of scales: radial or Hartree--Fock-sector errors become small much earlier than the correlation residual disappears. This justifies moving to explicit pair coordinates rather than continuing to increase only the radial rank.


eψlon_radial ≪ Δ E_corr.

**Cross-system comparison**

| System | radial / HF-sector residual | correlation residual |
|---|---|---|
| He s-sector | ~0.0416 mHa to saturated J=0 | ~24.696 mHa |
| Li | ~0.138 mHa at N=10; larger N conditioned | 45.333392 mHa |
| Be | 0.004168 mHa at N=14 | 94.333327 mHa |

## A.13 Explicit pair-coordinate layer

The pair coordinate r_ij is introduced to represent the electron-electron coalescence structure directly. For opposite-spin pairs, Kato's cusp condition fixes the first derivative of ln Psi with respect to r_12 at zero separation. Conventional partial-wave expansions approximate this local structure through long angular series; an explicit r_12 term can encode it compactly.


r_ij = |r_i − r_j|,


(1/Ψ) (∂ Ψ / ∂ r_12)|_{r_12=0} = 1/2  for opposite-spin pairs,


Ψ = Ψ_0 [1 + (1/2) r_12 + O(r_12²)],


J_2 = ∑_{i<j} u_{sigma_i sigma_j}(r_ij),


u_{sigma sigma'}(r) = a_{sigma sigma'} r/(1 + b_{sigma sigma'} r),


a_{up down}=1/2,    a_{up up}=1/4.

## A.14 Low-rank mode-correlation test to be run

The next layer asks whether the pair correlation depends on only a few collective combinations of internal radial modes. The full quadratic coupling among M radial probes would scale as O(M^2). A low-rank decomposition replaces this by R collective directions h_p(r). The kernel g_p(r_ij) is chosen cusp-neutral so that this layer does not alter the cusp already imposed by J_2.

At the present stage, no publication-level optimized C_R energies are claimed. Technical A/B/C smoke tests are not included as final data. The decisive test remains He, Li, Be times {A, B, C_1, C_2, C_3, C_4}, evaluated against energy, local-energy variance, pair distributions, contact density, and blind observables.


J_mode = ∑_{i<j} ∑_{p=1}^R λ_p h_p(r_i) h_p(r_j) g_p(r_ij),


h_p(r) = ∑_α v_{p α} f_α(r),


C_{α β} ≈ ∑_{p=1}^R λ_p v_{p α} v_{p β},


g_p(r_ij) = r_ij² e^(-γ_p r_ij),    g_p'(0)=0,


C_1 → C_2 → C_3 → C_4.

## A.15 Identifiable rank and structural compression

The number of coefficients is not the intended complexity measure. The model should be compared to conventional representations through an uncertainty-weighted sensitivity matrix. Singular values below the tolerance do not correspond to experimentally or numerically distinguishable directions. A structural compression coefficient can then compare the effective rank of the conventional representation with that of the pair-coordinate or mode-correlation representation.


O = (O_1, ..., O_m),    θ = (θ_1, ..., θ_p),


J_ij = ∂ O_i / ∂ θ_j,


J_tilde = C_O^{-1/2} J,


J_tilde = U Σ V^T,    Σ = diag(s_1, ..., s_p),


N_ident(τ) = #{s_i > τ},


C(τ) = N_ident^conventional(τ)/N_ident^probe(τ).

## A.16 Frozen/relaxed decomposition

For each model transition, the direct contribution of a new coordinate must be separated from ordinary relaxation of existing parameters. First, old parameters are fixed and the new coordinate is added. Then a full joint reoptimization is performed. Reporting both pieces avoids attributing the effect of parameter relaxation to the physical content of a new coordinate.


M_k → M_{k+1},


Δ E_new = E_k − E_{k+1}^{frozen},


Δ E_relax = E_{k+1}^{frozen} − E_{k+1}^{relaxed},


E_k − E_{k+1}^{relaxed} = Δ E_new + Δ E_relax.

## A.17 Pass/fail criteria

A positive static test requires: saturation of the one-particle multiscale space in model A; statistically significant improvement from A to B; simultaneous reduction of local-energy variance or other independent observables; rapid saturation of B to C_R at small R; and stability of the learned directions under changes of basis and optimization protocol. An energy-only improvement is not sufficient.

A negative result is also meaningful. If the required rank grows with the conventional basis, the number of formal electron pairs, or the number of configurations, then the construction is mainly a reparametrization rather than a low-rank structural probe.


Positive: R_mode^* ≪ N_conventional with eψlon_O < τ_O for several O.


Negative: R_mode^* ~ N_basis, or R_mode^* ~ N_pair, or local observables remain inaccurate.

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

## Reproducibility note
This appendix explains the calculation chain and numerical checks. To remove remaining ambiguity, upload a separate archive with the actual scripts, input parameters, quadrature grids, convergence thresholds, and raw logs used to generate the model-output rows.