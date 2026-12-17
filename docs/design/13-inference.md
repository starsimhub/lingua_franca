---
authorship:
  human: 0
  ai: 100
  note: Written by AI
---

# Inference: calibration, sensitivity, and model comparison

If parameters have bounds and results have data, calibration is one call. Nobody has to think about likelihoods to build or fit a model.

Justified by [best-practices/calibration.md](../best-practices/calibration.md).

## The whole interface

```python
import starsim as ss

S, I, R = ss.states(3)
beta = ss.par(0.075, bounds=[0.01, 0.30])            # has bounds, so it is fitted

sir = ss.Disease(
    infection  = S >> I @ beta * I,
    recovery   = I >> R @ ss.days(10),
    prevalence = I.frac,                             # a result; the data has a column with this name
    init_prev  = ss.par(0.02, bounds=[0.01, 0.05]),
    name       = 'sir',
)
net = ss.RandomNet(n_contacts=ss.par(4, bounds=[2, 10]))
sim = ss.Sim(sir, networks=net, n_agents=2000, start='2020-01-01', stop='2020-02-12', dt=ss.days(1), data='prevalence.csv')

fit = sim.fit()
fit.plot()
```

`fit()` fits **every parameter that has `bounds`** to **every result that has data**, and returns an `ss.fitting.Fit`. Both were already stated where they belong: the bounds on the parameter, the data on the sim. Nothing is said twice. A parameter of a module written as code, given as an `ss.par` with bounds (`ssl.HIV(beta=ss.par(0.01, bounds=[0.001, 0.1]))`), is fitted too, and so is a setting that such a module keeps as an attribute rather than a parameter (`test_prob(symp_prob=ss.par(0.1, bounds=[0.01, 0.5]))`, as Covasim's interventions do): its code sees the value, and it is fitted and set by name (`pars={'test_prob.symp_prob': 0.2}`) as a parameter is. Bounds given through another `ss.Pars` (a package's full set of defaults for a module, passed to `pars.update()`) are kept. A value in a dict parameter of such a module (`cin_fn=dict(k=ss.par(0.3, bounds=[0.1, 0.5]))`) is fitted as `cin_fn.k`, and the module's code sees its value. A modifier's amount given as `ss.par` (`ss.modify(hiv.rel_sus, multiply=ss.par(2.7, bounds=[1, 4]))`) is one of the modifier's parameters (`multiply`, `add`, `set`, or `efficacy`), whatever it modifies. A parameter of a module written as code that has the same name in several modules is named with its module (`hpv16.rel_beta` and `hpv18.rel_beta`), and so is one that has the name of a declared parameter. A value that is not a parameter of any module (set in code, or worked out from a value) is fitted through a function given as a module, whose keyword arguments with defaults are its parameters, passed to it at each call: `def set_testing(sim, symp_prob=ss.par(0.1, bounds=[0.01, 0.5])): ...`, `interventions=[set_testing, ...]`; it is then a parameter like any other, for `fit()`, `sensitivity_analysis()`, `ss.Sim(pars=...)`, and `ss.parallel(pars=...)`. A module added after the sim was made (`sim.pars.analyzers += my_analyzer`) is kept by `sim.new()`, which builds each run of a fit from a copy of the sim as it was before it was initialized, as are the settings and parameters changed before then. A parameter whose value is an array, with bounds for each element (`ss.par(np.array([0.1, 0.4, 0.2]), bounds=[lows, highs])`), is fitted element by element, as `curve[0]`, `curve[1]`, ..., except the elements whose low and high bounds are equal, which stay as they are; `fit.pars` has the array whole. A parameter with a value for each level of a stratification (`ss.par(ss.by(patch=[0.2, 0.3]), bounds=[0.1, 1])`) is fitted level by level, with the same bounds and prior, as `beta[a]`, `beta[b]`, and so on; a time series with bounds (`ss.par(ss.timeseries(weeks, [1.5]*52), bounds=[0.2, 4])`) is fitted value by value in the same way, as `R[0]`, `R[7]`, ..., named by its times (so `R(t)` is a parameter like any other, and a prior on how it changes is a `penalty=`); and a typed value takes typed bounds (`ss.par(ss.days(8), bounds=[ss.days(3), ss.weeks(4)])`).

The fitting itself is the submodule `ss.fitting`, which an ordinary run never imports: it is imported the first time it is used, by `sim.fit()` or by any of its parts (`ss.fitting.loglik()`, `ss.fitting.ParticleFilter`, `ss.fitting.compare_models()`, and so on).

### Compared with Starsim v3

The same calibration with Starsim v3.7's `ss.Calibration` and `CalibComponent` (condensed from the Starsim calibration tutorial):

