# План корректировки дальнейших тестов модели-зонда электронной плотности

Дата: 2026-08-30  
Статус: рабочая методическая основа для следующих симуляций.

## 1. Рабочая формулировка модели

Модель рассматривается не как утверждение о новых физических сущностях внутри электрона, а как **зондовая математическая конструкция** для прощупывания электронной плотности, корреляционных функций и отклика.

Базовая эвристика:

> Разные зондовые осцилляторы соответствуют не физическим частицам, а различным масштабам чувствительности электронной плотности. Ошибки разных observables показывают, что эти масштабы раскрываются не одновременно. Корреляционный остаток после насыщения одночастичных мод указывает, что глубины нельзя рассматривать как независимые слои: требуется матрица межглубинной связи. Если эта матрица оказывается низкоранговой, то электронная оболочка в данном диапазоне observables имеет компактную внутреннюю корреляционную структуру.

В строгом языке:

\[
\text{осцилляторы} \rightarrow \text{probe modes},
\]

\[
\text{глубины} \rightarrow \text{radial/structural sensitivity scales},
\]

\[
\text{чувствуют соседа} \rightarrow C_{\alpha\beta},\ J_{\rm mode},
\]

\[
\text{сколько реально нужно} \rightarrow N_{\rm ident},\ R_{\rm eff}.
\]

## 2. Что надо изменить в логике тестов

Раньше тесты в основном проверяли: “может ли выбранная функция улучшить энергию?”. Теперь тест должен проверять другое:

> Какой зондовый слой уменьшает какой компонент ошибки?

То есть для каждой модели нужно смотреть не одно число, а вектор ошибок:

\[
\varepsilon(M)=
\{\varepsilon_E,\varepsilon_{Var},\varepsilon_\rho,
\varepsilon_{pair},\varepsilon_{contact},\varepsilon_\alpha,\ldots\}.
\]

Главный вопрос:

\[
A\to B\to C_R
\]

не “становится ли энергия ниже?”, а:

> какие ошибки снимает radial shell, какие снимает explicit pair-coordinate, а какие требуют межмодовой корреляции?

## 3. Новая интерпретация ступеней A/B/C

### A: independent probe-depth shell


\[
\Psi_A=D[\phi_a^{\rm multi}]
\]

Проверяет, сколько одночастичных radial/scaling probe modes нужно для описания средней оболочки.

Главные observables:

- \(\rho(r)\);
- энергия на уровне radial/HF-sector;
- mean radius;
- form factor \(F(q)\) later.

Если A хорошо описывает \(\rho(r)\), но оставляет большой correlation residual, это означает: ошибка не в отдельной плотности, а в совместном распределении электронов.

### B: universal pair probe

\[
\Psi_B=\Psi_A e^{J_2},
\qquad
J_2=\sum_{i<j}u_{\sigma_i\sigma_j}(r_{ij}).
\]

Проверяет, насколько много conventional angular/CI structure сжимается одной pair-coordinate.

Главные observables:

- энергия;
- local energy variance;
- pair distribution \(P(r_{ij})\);
- contact density \(D_{ee}\);
- cusp diagnostic.

Если B резко улучшает energy/variance, но не все local observables, значит pair-distance слой поймал универсальную близкодействующую корреляцию, но не всю межглубинную структуру.

### C: inter-depth / inter-mode probe

\[
\Psi_C=\Psi_A\exp(J_2+J_{\rm mode}),
\]

\[
J_{\rm mode}
=
\sum_{i<j}\sum_{p=1}^{R}
\lambda_p h_p(r_i)h_p(r_j)g_p(r_{ij}).
\]

Проверяет, нужны ли корреляции между разными зондовыми глубинами.

Матрица связи:

\[
C_{\alpha\beta}\simeq\sum_{p=1}^{R}\lambda_pv_{p\alpha}v_{p\beta}.
\]

Главный смысл \(R\): число независимых каналов межглубинной связи, различимых выбранным набором observables.

## 4. Как анализировать ошибки

Для каждой ступени считать:

\[
\Delta\varepsilon_{A\to B}
=
\varepsilon(A)-\varepsilon(B),
\]

\[
\Delta\varepsilon_{B\to C_R}
=
\varepsilon(B)-\varepsilon(C_R).
\]

Затем классифицировать observables:

| Тип ошибки | Если улучшается на A | Если улучшается на B | Если улучшается на C |
|---|---|---|---|
| \(\rho(r)\) | radial probe depth | indirect pair relaxation | inter-depth redistribution |
| \(E\) | radial/HF relaxation | pair correlation | residual mode coupling |
| \(Var(E_L)\) | better shell eigenstate | better cusp/pair structure | better global consistency |
| \(D_{ee}\) | usually weak | cusp/contact correction | mode-specific coalescence correction |
| \(P(r_{ij})\) | weak | direct pair improvement | conditional pair-shape improvement |
| \(\alpha(0)\) | radial polarizability | pair screening | dynamic/inter-depth response |

