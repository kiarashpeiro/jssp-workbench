# Dispatch Rules and OOD Evaluation for JSSP — Research Notes

*JSSP Workbench research file 04. Compiled 2026-11-29. Scope: (1) SPT/MWKR dispatch rules and schedule-generation schemes, (2) the documented in-distribution evaluation weakness of RL for JSSP, (3) OOD shift protocols in the literature, (4) statistical reporting best practice, (5) existing open-source harnesses to avoid duplicating.*

---

## 1. Dispatch rules for JSSP: SPT and MWKR

### 1.1 Definitions

Both rules are **priority (dispatching) rules**: at each decision point, among the *eligible* operations, pick the one maximizing a priority score. They were catalogued in the classic survey of ~100+ rules:

> **Panwalkar, S.S. & Iskander, W. (1977). "A Survey of Scheduling Rules." *Operations Research* 25(1), 45–61.** DOI: [10.1287/opre.25.1.45](https://doi.org/10.1287/opre.25.1.45)

Panwalkar & Iskander's definitions (still the canonical wording, also used in Sels et al. 2011 and in the L2D paper):

- **SPT — Shortest Processing Time**: *select the eligible operation with the minimum processing time* `p(o)`. Score to minimize: `p(o)` (processing time of the operation itself). (In Panwalkar & Iskander's taxonomy this is also called SOT, "shortest operation time"; "SPT" is the machine-scheduling name.)
- **MWKR — Most Work Remaining** (also written MWR, "most work remaining", in e.g. Holthaus & Rajendran): *select the eligible operation whose job has the maximum total processing time remaining*, i.e.

  `MWKR(o) = Σ_{o' ∈ remaining(job(o))} p(o')`

  where `remaining(j)` = all operations of job `j` that are not yet completed, **including the operation `o` currently being dispatched**. Score to maximize. (Cf. **MOPNR — Most Operations Remaining**: maximize the *number* of unscheduled operations of the job, ignoring durations; and LWKR — least work remaining.)

Related composite rules frequently used as strong baselines: `FDD/MWKR` (ratio of flow due date to most work remaining), `MOPNR/MWKR`, `PT+WINQ` (SPT plus work in next queue; Holthaus & Rajendran 1997), `CR` (critical ratio), `SLACK`. Sels et al. (2011) give formal score definitions for ~30 rules:

> **Sels, V., Gheyle, N., Van Dommelen, S., Verhoeven, P. (2011). "A comparison of priority rules for the job shop scheduling problem under flowing time and weighted tardiness objectives." *Computers & Industrial Engineering*.** HAL: [hal-00728900](https://hal.science/hal-00728900v1/document)

### 1.2 Where dispatch rules sit in schedule generation

A dispatch rule never schedules an operation onto an arbitrary clock; it *breaks ties inside a schedule-generation scheme (SGS)*. Two standard schemes matter:

#### (a) Non-delay schedule generation

A schedule is **non-delay** if no machine is kept idle while an operation is available that could start on it immediately. Greedy generation:

```text
NON-DELAY GENERATION (with rule π)
S ← ∅ (empty partial schedule)
A ← {o : all predecessors of o scheduled}          # eligible/schedulable ops
while A ≠ ∅:
    for o ∈ A:  EST(o) ← max(machine_ready(o), job_ready(o))   # earliest start
    EST* ← min_{o∈A} EST(o)                          # earliest possible start anywhere
    m* ← machine achieving EST*
    C ← {o ∈ A : machine(o) = m* and EST(o) = EST*}  # ops that can start NOW on m*
    o' ← argmax_{o∈C} π(o)                           # rule breaks the tie (e.g., SPT/MWKR)
    schedule o' at time EST(o'); update A, machine/job ready-times
```

Non-delay generation is fast (one op per step, no idling) but **the set of non-delay schedules does not necessarily contain an optimal schedule** (classic counterexample; see Baker, *Introduction to Sequencing and Scheduling*, Addison-Wesley 1974). Under heavy load it behaves reasonably; at lower utilizations it can exclude the optimum.

#### (b) Giffler–Thompson active schedule generation

A schedule is **active** if no operation can be started earlier without delaying some other operation. The key theorem:

> **Giffler, B. & Thompson, G.L. (1960). "Algorithms for Solving Production Scheduling Problems." *Management Science* 6(1), 71–84.** DOI: [10.1287/mnsc.6.1.71](https://doi.org/10.1287/mnsc.6.1.71) — every schedule for a JSSP instance is dominated by some *active* schedule; hence **the set of active schedules contains at least one optimal schedule**, and G&T's procedure enumerates exactly the active schedules.

The standard priority-rule-based form of the algorithm (as formalized in Yamada's survey and Jain & Meeran 1999, and used unchanged as the rollout basis in GA papers e.g. Gonçalves 2002 and in RL papers to decode sequences into schedules):

```text
GIFFLER–THOMPSON ACTIVE GENERATION (with rule π)
S ← ∅
A ← {o : all predecessors scheduled}
while A ≠ ∅:
    for o ∈ A:
        EST(o) ← max(machine_ready(o), job_ready(o))
        EC(o)  ← EST(o) + p(o)                       # earliest completion
    EC*  ← min_{o∈A} EC(o)
    o*   ← argmin_{o∈A} EC(o)
    m*   ← machine(o*)                               # the "decision machine"
    C    ← {o ∈ A : machine(o) = m* and EST(o) < EC*}   # conflict set
    o'   ← argmax_{o∈C} π(o)                         # rule picks ONE from the conflict set
    schedule o' at EST(o'); update A and ready-times
```

The only difference from non-delay generation is the **conflict set**: G&T admits any operation on the decision machine that starts *before the earliest completion* `EC*` (so the machine may idle a little), whereas non-delay restricts to operations that can start *exactly now* (`EST(o) = EST*`). Both reduce to the same thing when no idling occurs. Sources describing these exact steps:

- T. Yamada, "Studies on metaheuristics for job shop and flow shop scheduling problems" (NTT Communication Science Labs; contains Algorithm 1 with ES/EC/conflict-set notation): [kecl.ntt.co.jp/unicom.ps.gz](https://www.kecl.ntt.co.jp/as/members/yamada/unicom.ps.gz)
- C. Artigues, S. Demassey, E. Néron (eds.), *Resource-Constrained Project Scheduling Models, Algorithms, Extensions*, ISTE/Wiley — "Schedule Generation Schemes for Job Shop Problems" chapter ([HAL hal-00022742](https://hal.science/hal-00022742v1/document))
- **Jain, A.S. & Meeran, S. (1999). "Deterministic job-shop scheduling: Past, present and future." *European Journal of Operational Research* 113(2), 390–434.** DOI: [10.1016/S0377-2217(98)00113-1](https://www.sciencedirect.com/science/article/abs/pii/S0377221798001131) — the definitive survey; describes G&T, dispatch rules, and their historical performance.
- Extension to flexible job shops: Giffler–Thompson with rule-based machine selection ([Giffler–Thompson for FJSP, ResearchGate](https://www.researchgate.net/publication/326461762_Giffler_and_Thompson_algorithm_for_Flexible_Job_Shop_Scheduling_Problem)).

**Design note for the Workbench:** the same priority rule yields different results inside the two schemes (rules typically score a few percent better inside G&T active generation than non-delay generation, because G&T explores a strictly larger schedule class). An OOD harness should therefore fix and report the SGS, not just the rule. Note also that RL dispatching policies of the L2D family are *not* pure non-delay generators: L2D inserts each selected operation at its earliest feasible start and adds disjunctive arcs, i.e. it is a G&T-like insertion decoder (see §2, L2D protocol).

### 1.3 Typical makespan quality vs best-known

- **Classic statement:** dispatch-rule schedules are typically **~10–30% above the optimal/best-known makespan** on standard instances, which is why the literature treats them as initial-solution builders rather than standalone methods (Jain & Meeran 1999, §on priority rules; Blackstone/Hogg/Phillips-style comparative studies summarized therein).
- **Recent RL papers report even larger gaps for pure rules**, which is useful calibration for a benchmark hub. From **Zhang, C., Song, W., Cao, Z., Zhang, J., Tan, P.S., Xu, C. (2020). "Learning to Dispatch for Job Shop Scheduling via Deep Reinforcement Learning" (L2D), *NeurIPS 2020*, [arXiv:2010.12367](https://arxiv.org/abs/2010.12367)** (averaged relative gaps to best-known; DMU-style generated sets and Taillard):
  - Generated 20×20: SPT 62.0%, MWKR 58.6%, MOPNR 45.5%, L2D 29.0%.
  - DMU 30×20 / 50×15 / 50×20: SPT 65.9/50.4/62.2%, MWKR 63.2/48.9/56.4%, MOPNR 52.0/40.8/49.6%, L2D 39.5/36.2/38.9%.
  - Taillard: MOPNR ≈ 30–48% across sizes; L2D 22–34% in-distribution sizes, 9.4–16.6% on larger 50×20/100×20 generalization tests.
  - Generalization protocol: trained on sizes 6×6 … 30×20 (Taillard-style uniform durations in [1,99]), tested **without retraining** on 50×20 and 100×20 (100 instances per size) and on all 50 Taillard instances.
- MWKR/MOPNR are consistently the strongest of the "pure" rules for makespan (Panwalkar & Iskander 1977; Sels et al. 2011; L2D's own baseline tables, which use SPT, MWKR, MOPNR, FDD/MWKR as the PDR baselines). SPT is best on mean flowtime, not makespan.
- Taillard's benchmark paper (note: **1993**, though widely miscited as 1994): **Taillard, É.D. (1993). "Benchmarks for basic scheduling problems: the case of job-shop scheduling." *EJOR* 64(2), 278–285.** DOI: [10.1016/0377-2217(93)90182-M](https://doi.org/10.1016/0377-2217(93)90182-M). Current best bounds per instance: [optimizizer.com/TA.php](https://optimizizer.com/TA.php); 2025 bound updates in [arXiv:2504.16106](https://arxiv.org/abs/2504.16106).

---

## 2. The documented weakness of RL for JSSP: in-distribution evaluation

**Finding on the exact title:** there is **no** JSSP paper literally titled "On the limited generalization of deep RL for job shop scheduling" (that phrase matches an EMNLP-2024 DPO-reward-model paper, arXiv:2409.03650 — different field). The community-cited "ICAPS analysis" is a cluster of two ICAPS-track papers plus one ICAPS-workshop benchmark paper and a follow-up survey by the same group. The verified set:

### The ICAPS cluster (what people mean when they cite "the ICAPS analysis")

1. **Tassel, P., Gebser, M., Schekotihin, K. (2022). "Reinforcement Learning of Dispatching Strategies for Large-Scale Scheduling Problems." *ICAPS 2022*.** AAAI OJS: [ojs.aaai.org/index.php/ICAPS/article/view/19852](https://ojs.aaai.org/index.php/ICAPS/article/view/19852). Trains RL dispatchers with an LCH-like CP-grounded state and explicitly evaluates **cross-size generalization to larger unseen instances**; documents degradation vs in-distribution performance and compares against dispatching rules as a generalization baseline.

2. **Tassel, P., Ernst, M., Gebser, M., Schekotihin, K. (2023). "An End-to-End Reinforcement Learning Approach for Job-Shop Scheduling Problems Based on Constraint Programming." *ICAPS 2023*.** AAAI OJS: [ojs.aaai.org/index.php/ICAPS/article/view/27243](https://ojs.aaai.org/index.php/ICAPS/article/view/27243) · arXiv: [2306.05747](https://arxiv.org/abs/2306.05747). Key claim: end-to-end DRL trained on a *few* instances still generalizes across benchmark families (tested up to 1000-job instances), but the paper also documents how brittle such evaluations are when training/test distributions differ. This is the most-cited ICAPS main-track RL-JSSP paper (~55 cites).

3. **Reijnen, R., Smit, I.G., Zhang, H., Wu, Y., Bukhsh, Z., Zhang, Y. (2023). "Job Shop Scheduling Benchmark: Environments and Instances for Learning and Non-learning Methods."** Workshop: **SPARK @ ICAPS 2023** (Scheduling and Planning Applications woRKshop, Prague, July 9–10, 2023: [workshop page](https://icaps23.icaps-conference.org/program/workshops/spark)); arXiv: [2308.12794](https://arxiv.org/abs/2308.12794); journal version: **Annals of Mathematics and Artificial Intelligence (2026), DOI: [10.1007/s10472-026-10007-3](https://link.springer.com/article/10.1007/s10472-026-10007-3)**. **Key claim:** "a comprehensive platform for testing and comparing solution methods has been notably lacking" — RL dispatching policies are evaluated on inconsistent, largely self-generated, in-distribution instance sets, with no standardized comparison against heuristics/exact solvers. Provides unified environments + instances + method implementations (see §5).

### Supporting critical literature (exact titles/venues for citation)

4. **Smit, I.G., Zhou, J., Reijnen, R., Wu, Y., Chen, J., Zhang, C., Bukhsh, Z., Zhang, Y., Nuijten, W. (2024). "Graph Neural Networks for Job Shop Scheduling Problems: A Survey."** arXiv: [2406.14096](https://arxiv.org/abs/2406.14096). The quotable critique, verbatim: *"It is unclear which methods are the most effective, as authors often did not test with the same benchmark instances. Most works use part of the commonly known benchmarks… while others create synthetic or use-case-specific datasets"*; *"Commonly used benchmarks in these studies are often outdated and fail to reflect the scale and complexity of contemporary industrial problems"*; for dynamic variants: *"limited comparison between different learning methods due to variations in problem dynamics and the lack of a standardized simulation model."* Categorizes cross-size generalization results (fixed-size vs size-agnostic; e.g., ARLS trained on 6×6 evaluated up to 100×20).

5. **Corrêa, A. et al. (2025). "Unraveling the Rainbow: can value-based methods schedule?"** arXiv: [2505.03323](https://arxiv.org/abs/2505.03323). Extensive empirical study of DRL algorithms for JSSP: value-based methods generalize better across sizes and distributions than policy-gradient ones — i.e., reported rankings flip once you leave the training distribution.

6. **van Remmerden, J., Bukhsh, Z., Zhang, Y. (2024/2025). "Offline Reinforcement Learning for Learning to Dispatch for Job Shop Scheduling."** arXiv: [2409.10589](https://arxiv.org/abs/2409.10589); journal: *Machine Learning* (Springer, 2025), DOI: [10.1007/s10994-025-06826-w](https://link.springer.com/article/10.1007/s10994-025-06826-w). Motivates offline RL by the risk of **out-of-distribution actions** of online-trained dispatching policies at deployment.

7. **Xiao, X., Zhang, C., Song, W., Cao, Z. (2026). "RESCHED: Rethinking Flexible Job Shop Scheduling from a Generalization Perspective."** arXiv: [2603.07020](https://arxiv.org/abs/2603.07020) · OpenReview: [s5pWbwf2tk](https://openreview.net/forum?id=s5pWbwf2tk). Explicitly reframes FJSP learning around **OOD generalization of learned dispatching agents**.

8. Context: **Zhang, C. et al. (2020), L2D, NeurIPS** ([arXiv:2010.12367](https://arxiv.org/abs/2010.12367)) — the de-facto standard baseline whose cross-size protocol (train ≤30×20, test up to 100×20 + Taillard + DMU) most later OOD papers adopt; and **van Remmerden et al. (2025), "Generalizing Beyond Suboptimality…"** ([arXiv:2509.10303](https://arxiv.org/abs/2509.10303)) — offline RL robustness to dataset distribution shift.

**Bottom line for the Workbench pitch:** the citable claim is *not* "RL schedulers fail OOD" from a single paper; it is the documented, repeated finding that (a) RL-JSSP papers overwhelmingly evaluate in-distribution on self-generated instances (Reijnen et al. 2023; Smit et al. 2024 survey), (b) cross-size/distribution shifts are the exception rather than the rule and degrade performance (Tassel et al. ICAPS 2022/2023; Corrêa et al. 2025), and (c) no standardized OOD protocol exists — which is precisely the gap a benchmark hub can own.

---

## 3. OOD shift protocols used in the literature

### 3.1 Duration/utilization shifts (covariate shift on processing times)

- **Wheatley — Infantes, G. et al. (2024). "Learning to Solve Job Shop Scheduling under Uncertainty." CPAIOR 2024; arXiv: [2404.01308](https://arxiv.org/abs/2404.01308).** Each operation duration is **triangular** with mode `mode_p_ij` and min/max drawn uniformly in `[0.95 × mode, 1.10 × mode]` (i.e., −5%/+10% around the mode — "often used in the context of manufacturing processes"). Robustness evaluated by sampling **100 duration scenarios per instance** and reporting **expected (average) makespan**; cross-size OOD from training sizes {6×6, 10×10, 15×15} to Taillard sizes up to 100×20. Baselines: L2D, best PDR (usually MOPNR), CP-SAT (deterministic and stochastic with 50 samples).
- **Utilization via arrival process (dynamic JSSP convention):** the canonical simulation parameterization sets job arrivals as a Poisson process whose rate is solved for a target **shop utilization ρ ∈ {0.85, 0.90, 0.95}**, with processing times discrete-uniform on {1,…,99}; a utilization shift is then implemented by re-solving the arrival rate or by **scaling processing times** (including on only a subset of machines, which changes load balance). Canonical citations: **Holthaus, O. & Rajendran, C. (1997), "Efficient dispatching rules for scheduling in a job shop," *Int. J. Production Economics*, DOI: [10.1016/S0925-5273(96)00068-0](https://www.sciencedirect.com/science/article/pii/S0925527396000680)**; **Ramasesh, R. (1990), "Dynamic job shop scheduling: a survey of simulation research," *OMEGA* 18(1), 43–57**. Recent RL surveys document the same setup ([MDPI Sustainability 18(21):10986](https://www.mdpi.com/2071-1050/18/21/10986)).
- **Distribution-family shift:** some studies train on one duration family and test on another (e.g., Weibull → Exponential) as an explicit OOD probe ([Fasulo DRL report](https://www.albertofasulo.com/reports/dynamic-job-shop-scheduling-rl-report.pdf)); offline-RL work tests robustness to dataset-generation distributions (van Remmerden et al. 2025, arXiv:2509.10303).

### 3.2 Machine-count / instance-size changes (structural shift)

Standard protocol: **train on small sizes, test zero-shot on larger sizes**, everything else held fixed. Documented instances:
- L2D: train 6×6…30×20 → test 50×20, 100×20 and Taillard 15×15…100×20 (arXiv:2010.12367).
- ScheduleNet: train on 7–14 jobs / 2–5 machines → test 6×6…100×20 (via Smit et al. 2024 survey).
- ARLS (Lee et al. 2024): train only on 6×6 → outperform L2D/PDRs up to 100×20 (via Smit et al. 2024).
- Ho et al. (2024): train ≤10×10 → test up to 100×20 plus 150×15, 200×15 (via Smit et al. 2024).
- Tassel et al. (ICAPS 2023): train on 4 instances → test up to 1000 jobs/machines ([arXiv:2306.05747](https://arxiv.org/abs/2306.05747)).
- Curriculum-learning studies quantify the cross-size gap directly: train 8×8…30×30 with and without size curricula ([arXiv:2609.28085](https://arxiv.org/abs/2609.28085)); "Scalable Production Scheduling" claims zero-shot structural generalization ([arXiv:2604.23841](https://arxiv.org/abs/2604.23841)).
- Changing the *machine-count/aspect-ratio* (e.g., n×5 → n×10) is rarely tested in isolation; the literature folds it into "larger instances". A Workbench differentiator could isolate width (machines) vs length (jobs) shifts.

### 3.3 Machine breakdowns / unavailability intervals (runtime shift)

Common parameterizations (dynamic JSSP simulation and DRL papers):
- **Exponential MTBF / MTTR:** failures arrive per machine as a Poisson process (rate λ, i.e., MTBF exponential); repair times exponential or uniform. The review [MDPI Sustainability 18(21):10986](https://www.mdpi.com/2071-1050/18/21/10986) documents setups where the failed machine is chosen **uniformly** and the pair (MTBF, MTTR) is calibrated to machine **unavailability levels of 3%, 5%, 7%**.
- **Concrete DRL values:** per-machine breakdown rate λ ≈ 0.005–0.01 (e.g., λ ~ U(0.005, 0.01) per unit time in MachineRank-style setups, Ren et al., *Scientific Reports* 2024), repair time ~ U[5, 20] ([Fasulo report](https://www.albertofasulo.com/reports/dynamic-job-shop-scheduling-rl-report.pdf)).
- **MTTR-as-objective studies:** "Minimizing the expected maximum lateness for a job shop subject to disruptions," *Annals of Operations Research* (2023), DOI: [10.1007/s10479-023-05592-z](https://link.springer.com/article/10.1007/s10479-023-05592-z) — treats expected repair duration (MTTR) as the core parameter.
- **ICAPS 2021 Dynamic JSSP Competition** ([competition page](https://icaps21.icaps-conference.org/Competitions)): the reference dynamic environment injects **new job arrivals and machine breakdowns** as stochastic events; the environment is reused in Gross, D. et al. (ICAPS 2023), [PDF](https://ojs.aaai.org/index.php/ICAPS/article/download/27191/26964/31260). This is the closest thing to a community-agreed dynamic-event protocol.
- **Unavailability intervals (planned):** deterministic windows where machines cannot process (maintenance slots) — used in FJSP-with-maintenance variants and BIOMA-style multi-objective studies ([BIOMA 2016 proceedings](http://bioma.ijs.si/BIOMA2016Proceedings.pdf)).
- DRL rescheduling under breakdowns: "Schedule repair for flexible job shops under machine breakdowns by DRL," *Computers & Industrial Engineering* (2025) ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0360835225004024)).

**Gap the Workbench can fill:** none of the above is standardized — utilization shifts, subset-of-machine load scaling, aspect-ratio changes, and (rate, MTTR) breakdown grids exist scattered across papers with incompatible simulators (see Smit et al. 2024's "lack of a standardized simulation model"). A versioned, seeded shift-protocol specification would be a genuine contribution.

---

## 4. Statistical reporting best practice for benchmark comparisons

- **Paired design first:** always compare methods on the *same* instance set (and same seeds for stochastic environments) — the natural unit of analysis is the per-instance (or per-seed) difference. This is the assumed design of the Wilcoxon signed-rank test and is the standard practice in scheduling metaheuristic papers (Wilcoxon signed-rank per-instance + Friedman overall ranking, typically α = 0.05, following **Demšar, J. (2006), "Statistical Comparisons of Classifiers over Multiple Data Sets," *JMLR* 7, 1–30** ([paper](https://www.jmlr.org/papers/v7/demsar06a.html))). Examples of the pattern in JSSP/FJSP: [IJCAI 2026 FJSP paper](https://ijcai.org/proceedings/2026/0685.pdf), hybrid DE study ([ResearchGate](https://www.researchgate.net/publication/257177939_Flexible_job_shop_scheduling_using_hybrid_differential_evolution_algorithms)), Friedman+Wilcoxon in CRO variants ([PDF](https://artefacts-discovery.researcher.life/full_text/DA-2/97/979bd65a5fda3c40b6cac235aacbb9b2/full_text/08b2b408ff7e0d591efdd68eeb2a36f6.pdf)).
- **Multiple comparisons:** with k methods, use Friedman + post-hoc (Nemenyi or Holm-corrected Wilcoxon) rather than k·(k−1)/2 uncorrected tests (Demšar 2006). Bayesian signed-rank tests are an accepted alternative in the metaheuristics literature ([arXiv:2212.09479](https://arxiv.org/abs/2212.09479)).
- **Effect sizes, not just p-values:** report a paired effect size — Cliff's delta or Vargha & Delaney's A (Vargha, A. & Delaney, H.D. (2000), "A critique and improvement of the CL common language effect size statistics," *J. Educational and Behavioral Statistics* 25(2), 101–132) — and/or magnitude of the mean paired gap in % of BKS. Modern option: **Deep Statistical Comparison** for ranking optimization algorithms (Eftimov & Korošec, IEEE).
- **Seeds/runs:** deep-RL scheduling results are high-variance in the few-seed regime. The reference standard is **Agarwal, R., Schwarzer, M., Castro, P.S., Courville, A., Bellemare, M. (2021), "Deep Reinforcement Learning at the Edge of the Statistical Precipice," *NeurIPS 2021* (outstanding paper), [arXiv:2108.13264](https://arxiv.org/abs/2108.13264), [rliable](https://agarwl.github.io/rliable)**: ≥5 (ideally 10+) seeds, report **IQM with stratified bootstrap CIs** and performance profiles instead of bare means. Earlier guidance: Henderson et al. (2018), "Deep RL that Matters," *AAAI 2018*. For stochastic DES dynamic-job-shop simulations, the textbook standard is **common random numbers** across compared policies and ≥30 independent replications (Law, *Simulation Modeling and Analysis*; also standard in Holthaus & Rajendran-type studies).
- **Observed practice in JSSP-RL papers** (what reviewers currently accept): L2D-style papers report a single training run averaged over instance batches; better recent studies ("Unraveling the Rainbow", arXiv:2505.03323) run systematic algorithm sweeps with multiple seeds. A benchmark hub that *enforces* paired tests + IQM + CI reporting on a frozen instance/shift matrix would be ahead of current field practice.

---

## 5. Open-source JSSP benchmark harnesses (avoid duplicating)

| Project | License | What it has | Gaps relevant to the Workbench |
|---|---|---|---|
| **[ai-for-decision-making-tue/Job_Shop_Scheduling_Benchmark_Environments_and_Instances](https://github.com/ai-for-decision-making-tue/Job_Shop_Scheduling_Benchmark_Environments_and_Instances)** (Reijnen et al. 2023; AMAI 2026) | MIT (repo metadata; README badge inconsistent: says GPLv3, links MIT — verify before redistribution) | Jupyter-centric benchmarking platform: environments for JSP, FSP, FJSP, FJSP+SDST, Assembly, online/dynamic FJSP; parsers + instance files; solvers: dispatching rules, GA, CP-SAT/MILP, DRL (L2D, FJSP-DRL, DANIEL); TOML-config driven | **No machine-breakdown model** (only online job arrivals); no OOD shift protocol or shift generator; no statistical-testing layer; results reporting not standardized |
| **[prosysscience/JSSEnv](https://github.com/prosysscience/JSSEnv)** (Tassel, Gebser, Schekotihin — *A RL Environment for Job-Shop Scheduling*, [arXiv:2104.03760](https://arxiv.org/abs/2104.03760)) | MIT | OpenAI-Gym-style JSSP environment; the env family behind the ICAPS 2022/2023 papers and (dynamic variant) the ICAPS/IJCAI 2021 DJSSP competition ([competition page](https://icaps21.icaps-conference.org/Competitions); reused in Gross et al., ICAPS 2023) | Static core env; dynamics live in competition forks; no benchmark-matrix/statistics tooling |
| **[Pabloo22/job_shop_lib](https://github.com/Pabloo22/job_shop_lib)** (docs: [job-shop-lib.readthedocs.io](https://job-shop-lib.readthedocs.io), paper: [arXiv:2506.13781](https://arxiv.org/abs/2506.13781)) | MIT | Modular Python library: instance containers, standard instance loading (Taillard etc.), CP/GNN solvers, RL environments, visualization, benchmarking module | Focused on solving/creating instances; no OOD shift injection, no dispatch-rule-vs-RL statistics pipeline |
| **[PyJobShop/PyJobShop](https://github.com/PyJobShop/PyJobShop)** ([pyjobshop.org](https://pyjobshop.org)) | MIT | CP-SAT-based modeling/solving for JSP, FJSP, flow shop, RCPSP/PSPLIB and many variants; clean Problem/Result model | Exact-method oriented; no RL envs, no dynamic events, no OOD protocol |
| **[tamy0612/JSPLIB](https://github.com/tamy0612/JSPLIB)** | **None specified** (gap!) | Unified-format JSSP benchmark instances (ft, abz, la, orb, swv, yn, ta…), reference data | Data-only, unmaintained since ~2014, **no license** → legally awkward to redistribute verbatim |
| **OR-Library (Beasley)** ([mscmga.ms.ic.ac.uk](http://people.brunel.ac.uk/~mastjjb/jeb/info.html)) | free for research | Classic instance hosting incl. ft/la | No code, no protocol |
| **Taillard bound tracker** ([optimizizer.com/TA.php](https://optimizizer.com/TA.php)) | — | Per-instance best LB/UB for ta01–ta40 (use as BKS source) | Not a harness |

**Implication:** no existing harness ships a *versioned OOD evaluation protocol* (shift generators + frozen test matrices + paired statistics + BKS-gap reporting). The TU/e repo is the closest foundation and is MIT-licensed; the Workbench's differentiators should be: OOD shift engines (§3), deterministic rule implementations with specified tie-breaking (§1), and enforced statistical reporting (§4).

---

## References (consolidated)

1. Giffler, B.; Thompson, G.L. (1960). *Management Science* 6(1):71–84. DOI: 10.1287/mnsc.6.1.71
2. Panwalkar, S.S.; Iskander, W. (1977). "A Survey of Scheduling Rules." *Operations Research* 25(1):45–61. DOI: 10.1287/opre.25.1.45
3. Baker, K.R. (1974). *Introduction to Sequencing and Scheduling*. Addison-Wesley.
4. Taillard, É.D. (1993). "Benchmarks for basic scheduling problems…" *EJOR* 64(2):278–285. DOI: 10.1016/0377-2217(93)90182-M (often miscited as 1994)
5. Jain, A.S.; Meeran, S. (1999). "Deterministic job-shop scheduling: Past, present and future." *EJOR* 113(2):390–434. DOI: 10.1016/S0377-2217(98)00113-1
6. Holthaus, O.; Rajendran, C. (1997). "Efficient dispatching rules for scheduling in a job shop." *Int. J. Production Economics*. DOI: 10.1016/S0925-5273(96)00068-0
7. Sels, V. et al. (2011). "A comparison of priority rules for the job shop scheduling problem…" HAL: hal-00728900
8. Zhang, C.; Song, W.; Cao, Z. et al. (2020). L2D, *NeurIPS 2020*. arXiv:2010.12367
9. Tassel, P.; Gebser, M.; Schekotihin, K. (2022). *ICAPS 2022*. ojs.aaai.org/index.php/ICAPS/article/view/19852
10. Tassel, P.; Ernst, M.; Gebser, M.; Schekotihin, K. (2023). *ICAPS 2023*. arXiv:2306.05747; ojs.aaai.org/index.php/ICAPS/article/view/27243
11. Reijnen, R.; Smit, I.G.; Zhang, H.; Wu, Y.; Bukhsh, Z.; Zhang, Y. (2023/2026). "Job Shop Scheduling Benchmark…". arXiv:2308.12794; DOI: 10.1007/s10472-026-10007-3 (AMAI)
12. Smit, I.G. et al. (2024). "GNNs for Job Shop Scheduling Problems: A Survey". arXiv:2406.14096
13. Infantes, G. et al. (2024). "Learning to Solve Job Shop Scheduling under Uncertainty" (Wheatley), CPAIOR 2024. arXiv:2404.01308
14. van Remmerden, J.; Bukhsh, Z.; Zhang, Y. (2024/2025). Offline RL for dispatching. arXiv:2409.10589; DOI: 10.1007/s10994-025-06826-w
15. Corrêa, A. et al. (2025). "Unraveling the Rainbow: can value-based methods schedule?". arXiv:2505.03323
16. Xiao, X.; Zhang, C.; Song, W.; Cao, Z. (2026). RESCHED. arXiv:2603.07020
17. Demšar, J. (2006). "Statistical Comparisons of Classifiers over Multiple Data Sets." *JMLR* 7:1–30
18. Agarwal, R. et al. (2021). "Deep RL at the Edge of the Statistical Precipice." *NeurIPS 2021*. arXiv:2108.13264
19. Vargha, A.; Delaney, H.D. (2000). *J. Educational and Behavioral Statistics* 25(2):101–132
20. ICAPS 2021 DJSSP Competition. icaps21.icaps-conference.org/Competitions
21. "Minimizing the expected maximum lateness for a job shop subject to disruptions." *Ann. Oper. Res.* (2023). DOI: 10.1007/s10479-023-05592-z
22. MDPI Sustainability review of RL for dynamic FJSP (2025). mdpi.com/2071-1050/18/21/10986

---

## Actionable summary

- **SPT (implement exactly):** among eligible operations on a decision point, select the operation with minimum processing time `p(o)`; ties broken by (1) smallest earliest-start EST, (2) smallest earliest-completion EC, (3) lowest (job index, position index). Panwalkar & Iskander 1977 is the definitional citation.
- **MWKR (implement exactly):** score `R(o) = Σ p(o')` over all not-yet-completed operations `o'` of `o`'s job **including `o` itself**; select the operation with maximum `R(o)`; ties broken by (1) minimum `p(o)` (i.e., SPT), (2) smallest EST, (3) smallest EC, (4) lowest (job, position). Pair with MOPNR (`R = count of remaining ops`) as a third classic baseline.
- **Schedule generation:** implement **both** non-delay generation (op must start exactly now on the decision machine) and **Giffler–Thompson active generation** (conflict set = ops on decision machine with EST < min-EC; rule picks within conflict set). G&T is the default — active schedules provably contain an optimum (Giffler & Thompson 1960); report the SGS alongside the rule since scores differ between schemes.
- **Rule calibration:** expect pure PDRs ~10–30% above optimum on classical instances (Jain & Meeran 1999); L2D reports SPT/MWKR gaps of ~35–66% and MOPNR ~41–52% vs best-known on harder DMU-style sets — publish per-rule gap tables against optimizizer.com Taillard bounds.
- **The "ICAPS analysis" to cite:** Tassel et al. ICAPS 2022 (ojs.aaai.org 19852) + Tassel et al. ICAPS 2023 (arXiv:2306.05747) for cross-size generalization of RL dispatchers; Reijnen et al. (SPARK@ICAPS 2023, arXiv:2308.12794; AMAI 2026, 10.1007/s10472-026-10007-3) for "no standardized platform; RL evaluated in-distribution on self-generated instances"; Smit et al. survey (arXiv:2406.14096) has the verbatim critique quotes. No paper titled "On the limited generalization of deep RL for JSSP" exists.
- **OOD protocol 1 — duration shift:** triangular durations, min/max ~ U[0.95×mode, 1.10×mode], 100 sampled scenarios per instance, expected makespan as metric (Wheatley, CPAIOR 2024, arXiv:2404.01308).
- **OOD protocol 2 — utilization shift:** Poisson arrivals solved for ρ ∈ {0.85, 0.90, 0.95} (Holthaus & Rajendran 1997) and/or processing-time scaling applied to a chosen subset of machines (load-balance shift); report ρ per shift level.
- **OOD protocol 3 — size/shape shift:** train ≤30×20 → test zero-shot on 50×20, 100×20 + full Taillard (L2D protocol); isolate machine-count changes (n×m vs n×2m) — literature lumps them into "bigger instances", an isolation test is a Workbench novelty.
- **OOD protocol 4 — breakdowns:** per-machine Poisson failures λ ≈ 0.005–0.01, repair ~ U[5,20] or exponential, failed machine uniform, calibrate (MTBF, MTTR) to unavailability ∈ {3%, 5%, 7%}; reuse the ICAPS 2021 DJSSP competition event model (breakdowns + job arrivals) as the community reference.
- **Statistics:** paired per-instance design; Wilcoxon signed-rank pairwise + Friedman with Holm/Nemenyi correction (Demšar 2006); report Cliff's delta / Vargha-Delaney A; ≥5 (prefer ≥10) seeds with IQM + stratified bootstrap CIs (Agarwal et al. 2021, rliable); for dynamic DES use common random numbers and ≥30 replications.
- **Don't rebuild:** TU/e benchmark repo (MIT, has L2D/DANIEL/FJSP-DRL + CP-SAT + DRs + instance parsers), JSSEnv (MIT), job_shop_lib (MIT), PyJobShop (MIT, CP-SAT). JSPLIB has **no license** — don't redistribute verbatim. All lack: breakdown models, shift generators, and statistics layers — that is the Workbench's space.
- **Differentiator to claim publicly:** "first JSSP hub with a versioned, seeded OOD shift matrix + enforced paired-statistics reporting," backed by the Reijnen/Smit critique citations.