```python
import pandas as pd
import starsim as ss

def make_sim():
    sir = ss.SIR(beta=ss.perday(0.075), init_prev=ss.bernoulli(0.02))
    net = ss.RandomNet(n_contacts=ss.poisson(4))
    return ss.Sim(n_agents=2000, start=ss.date('2020-01-01'), stop=ss.date('2020-02-12'), dt=ss.days(1), diseases=sir, networks=net, verbose=0)

calib_pars = dict(                                   # the bounds, stated away from the parameters
    beta       = dict(low=0.01, high=0.30, guess=0.15, suggest_type='suggest_float', log=True),
    init_prev  = dict(low=0.01, high=0.05, guess=0.02),
    n_contacts = dict(low=2, high=10, guess=3, suggest_type='suggest_int'),
)

def build_sim(sim, calib_pars, **kwargs):            # how to put each value back into the sim
    sir = sim.pars.diseases
    net = sim.pars.networks
    for k, pars in calib_pars.items():
        v = pars['value']
        if k == 'beta':
            sir.pars.beta = ss.perday(v)
        elif k == 'init_prev':
            sir.pars.init_prev = ss.bernoulli(v)
        elif k == 'n_contacts':
            net.pars.n_contacts = ss.poisson(v)
    return sim

data = pd.read_csv('prevalence.csv', parse_dates=['t']).set_index('t')   # one column, 'x'

prevalence = ss.Normal(                              # what to compare, how to align it, and a likelihood
    name       = 'Disease prevalence',
    conform    = 'prevalent',
    expected   = data,
    extract_fn = lambda sim: pd.DataFrame({'x': sim.results.sir.prevalence}, index=pd.Index(sim.results.timevec, name='t')),
    sigma2     = 0.05,
)

calib = ss.Calibration(sim=make_sim(), calib_pars=calib_pars, build_fn=build_sim, components=[prevalence], total_trials=100, reseed=True)
calib.fit()
calib.check_fit()
```

About thirty lines against three (the three `bounds=`, `data=`, and `sim.fit()`), and the thirty repeat things the model already knows: where each parameter lives, what the prevalence result is called, and that a prevalence is read at a point in time while a count of new cases is summed over an interval. The lingua franca version has no build function, no extract function, no alignment keyword, and no likelihood.

### Arguments

```python
fit = sim.fit(
    pars       = None,   # which parameters to fit; default: all that have bounds
    data       = None,   # data to fit to; default: the sim's data
    weights    = None,   # relative weight of each data series; default: equal
    likelihood = None,   # one distribution for every series (ss.poisson()), a dict of result name -> distribution in place of any declared on the result, or False for none
    loss       = None,   # the goodness of fit with no likelihoods: 'nae' (the default, normalized absolute error), 'rmse', or a function of the sim; any other name is an error
    penalty    = None,   # a function of the values (a dict by name) added to what a best fit minimizes, e.g. the roughness of a curve
    method     = None,   # the fitting method, by name; overrides the automatic choice; a list runs several in sequence, each a name or ss.fitting.method(name, **settings)
    rand_seed  = None,   # the seed of the fitting method (default: the sim's)
    verbose    = None,   # whether to print progress
    **settings           # the settings of the method named, e.g. draws=1000
)
```

A method's settings are keywords of `fit()`, `sim.fit(method='pmcmc', particles=500, chains=2)` (with a list of methods, each stage's are given with it, `ss.fitting.method('pmcmc', particles=500)`): a setting the method does not take is an error that lists those it does, and settings with no method named are an error. For a stochastic sim, how each point is scored is a setting of the methods that score points: `n_runs` (runs per point: 4 for a stochastic compartmental sim, with the same seeds at every point, and 1 for agents and for a deterministic one) and `reseed` (whether each point takes fresh seeds: by default, only under Optuna); `require_jax` is a setting of the methods with gradients.

`method=` here is the fitting method. How the sim itself is run is its `solver=` ([12-backends.md](12-backends.md)), which calibration does not change.

A parameter's `prior=`, if it has one, is used whenever every data series has a likelihood: the posterior methods sample the posterior, and the methods that find a best fit minimize the negative log-posterior (the most probable values), which is printed. A parameter with no prior is uniform over its bounds. Without likelihoods, priors are not used. A parameter whose bounds are positive and span a factor of ten or more is searched on a log scale, and this is printed.

A stochastic sim that the particle filter can run, with a likelihood for every series, is scored by Optuna at each point by the filter's estimate of the log-likelihood (200 particles by default, `particles=`), which is the likelihood the data have, not the likelihood of a typical run; giving `n_runs=` scores it by runs instead. Otherwise a stochastic sim is scored at each point by the mean of the scores of `n_runs` runs (4 by default for a stochastic compartmental sim, and 1 for agents, whose runs are slow and whose search, by Optuna, already averages over nearby points; not the score of their mean trajectory), with the same seeds at every point (common random numbers), so that chance does not differ between points; the number of runs is printed. Optuna is the exception: each point takes fresh seeds (unless `reseed=False`, for an outcome so rare that the search would favor lucky seeds). Its search learns from nearby points, and with the same seed everywhere it would find the optimum of that one seed's realization, which pooling cannot average out; a local method such as Nelder-Mead keeps the same seeds, or its steps follow the noise. With fresh seeds the lowest single trial is the luckiest, which favors values whose runs vary most, so the best values are those of the trial whose neighbors score lowest, among the best tenth of the trials (at least 5): each of their scores averaged with all the others' by a Gaussian kernel of their distance on the searched scale, with a width by Scott's rule from the spread of those best trials (the spread of all of them, the random first ten included, let a dense region of worse trials pull the choice outside the best ones). The pairing is close for small changes in the values and weak once the runs' trajectories diverge (an epidemic that takes off in one run and not in another), so the score of a stochastic sim is still noisy, and more runs make it less so. Particle MCMC and ABC-SMC take a run of their own for each point instead. `fit.objective` is that same score (`fit.objective_before` at the initial values) at the best values, so it is the score that was minimized, and `fit.scores` holds the score of each run; `fit.sim` is the run with the first seed, for plotting.

## Data

Data is attached to the sim and matched to results by name, as in Covasim:

```python
sim = ss.Sim(sir, data='cases.csv')       # a path, a dataframe, or ss.SimData(...)
```

- The time column is `date`, `year`, `t`, or `time`. Every other column is matched to a result with the same name (`cases`, or `sir.cases` when the short name is ambiguous), which can be any result: an analyzer's (`by_age.cancers_0_15`), one nested deeper in `sim.results` (`hpv.genotype.cancers`), or a column of a result with columns (`sis.new_infections.alpha`). A `loss=` function is needed only for a target worked out from the results (a share, a ratio of two results). A column that matches nothing is an error that lists the closest result names (a `KeyError`).
- Headers that do not match are renamed on the way in, and columns that are not wanted are dropped: `data=ss.SimData(df, aliases=dict(cases='Reported Cases', year='Years'), ignore_extra=True)` ([09-results.md](09-results.md#data)).
- Results that have data are plotted against it by `sim.plot()` without being asked.
- **Alignment is automatic.** A result that is a state of the system at a point in time (a count, a prevalence) is compared at the data's dates, interpolating if needed. A result that is a flow (new infections, reported cases, deaths) is summed over the interval starting at each data date, up to the next (data are dated by the start of their period: [09-results.md](09-results.md#data)). The library knows which is which because results are declared ([09-results.md](09-results.md)).
- Stratified data uses extra columns named after the stratification (`age`, `sex`), matched to the result's coordinates.
- Data wholly outside the simulated period is an error (a `ValueError`); data partly outside is used where it overlaps.
- Data drawn from a run of the model itself, to check that a fit finds values that are known, is `truth.to_synthetic_data('cases', resample='week')`: a column for each result named, as Poisson counts with the run's values as their means (`noise=None` for the values themselves), drawn from the run's seed (or `rand_seed=`), in the form `ss.Sim(data=...)` takes. Give the true sim another seed than the one fitted (`rand_seed=2`).

## Goodness of fit

The default is deliberately simple:

> **For each data series, the normalized absolute error: the mean of |model − data|, divided by the mean of the data. The series are combined as a weighted average, with equal weights unless `weights=` says otherwise.**

A series whose data are all zero (deaths early in an epidemic, a stratum with no cases) has no mean to divide by; it is divided by the mean of the model instead, so it adds 1 when the model has any of it and 0 when the model has none, and cannot swamp the other series in raw counts. To push a fit toward zero more strongly, give that series a likelihood or a weight.

```python
fit = sim.fit(weights=dict(cases=1, deaths=2, seroprevalence=1))
```

This is the measure Covasim uses. It assumes no noise model, so there is nothing to choose before fitting, and because the differences are not squared, one bad reporting week does not dominate the fit. Dividing by the mean puts series with different units and sizes (thousands of cases, a prevalence of a few percent) on the same scale, so that equal weights are a reasonable starting point. For a stochastic sim the score is the mean of the scores of the `n_runs` runs of each point. `fit.summarize()` prints the measure before and after the fit.

Other measures are chosen by name or given as a function:

```python
fit = sim.fit(loss='rmse')    # root-mean-square error, normalized by the mean of the data
fit = sim.fit(loss=fn)        # fn(sim) returns a number to minimize; then data is not needed
```

The default measure is not a likelihood, and it does not need to be: it is enough to find parameters that make the model go through the data, which is what most calibration is for. Count data with many zeros may want a different measure, given as a function.

### Likelihoods, when wanted

A likelihood can be attached to a result. It says how the observed number is distributed around the model's value, and it enables methods that give a posterior:

```python
cases = ss.outcome(0.5 * infection, delay=ss.days(5), likelihood=ss.nbinom(n=ss.par(10, bounds=[0.1, 100])))
```

or, for any result, at calibration time: `sim.fit(likelihood=dict(prevalence=ss.normal(std=0.02)))`, keyed by the result's name or the data column ([09-results.md](09-results.md#an-optional-likelihood)), or `likelihood=ss.poisson()` for every series. The likelihoods are `ss.poisson`, `ss.nbinom` (`n` the dispersion), `ss.binom` (`n` the number of trials, the model's value the probability), `ss.bernoulli`, `ss.normal` (`std`), and `ss.lognormal` (`std`). A likelihood the list lacks is a function of the data and the model's values, `fn(observed, model)`, returning the log-likelihood of each value, taken wherever a distribution is (on an outcome, in `likelihood=`, by the particle filter): e.g. He et al.'s normal whose variance grows with the mean, or a beta-binomial. No more are built in. A function is worked out with NumPy: a gradient fit differences it, as it does the other steps either side of the run ([below](#gradients)), and NUTS, whose whole log-density is in JAX, samples with Python in the loop instead, given `ss.fitting.method('nuts', require_jax=False)` (otherwise the fit is an error that says so). Its parameters are its own (values it closes over), not fitted.

- The model's value is the mean of the distribution; the distribution's other parameters are given by the user. One that is an `ss.par` with bounds (the dispersion above) is fitted with the rest.
- If every series being fitted has a likelihood, the fit uses the sum of their log-likelihoods, treating the series as independent, and says so. `weights=` still applies, as multipliers on each term; with weights other than 1 the result is labeled as weighted.
- A fit uses likelihoods for every series or for none: some with a likelihood and some without is an error. `loss=` is used in place of likelihoods declared on the outcomes, with a note, and `likelihood=False` switches them off for a fit, so a model with likelihoods can still be fitted by a loss; `loss=` with `likelihood=` is an error.
- A joint likelihood with correlation between series is not in v1 ([19-open-questions.md](19-open-questions.md)).

## Choosing the method

By default a fit is a best fit (a point estimate), by the method that suits the sim, which the library picks and prints with the reason; `method=` overrides it. A posterior is always asked for by name, so that what a fit answers does not depend on what is installed: the same call asks the same question on every machine.

| The sim | The default: a best fit | A posterior, by name |
|---|---|---|
| `solver='ode'`, with gradients (the kernels run the sim whole) | L-BFGS-B, with gradients by automatic differentiation (Nelder-Mead for one or two parameters, where it is faster) | `'nuts'`, with a likelihood for every series |
| `solver='ode'`, without gradients | L-BFGS-B, with gradients by finite differences (Nelder-Mead for one or two parameters) | `'pmcmc'` (a random walk on the exact likelihood), with a likelihood for every series |
| Stochastic compartmental, run whole by the kernels | Optuna | `'pmcmc'` (particle MCMC), with a likelihood for every series |
| Agent-based, or a stochastic run stepped from Python | Optuna | `'abc-smc'` (approximate) |

With a likelihood for every series, the best fit is the maximum likelihood (or, with priors, the most probable values), and the printed reason names the posterior method the sim allows. `method=` also takes: `'smc'` (likelihood-tempered sequential Monte Carlo, for any sim with a likelihood for every series, below), `'abc-smc'` (approximate Bayesian computation by sequential Monte Carlo: an approximate posterior without a likelihood, for any stochastic sim (refused for a deterministic one, where its width would be set by the number of generations, not by the data), with `generations=`, `quantile=`, `tolerance=`, and `samples=`, the parameter values kept in each generation), `'if2'` (iterated filtering, as pomp's and camdl's: the maximum likelihood of a stochastic compartmental sim, from passes of a particle filter in which each particle's values follow a shrinking random walk, with `particles=`, `iterations=`, `cooling=`, `sd=`, and `chains=`), and the SciPy methods `'nelder-mead'`, `'powell'`, `'l-bfgs-b'`, and `'slsqp'` (of `scipy.optimize.minimize`). Settings for a method are keywords of `sim.fit()` with the method named (or given with it in `ss.fitting.method()`): `n_trials=` for Optuna (50 per fitted parameter, at least 100, by default), `draws=`, `warmup=`, and `chains=` for NUTS (`'auto'`, 300, and 4) and particle MCMC (`'auto'`, 1,000, and 4), where `draws='auto'` samples until R-hat is at most 1.01 and every value has 400 effective draws (or `max_draws=` or `max_time=` is reached, with a `NotConverged` warning), `particles=` (always the particle filter's) for particle MCMC (chosen by each chain in its warm-up by default) and IF2. An unknown method is an error that lists the methods. Optuna also takes `workers=` (processes that propose and run trials at once, sharing what they have learned through Optuna's storage; each trial is one point, run once for agents) and `storage=` (a file name, kept as an Optuna journal, or a database URL), which keeps the trials so that calling the fit again with the same storage resumes it, the trials already there counting towards `n_trials=`; `fit.study` is Optuna's study (e.g. for its plots). For the SciPy methods, a search starts from each of the best three points (`restarts=3`; one for a single parameter of a deterministic sim, where the scan already finds the valley) of a spread of points over the bounds (`scan=`, 10 per parameter by default, at most 100, with the initial values) that are at least a tenth of the bounds apart, and the best result is kept; NUTS starts each chain from a draw of the Laplace approximation (its covariance doubled) at one of the optima found from the best of the same points, and particle MCMC from a different one of those points, so that chains start apart and R-hat can see chains that fail to mix or are caught in different modes. Particle MCMC on a deterministic sim samples the exact likelihood (no particles).

**SMC (`'smc'`).** A population of `samples=` values (1,000) drawn from the prior moves to the posterior through prior × likelihood^β, β from 0 to 1 (Del Moral, Doucet & Jasra 2006; Chopin 2002). Each next β is the largest that keeps the effective sample size of the reweighted population at half of it; the population is then resampled (systematically) and moved by random-walk Metropolis steps on the sampler's scale, with the population's covariance, their size tuned toward 23% of proposals accepted, repeated until each value has moved with a chance of at least 95% (at most `max_moves=`, 20; at least 3 at β = 1). Each step runs every value of the population once, so the runs of a step go to `workers=` processes at once (one per CPU by default; 1 runs them in this process), which are started once for the whole fit. The likelihood of a point is exact for an ODE, the particle filter's estimate (`particles=`, 200) for a stochastic compartmental sim that it can run, and otherwise the mean likelihood of `n_runs=` runs (the log of the mean, which is unbiased for the likelihood); each point's estimate is kept with it, and each proposal has fresh seeds, so the moves are pseudo-marginal and the posterior is exact in the limit, while a lucky estimate is left behind as the population moves, as long as the estimate varies little. For agents it rarely does: a run not conditioned on the data seldom follows it, and its log-likelihood can vary by thousands between runs at the same values (an SIR of 2,000 agents, tbsim-ode-testing exp 39), which holds the population at a few lucky values. So after the fit, the best draw is evaluated 10 times, and if the estimate varies by more than 2 (standard deviation; pseudo-marginal methods want about 1, Doucet et al. 2015), or fewer than a tenth of the draws are distinct, the fit warns (`NotConverged`), naming more particles or runs, or `'abc-smc'`; `fit.diagnostics.loglik_sd` keeps it. For agents, `'abc-smc'` stays the suggested posterior. With the particle filter, or with a stochastic sim that the kernels run whole, each value keeps a run (`fit.trajectories`), as for particle MCMC. It also gives the log of the evidence (the marginal likelihood of the data, `fit.diagnostics.log_evidence`), which compares models fitted to the same data with the same likelihoods (the log of a Bayes factor is the difference). `max_runs=` caps the runs; if the cap stops it before β reaches 1, the population is a posterior of a likelihood raised to β, not the posterior, and the fit warns (`NotConverged`) and reports β; it is not refused, since a tempered posterior can still say where the posterior is. With `chains=` (4 by default, decided 2026-12-17: PyMC's `sample_smc()` runs at least 2; and on a seasonal ODE whose posterior is a ridge, every single population reported convergence while seeds disagreed by 1–2 posterior SD, which 4 chains flagged with R-hat 1.3–1.7), the population of `samples=` is split between that many independent populations, run one after another with all the workers and pooled, so the chains cost nothing more (4 of 125 matched 1 of 500 on a COVID outbreak), giving R-hat and the effective sample size across them as for NUTS; `max_runs=` and `max_time=` are shared equally between them, and the log of the evidence is that of the mean of their evidence (each chain's is in `fit.diagnostics.log_evidence_chains`). With one chain there is neither, and the count of distinct draws is reported as `distinct`, never as an effective sample size, which it only bounds. A deterministic sim with gradients is better served by NUTS; SMC suits a sim without gradients, whose posterior is ridged or has several modes, and whose runs are slow enough to run many at once.

Incremental mixture importance sampling (IMIS; Raftery & Bao 2010), widely used for calibrating HIV and TB models, is not a method: SMC targets the same posterior from the same kind of batches of runs, and on a 21-parameter TB calibration (tbsim-ode-testing exp 39) two SMC runs agreed on every parameter with a third of the runs that two IMIS runs took to agree on 8. IMIS's Gaussian mixture misses curved ridges with no sign of it in its diagnostics, and its importance weights collapse with a noisy likelihood. The docs say this where IMIS would be looked for.

The same model with no network, run as an ODE:

```python
S, I, R = ss.states(3)
beta = ss.par(0.2, bounds=[0.05, 0.5])
sir = ss.Disease(
    infection  = S >> I @ beta * I,
    recovery   = I >> R @ ss.days(10),
    prevalence = I.frac,
    init_prev  = ss.par(0.02, bounds=[0.001, 0.05]),
    name       = 'sir',
)
sim = ss.Sim(sir, start='2020-01-01', stop='2020-02-12', dt=ss.days(1), data='prevalence.csv')
fit = sim.fit()
```

```text
Searching on a log scale: init_prev, beta
Fitting by nelder-mead (2 fitted parameters, for which it is faster than gradients; override with method=)
Converged: the best two of 3 searches, from points of the scan that are apart, ended within 1e-06 of each other (objective values 7.65e-07 at init_prev=0.02, beta=0.3; 8.601e-07 at init_prev=0.02, beta=0.3; 1.774e-06 at init_prev=0.02, beta=0.3; 230 evaluations)
The loss is 7.65e-07 at the best values and 0.4708 at the initial values
```

```text
>>> fit = sim.fit()          # the model at the top, with a network, run as agents
Searching on a log scale: beta
Fitting by optuna (a stochastic sim; override with method=)
Scoring each point by one run, with fresh seeds at each point (override with sim.fit(method="optuna", particles=..., n_runs=..., reseed=...))
Converged: the best score improved by 0.0% over the last quarter of the 150 trials
The loss of one run is 0.1489 at the best values and 0.3615 at the initial values
```

Parameters that the data cannot tell apart are noted when the fit ends (a note; see [Fitting a product of parameters](#fitting-a-product-of-parameters)), and so is a best fit at a bound (`AtBound`).

**Optuna gives a best fit, not a posterior.** It is the right tool when each run is expensive and nothing else is affordable, and the output says what it is. The spread of trial values MUST NOT be presented as an interval, but as an indication of the uncertainty the fit gives the range of the best 10% of the trials (`spread_lower` and `spread_upper` in `fit.table`), labeled as such by `fit.summarize()`.

### Gradients

For a sim with `solver='ode'`, the fit has gradients. The ODE is run by the kernels (RK4, as plain Python or compiled by Numba); for a gradient, the same RK4 steps are taken in JAX and differentiated by automatic differentiation, and the steps either side of the run (from the parameters to the numbers in the program, and from the run to the results and the goodness of fit) by central differences, so a gradient is exact to about 1e-10 ([12-backends.md](12-backends.md)). For NUTS, the whole log-density (the run, the results with data, the likelihood, and the priors) is one function in JAX, differentiated in forward mode, so the sampling is compiled and the chains run on cores of their own; so is a gradient fit's goodness of fit (the log-likelihood) when every series has a likelihood. A model it does not cover yet is an error that says what, since the other way (Python in the loop) is much slower and nobody should get it by surprise: `ss.fitting.method(..., require_jax=False)` asks for it. A parameter with several values (a value for each level, an array, or a time series) has a gradient for each value, as it is fitted. With many values, what a fit minimizes or samples (one number) is differentiated in reverse mode, in one pass whatever the number of values, rather than in one direction per value; and a long run differentiated in reverse mode is checkpointed (the state kept at about √T of its T steps, and the steps between taken again), so that its memory grows as the square root of its length. Neither is a setting: the library chooses them by the number of values and the length of the run. This is what camdl gets by symbolic differentiation, without anything symbolic. Two things follow:

- **Gradient-based optimizers** (L-BFGS-B) are the default for ODE models, and converge in far fewer runs than a simplex or a trial-based search when there are more than a few parameters.
- **HMC/NUTS** is available for ODE models that have a likelihood, which gives a posterior at a cost that does not grow badly with the number of parameters.

Conditions and limits:

- Gradients need a sim that the kernels run from start to finish: no interventions other than the deliveries the kernels take, no modifier that is applied in Python at each step, no transfer, branch probability, or movement between places that varies in time, no capacity on a transition, and no movement register (`ss.solvers.why_not(sim, 'jax')` says which). A rate written with NumPy functions of counts has gradients; a rate that is a Python function of the sim has none. Without gradients in JAX, the fit takes them by finite differences, and the printed reason says why.
- Gradients exist for `solver='ode'` only. Stochastic compartmental and agent-based sims are fitted by the methods in the table that need none.
- The same machinery is available directly: `sim.gradient()` gives the derivatives of results with respect to parameters, or of any function of the run sim (`sim.gradient(lambda sim: cost(sim))`, as `loss=` takes one, so a loss of one's own needs no JAX), and `sim.log_density()` the log-density as a function in JAX, with its gradient by reverse mode.
- Symbolic Jacobians, fixed points, and eigenvalues are not part of this and stay out of v1.

## Staged fitting

Sometimes one fitting method is not enough. A cheap, robust search is good at finding roughly where the best fit is and bad at saying how uncertain it is; a sampler is good at describing the uncertainty and slow, or lost, if started far from the best fit. Staged fitting runs the first and then the second.

`method=` takes a list. **Each entry is a fitting method. They are run in the order given, and each one starts from the best fit the previous one found.**

```python
fit = sim.fit(method=['optuna', 'nuts'])
```

Read aloud: "search with Optuna; then, starting from the best parameters Optuna found, sample with NUTS". The returned `fit` is the result of the last stage that ran.

An entry is either a method's name, which uses that method's default settings, or an `ss.fitting.method()` that also gives its settings:

```python
fit = sim.fit(method=[
    ss.fitting.method('optuna', n_trials=500),  # stage 1: 500 trials to find a good region
    ss.fitting.method('nuts', draws=2000),      # stage 2: 2,000 posterior draws, started from stage 1's best fit
])
```

```text
Stage 1 of 2: optuna
Using the likelihood: the sum of the log-likelihoods of prevalence, treated as independent
Converged: the best score improved by 0.0% over the last quarter of the 500 trials
Stage 2 of 2: nuts, started from stage 1
Using the likelihood: the sum of the log-likelihoods of prevalence, treated as independent
NUTS: 4 chains on 4 cores, each of 300 warm-up draws and then 2000 draws: compiled in 2.3 s, sampled in 3.1 s
Converged: R-hat at most 1.003 and effective sample size at least 2,146, with 0 divergent draws
```

What "starts from the previous best fit" means depends on the stage that follows: an optimizer and NUTS start from it (it is the best point of the scan, and the other searches or chains start from the next best points apart from it), particle MCMC starts its chains from the best points of a scan that are apart, and ABC-SMC draws its first generation from the prior, so for ABC-SMC an earlier stage changes nothing.

**A stage that fails to converge stops the sequence** (a stage whose convergence is not assessed, as ABC-SMC's, does not; nor does one followed by a SciPy method, which starts from its best point, with a warning, since a poor start costs a search little). Each method has its own convergence check ([Convergence reporting](#convergence-reporting)). If a stage does not pass it, the stages after it are not run, a warning says which stage stopped and why (a `RuntimeWarning`), and the fit returned is the last good one: the result of the last stage that did converge. So a poor starting point is never fed into an expensive sampler. If the first stage is the one that fails, its best attempt is returned, labeled as not converged.

```text
Stage 1 of 2: optuna
Not converged: the best score improved by 4.1% over the last quarter of the 500 trials; try more trials (n_trials=)
RuntimeWarning: stage 1 (optuna) did not converge (the best score improved by 4.1% over the last quarter of the 500 trials; try more trials (n_trials=)), so the stages after it were not run; returning its best attempt
```

A single method is the one-stage case: `method='optuna'` and `method=['optuna']` are the same.

## The result

```python
fit.sim          # the calibrated sim: a copy of the original with the best-fit values, already run
fit.pars         # the best-fit value of each of the sim's parameters, a dict that can be passed to ss.Sim(pars=...); a likelihood's own (e.g. a dispersion) is in fit.table and fit.scoring
fit.table        # a table: parameter, initial value, best fit, bounds, and the interval and diagnostics if the method gives them
fit.samples      # with a posterior method, the draws: one row per draw, with its chain
fit.trajectories # with 'pmcmc', 'smc', or 'abc-smc' on a stochastic compartmental sim, the run that goes with each draw
fit.study        # with method='optuna', Optuna's study
fit.plot()       # results against data, before and after, per data series
fit.summarize()  # the table, the goodness of fit before and after, and the convergence diagnostics
fit.to_df()      # every evaluation
fit.loglik()     # fit.sim scored by the likelihood the fit used (fit.mismatch(), by its loss), with the weights it used
fit.project(dict(baseline=None, vaccine=ss.vaccinate(...)), n_runs=100)   # scenarios run with the posterior's draws
fit.check_predictive()   # the posterior predictive at each data point: data drawn by the likelihood around runs at draws (or at the best values); the share of the data inside its interval (each check returns text that shows itself, with .table, as sim.check_dt())
fit.cross_validate(folds=3)   # rolling origin: fitted again the same way to the data up to each origin, predicting the next block; skill against persistence
fit.check_recovery(reps=2)    # data drawn at the best fit, at the data's own points, fitted again the same way: whether each value is recovered
fit.refit(data)  # the same fit (sim, method, settings, scoring) to other data, starting a likelihood's own parameters where the fit did, and without storage= (so afresh)
fit.diagnostics.evaluations   # the cost of the fit in evaluations, for every method (in units that differ by method)
```

A `Fit` keeps how it was made (privately, set once by `sim.fit()`), so that `fit.refit()` and the checks that fit again do so with its own method and settings; their runs take seeds drawn from the check's own seed, past those the fit scored points by, so that no run is one of the fit's own (`compare_models()` runs its fits the same way); they are named `check_*` so that they list together, as `sim.check_dt()`. The posterior predictive is not conditioned on the data (unlike `fit.trajectories`), and has the likelihood's noise as well as the uncertainty in the values, so about 95% of the data should be inside its 95% interval; `fit.diagnostics.band` stays the model's values alone. `fit.diagnostics.evaluations` comes from counts the methods already keep (trials, BlackJAX's integration steps, a counter in each particle MCMC chain, the particle filter's passes), not from new work at each run (decided 2026-12-17, modag-starsim-issues.md items 5 and 15).

The original `sim` is not changed. `fit.sim` is an ordinary sim: plot it, add interventions to a copy, pass it to `ss.parallel`. For methods that give a posterior, `fit.plot()` shows a band over the posterior (the 2.5th and 97.5th percentiles of the model's value over draws), and `fit.project()` runs each scenario once per draw, each draw with a seed of its own (the same draws and seeds in every scenario, so the scenarios are paired), so the runs vary by chance as well as by the values (or with the best fit, for a method that gives no posterior: 100 runs with their own seeds, or one for a deterministic sim, an ODE), returning a MultiSim whose results have a run dimension labeled by scenario.

For a stochastic sim, the values alone do not say which epidemic the data saw: runs with the same values can peak weeks apart. So particle MCMC keeps with each draw one run drawn from the particle filter (a particle at the last data point, traced back through the particles it was copied from; Andrieu, Doucet & Holenstein 2010), and ABC-SMC the run it accepted; each pair of values and run is a draw from the posterior of both. `fit.trajectories` holds them, one per row of `fit.samples`: for each disease, the number in each state and the flow along each transition up to the time point it ends at, and its compartments there. `fit.project()` continues each draw's run from where it ends, with a seed of its own for what follows, so the projection matches the data's epidemic up to the last data point and the scenarios differ only after it; these runs are kept as results only, since a sim cannot start partway through. `fit.project(restart=True)` runs each draw from the start instead, as before, for runs conditioned on the values only. For an ODE the two are the same, so no runs are kept. A best fit (Optuna, IF2) keeps none either. `ss.parallel(sim, priors=True)` draws the parameters from their priors instead, for forward runs before fitting, each draw with a seed of its own as well.

### Convergence reporting

Every fit says whether it converged: `fit.converged` is true or false, and `fit.why` says on what grounds, from what the method already knows. It is printed as one line when the fit ends, and again by `fit.summarize()`, which reports, by method:

| Method family | Reported |
|---|---|
| SciPy optimizers | whether the best two searches from the scan's points ended within 0.1 of each other (of the negative log-likelihood; 0.1% of a goodness of fit), with the value each ended at and the number of evaluations; a single search (`restarts=1`) reports SciPy's own rule, which is wrong in both directions often enough not to be relied on |
| NUTS | R-hat (rank-normalized) and bulk effective sample size of each parameter, and divergences; converged if R-hat is at most 1.01 with no divergent draws |
| Particle MCMC | R-hat, effective sample size, and the share of proposals each chain accepted; converged if R-hat is at most 1.01 |
| SMC | the final β, the number of temperatures and runs, the share of proposals accepted at the last, the number of distinct values in the population, with `chains=` above 1 R-hat and the effective sample size (not converged if R-hat is above 1.01), for a stochastic sim how much the estimate of the log-likelihood varies between runs at the best draw, and the log of the evidence; converged if β reached 1, and for a stochastic sim, that variation is at most 2 and at least a tenth of the draws are distinct (else a `NotConverged` warning) |
| ABC-SMC | the final tolerance, the number of generations, the share of the last proposals accepted, and the effective sample size; convergence not assessed (`converged` is None): a tolerance that stops shrinking says only that the runs can come no closer to the data |
| Optuna | the number of trials and the improvement over the last quarter of them (converged if less than 1%); not converged if the best trial is the initial values or one of the first 10, which are random, or if, rerun with the same seeds, the best values score worse than the initial values. The score at the best values and at the initial values is printed beside it |

A best-fit value at or near a bound is flagged when the fit ends (`AtBound`), because that usually means the bound was too tight rather than that the parameter is extreme. "Near" is within 1% of the range on the scale the parameter was searched on, so a value near the low end of a log-scaled range is not flagged.

## What is model and what is fitting

- A likelihood declared on a result is part of the model: it says how observations relate to the process.
- The data is not part of the model either.
- Everything else here is a fitting setting: the weights, goodness of fit, fitting method, number of trials, and seeds. Changing them does not change the model.

In practice both live in the same script, which is fine and avoids the two drifting apart.

## Fitting a product of parameters

With a network or mixing pool, `beta` is per contact and the number of contacts belongs to the network, so incidence data determine only their product. The library notes this when it can see it, with the product (or ratio) the data determine: from the model, when two fitted parameters appear in its rates only multiplied together (or one divided by the other); over a posterior, when two are almost perfectly correlated; and in a fit by gradients, when two change the fitted results in almost the same way at the best fit.

The remedy is to fit one of the two and fix the other, which is what the note says. Fitting a product as one free quantity (`pars=[beta * contacts]`) is not built.

## Sensitivity

```python
sim.sensitivity_analysis()                 # every parameter with bounds, against every result
sim.sensitivity_analysis(results=['I'])    # against chosen results
```

Latin hypercube samples over the bounds (`n=100` by default; wide positive bounds on a log scale, as `fit()` searches them), with partial rank correlation coefficients between each parameter and a summary of each result (a count by its peak and its final value, a flow by its peak and its total), printed and returned as a data frame. It needs no data. It answers a different question from calibration (which parameters matter?) and is often worth running first, since a parameter that does not matter cannot be fitted.

## Model comparison

Which of two models is better supported by the data? "Does this model need an exposed compartment?" is this kind of question.

```python
comp = ss.fitting.compare_models([sim_sir, sim_seir], data=df)
comp.plot()
```

`ss.fitting.compare_models` judges models by how well they predict data they were not fitted to:

1. Hold out the last part of each data series (the final 25% of its time points by default; `holdout=` takes a fraction or a date).
2. Fit each model to the rest with `sim.fit()`, by its default method, which is a best fit (an optimizer, not a sampler).
3. Run each fitted model forward over the held-out period.
4. Score the predictions against the held-out data, the same way for every model: with the default goodness of fit, or, if every series of every model has a likelihood, with the negative log-likelihood of the held-out data at the best fit. Models some of which have likelihoods and some not are an error, unless `loss=` or `likelihood=False` is given, which scores them all by the loss.
5. Report a table.

```text
>>> comp = ss.fitting.compare_models([sim_sir, sim_seir], data=df)
>>> comp.summarize()
held out: the last 25% of each series (cases: 2020-10-04 to 2020-12-27)
       fitted_pars  fit_error  prediction_error  rank
model
seir             3   0.075541          0.120583     1
sir              2   0.124173          0.307811     2
fit error and prediction error are the normalized absolute error, on the data fitted to and on the held-out data (lower is better)
```

- "Fit error" is the error on the data used for fitting, shown for reference. A model with more parameters will usually fit better; "prediction error" is the column that matters, and no separate penalty for the number of parameters is needed.
- `data=` is attached to every sim, so each model must have results named like its columns. Without `data=`, each sim's own data is used, and it must be the same for all of them.
- Models are labeled by the sims' `label`, else by position (`model 1`, ...), or by the keys when the sims are given as a dict.
- `folds=k` repeats the comparison with `k` different cut points (fit to the first part, predict the next block) and reports the mean and spread of the prediction error across the folds. When the spread is larger than the difference between the best two models, the summary says there is no clear difference between them.
- `comp.fits` holds each model's `fit` (one per fold, with `folds=`); `comp.summarize()` prints the table and `comp.to_df()` returns it.

The models can differ in any way (structure, stratification, solver), since each is just a sim.

## Rejected

- **A separate calibration vocabulary** (Starsim's `calib_pars`, `build_fn`, `CalibComponent`). Bounds belong on parameters and data belongs with results; restating them elsewhere is verbose and drifts.
- **A build function for values that are not parameters** (Starsim v3's `build_fn(sim, calib_pars)`, Covasim's `custom_fn`, or an Optuna objective written by hand). It serves the fit alone: `sensitivity_analysis()`, `ss.parallel(pars=)`, and `ss.Sim(pars=fit.pars)` would not see the values, and the fit's runs would differ from the sim's. A function given as a module with `ss.par` keyword arguments makes the value a parameter, found by every one of them; a module made for the purpose (Covasim's `cv.custom_pars`) would be one more concept, and an `ss.par` read from a closure is not copied with the sim.
- **Requiring a likelihood.** Most users want the model to go through the data. A likelihood is available when the question needs one.
- **A squared error as the default goodness of fit.** One bad reporting week dominates it. It is available as `loss='rmse'`.
- **One method for every model.** Optuna on a three-equation ODE is slow and gives no uncertainty; NUTS on an agent-based model is not possible. The model determines the default method, and whether the answer is a best fit or a posterior is asked with `method=`.
- **A posterior by default when it is possible.** Sampling a deterministic sim with a likelihood for every series by NUTS where BlackJAX is installed, and fitting it by L-BFGS-B where it is not, would give a posterior on one machine and a best fit on another for the same call. The default is a best fit everywhere.
- **Presenting the spread of optimizer trials as an interval.**
- **`fit.apply(sim)`.** The calibrated sim is `fit.sim`.
- **Writing the inference methods from scratch.** Wrap existing optimizers and samplers (SciPy, Optuna, BlackJAX's NUTS); the library's job is to connect the model to them. (Particle MCMC and ABC-SMC are short samplers written in Starsim, `ss.fitting.pmmh()` and `ss.fitting.abc_smc()`, since they need the sim's own particle filter and runs.)
- **Information criteria as the comparison.** They need a likelihood and a parameter count that means something; out-of-sample prediction needs neither.