## 5. Что считать возможными “ветками”

Пока спекулятивно, но полезно искать устойчивые error branches:

### Branch E: energy/variance branch

Сильно видна в:

\[
E,\quad Var(E_L).
\]

Ожидаемый главный корректор:

\[
J_2(r_{ij}).
\]

### Branch D/contact: local coalescence branch

Сильно видна в:

\[
D_{ee},\quad P(r_{ij}\to0),\quad cusp diagnostics.
\]

Ожидаемые корректоры:

\[
J_2 + J_{\rm mode}.
\]

### Branch rho/form-factor: density-shape branch

Сильно видна в:

\[
\rho(r),\quad F(q).
\]

Ожидаемый корректор:

\[
\phi_a^{\rm multi}
\]

и затем слабая коррекция через pair-induced density relaxation.

### Branch alpha/response: dynamic branch

Сильно видна в:

\[
\alpha(0),\quad f_n,\quad S(q,\omega),\quad TRK.
\]

Не трогать до завершения статического A/B/C теста.

## 6. Следующая корректировка He-симуляции

Текущий первый прогон показал сильное улучшение от `A` к `B`, а `C_R` особенно улучшил contact density. Но A-shell был hand-picked. Поэтому следующий He-test должен быть таким:

### He test 1: optimized radial shell A

Найти стабильный \(A\), который близок к saturated \(J=0\) radial sector.

Минимальные варианты:

1. Оптимизировать положительную cusp-constrained product shell.
2. Потом разрешить symmetric two-electron radial expansion:

\[
\Psi_A(r_1,r_2)=\sum_{ab}c_{ab}e^{-\zeta_ar_1}e^{-\zeta_br_2}.
\]

Цель: отделить реальный эффект \(J_2\) от плохого начального radial shell.

### He test 2: optimize B

Оптимизировать \(b\) в

\[
u(r)=\frac{r/2}{1+br}.
\]

Считать:

- energy;
- variance;
- contact;
- pair distribution.

### He test 3: optimize C_R

Не использовать hand-picked probes как финальные. Нужно задать basis probes

\[
f_\alpha(r)=e^{-\eta_\alpha r}
\]

и оптимизировать низкоранговые directions:

\[
h_p(r)=\sum_\alpha v_{p\alpha}f_\alpha(r).
\]

Сначала \(R=1\), потом \(R=2,3,4\).

### He test 4: convergence grid

Для deterministic quadrature проверить:

\[
n=8,10,12,14,
\qquad
r_{max}=8,10,12.
\]

Результат принимать только если порядок выводов сохраняется.

## 7. Критерий успеха модели-зонда

Сильный результат:

\[
C_1\ \text{или}\ C_2
\]

даёт малую ошибку одновременно по нескольким каналам:

\[
E,
\quad Var(E_L),
\quad D_{ee},
\quad P(r_{ij}),
\quad \rho(r).
\]

И при этом:

\[
R_{\rm eff}\ll N_{\rm conventional}.
\]

Слабый результат:

\[
E\ \text{улучшается, но}\ D_{ee},P(r_{ij}),Var(E_L)\ \text{не улучшаются}.
\]

Это значит: модель хороша как variational ansatz, но не доказала структурное зондирование.

Отрицательный результат:

\[
R_{\rm mode}\sim N_{\rm basis}
\]

или требуются многие независимые \(C_{\alpha\beta}\). Тогда межосцилляторная картина остаётся метафорой, а не полезным сжатием.

## 8. Когда переходить к Li/Be

Не раньше, чем для He будут выполнены:

1. стабильный optimized A;
2. стабильный B;
3. \(C_R\) sequence with \(R=1..4\);
4. convergence по quadrature/VMC;
5. сравнение с partial-wave по energy-equivalent и contact-equivalent depth.

После этого Li/Be используются не для открытия модели, а для проверки переноса:

> сохраняется ли малый ранг межглубинных связей при появлении core/valence shell structure?

## 9. Практический ближайший шаг

Ближайшая задача кода:

1. Добавить оптимизатор для He deterministic quadrature.
2. Оптимизировать A-shell.
3. После фиксации A оптимизировать B.
4. После фиксации B запустить C_R.
5. Выпустить таблицу:

| Model | R | E | Var | Contact | Contact error | Energy-equivalent L | Contact-equivalent L |
|---|---:|---:|---:|---:|---:|---:|---:|

Именно эта таблица будет первым настоящим тестом модели-зонда.
