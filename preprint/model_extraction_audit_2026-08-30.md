# Извлечение модели из `диалог.txt` и первичная перепроверка

Дата: 2026-08-30  
Статус: рабочий аудит, не финальный препринт.

## 1. Что именно извлечено

Источник `диалог.txt` содержит историю рождения модели, но не является сам по себе воспроизводимой доказательной базой. Из него извлечены только те элементы, которые повторяются в очищенных файлах препринта и/или поддержаны таблицами CSV.

Базовая модель после очистки имеет вид вложенной последовательности:

\[
A \rightarrow B \rightarrow C_1 \rightarrow C_2 \rightarrow C_3 \rightarrow C_4.
\]

Модель A:

\[
\Psi_A = D[\phi_a^{\rm multi}],
\]

где одночастичные орбитали задаются многомасштабными экспонентами

\[
\phi_a(r)=\sum_{k=1}^{K_a} c_{ak}e^{-\zeta_{ak}r}.
\]

Модель B:

\[
\Psi_B = \Psi_A e^{J_2},
\qquad
J_2=\sum_{i<j}u_{\sigma_i\sigma_j}(r_{ij}),
\]

\[
r_{ij}=|\mathbf r_i-\mathbf r_j|.
\]

Для Padé-Jastrow формы:

\[
u_{\sigma\sigma'}(r)=\frac{a_{\sigma\sigma'}r}{1+b_{\sigma\sigma'}r},
\]

с фиксированными cusp-коэффициентами

\[
a_{\uparrow\downarrow}=\frac12,
\qquad
a_{\uparrow\uparrow}=\frac14.
\]

Модель C:

\[
\Psi_C = \Psi_A\exp(J_2+J_{\rm mode}),
\]

где

\[
J_{\rm mode}
=
\sum_{i<j}\sum_{p=1}^{R}
\lambda_p h_p(r_i)h_p(r_j)g_p(r_{ij}),
\]

\[
h_p(r)=\sum_\alpha v_{p\alpha}f_\alpha(r).
\]

Эквивалентно это низкоранговое разложение матрицы связей внутренних мод:

\[
C_{\alpha\beta}\simeq\sum_{p=1}^{R}\lambda_pv_{p\alpha}v_{p\beta}.
\]

Для отделения mode-correlation от already-imposed cusp используется cusp-neutral kernel:

\[
g_p(r)=r^2e^{-\gamma_pr},
\qquad
g'_p(0)=0.
\]

## 2. Рабочая интерпретация модели

Модель не утверждает, что отдельные экспоненты или моды являются буквальными внутренними объектами оболочки. Безопасная интерпретация:

> Это зонд эффективного числа идентифицируемых корреляционных направлений, необходимых для воспроизведения выбранного набора observables при заданной точности.

Поэтому нужно различать:

\[
N_{\rm basis}\ne N_{\rm parameters}\ne N_{\rm ident}.
\]

Идентифицируемый ранг должен извлекаться из sensitivity/SVD, а не назначаться вручную:

\[
J_{ij}=\frac{\partial O_i}{\partial \theta_j},
\qquad
\widetilde J=C_O^{-1/2}J,
\qquad
\widetilde J=U\Sigma V^T,
\]

\[
N_{\rm ident}(\tau)=\#\{s_i>\tau\}.
\]

Коэффициент структурной компрессии:

\[
C(\tau)=\frac{N_{\rm ident}^{\rm conventional}(\tau)}{N_{\rm ident}^{\rm probe}(\tau)}.
\]

## 3. Что уже подтверждено локальными файлами

### 3.1 Hydrogen

Файлы:

- `hydrogen_spectrum_validation.csv`
- `task1_nodes.csv`
- `task3_formfactor.csv`
- `task7_basis_conditioning.csv`

Проверенные элементы:

- класс `r^l e^{-\zeta r}` аналитически содержит circular hydrogenic states `l=n-1`;
- низкие H-состояния в CSV имеют ошибки порядка `10^-8`--`10^-6 Ha`;
- nodal states воспроизводятся малыми кластерами почти совпадающих экспонент;
- высокая обусловленность Gram matrix подтверждает, что `N_basis` нельзя отождествлять с `N_ident`.

### 3.2 Helium radial sector

Файлы:

- `task2_helium_variational.csv`
- `helium_s_ci_convergence.csv`
- `partial_wave_boundary_table.csv`

Проверенная арифметика:

\[
E_{1scale}=-\frac{729}{256}=-2.84765625\ {\rm Ha}.
\]

Из `helium_s_ci_convergence.csv`:

\[
E_{s-only}(N=14)=-2.878987150965518\ {\rm Ha}.
\]

Из принятого `J=0` benchmark:

\[
E_{J=0}=-2.879028766\ {\rm Ha}.
\]

Разница:

\[
|E_{N=14}-E_{J=0}|=4.1615\times10^{-5}\ {\rm Ha}=0.041615\ {\rm mHa}.
\]

Остаток до full nonrelativistic helium:

\[
E_{J=0}-E_{NR}=0.02469561103412\ {\rm Ha}=24.6956\ {\rm mHa}.
\]

Вывод: radial s-sector почти насыщен, но основной correlation residual остаётся.

### 3.3 Helium partial-wave/contact separation

Файл:

- `partial_wave_boundary_table.csv`

Из таблицы:

- `L=0`: `E=-2.879028766 Ha`, contact relative error `46.47%`;
- `L=3`: `E=-2.903321084 Ha`, energy error `0.4033 mHa`, contact relative error `10.17%`;
- `L=12`: `E=-2.903712882 Ha`, energy error `0.0115 mHa`, contact relative error `3.10%`.

Поддерживаемый вывод:

> Energy and contact density resolve different structural depths; energy converges much faster than electron-electron contact.

### 3.4 Li/Be radial-vs-correlation split

Файлы/таблицы в appendix:

- Li HF: `-7.432726930729758 Ha`;
- Li NR: `-7.47806032310 Ha`;
- Be HF: `-14.5730231683164 Ha`;
- Be NR: `-14.6673564949 Ha`.

Проверенная арифметика:

\[
\Delta E_{corr}^{Li}=0.045333392370242\ {\rm Ha}=45.333392\ {\rm mHa},
\]

\[
\Delta E_{corr}^{Be}=0.094333326583600\ {\rm Ha}=94.333327\ {\rm mHa}.
\]

Ограничение: Li radial SCF sequence имеет negative signed gaps at large N; это не надо подавать как строгую вариационную сходимость сверху.

## 4. Что пока является планом, а не доказанным результатом

Не подтверждены publication-grade расчётом:

- optimized A/B/C_R sequence for He/Li/Be;
- численное насыщение `C_R` при `R=1..4`;
- реальное значение `N_ident` через SVD/Fisher для полного набора observables;
- перенос на blind observables: `alpha(0)`, oscillator strengths, gauge consistency, TRK;
- доказательство, что `small L + r_12` воспроизводит `large L` не только по энергии, но и по contact/pair/density/response.

Поэтому в тексте допустима формулировка:

> Existing calculations motivate explicit `r_ij` and low-rank `J_mode`; they do not yet prove low-rank correlation-mode compression.

## 5. Кодовые блокеры, извлечённые из диалога

Перед любыми A/B/C числами для статьи нужно устранить следующие ошибки/риски:

1. `M0` обязан использовать настоящий `NullJastrow`; `b=0` в Padé-Jastrow не даёт нулевую корреляцию.
2. Slater determinant должен сохранять знак determinant, особенно для configuration mixing.
3. Производные determinant должны считаться через матрицу обратного Slater-блока:

\[
\nabla_i\ln D=\sum_a(M^{-1})_{ai}\nabla_i\phi_a(r_i),
\]

\[
\frac{\nabla_i^2D}{D}=\sum_a(M^{-1})_{ai}\nabla_i^2\phi_a(r_i).
\]

4. Нельзя назначать электрону фиксированную орбиталь после антисимметризации.
5. Nuclear cusp для s-orbitals должен быть constraint, а не случайный результат оптимизации:

\[
\frac{\phi_s'(0)}{\phi_s(0)}=-Z.
\]

6. Local energy clipping запрещён для production estimates.
7. SEM нужно считать через blocking/autocorrelation/multichain, а не наивно как independent samples.
8. Backflow не включать в основной A/B/C тест до насыщения `J_2+J_mode`; это отдельный следующий слой и в диалоге он отмечен как placeholder.
9. `N_ident` нельзя задавать словарём руками; это не число параметров.

## 6. Минимальный план перепроверки

### Stage 0: reproduce existing tables

Цель: проверить, что все таблицы в appendix воспроизводимы из скриптов, а не только сохранены как CSV.

Выход:

- `reproduce_existing_tables.py`
- regenerated CSV
- diff/report against current CSV.

### Stage 1: clean model specification

Создать canonical model spec:

- `model_spec.md` — математическое определение A/B/C;
- `claims_ledger.csv` — claim, value, source file, status, required check.

### Stage 2: He decisive test

Сравнить:

\[
A_L: L=0,1,\ldots,12
\]

против

\[
B: small\ L + r_{12},
\qquad
C_R: small\ L+r_{12}+J_{mode},\ R=1..4.
\]

Observables:

\[
O=\{E,\operatorname{Var}(E_L),\rho(r),P_{\uparrow\downarrow}(r),D_{ee}\}.
\]

### Stage 3: Li/Be transfer

Проверить, сохраняется ли малый rank после появления core/valence structure.

### Stage 4: blind observables

Только после статического успеха:

- `alpha(0)`;
- TRK sum rule;
- length/velocity gauge;
- oscillator strengths.

## 7. Короткий текущий вердикт

Модель после извлечения выглядит внутренне связной и проверяемой. Подтверждённая часть: multiscale radial representation + separation between radial saturation and correlation residual + observable-dependent depth in He. Неподтверждённая центральная часть: low-rank `J_mode` compression. Следующий честный шаг — не расширять интерпретацию, а воспроизвести существующие CSV и затем провести строгий A/B/C test.
