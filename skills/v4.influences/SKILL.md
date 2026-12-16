---
name: v4.influences
description: Work out independently how much of Starsim v4 resembles earlier modeling frameworks (Starsim v3, camdl, EMOD, and others) and how much is new, from three separate passes that are then reconciled. Use when asked to run /v4.influences, or to repeat the influences or similarity analysis of Starsim v4.
---

# Where Starsim v4 came from

Split Starsim v4 into about 100 items of equal size, score how similar each one is to every earlier framework, and turn the scores into shares: how much of v4 each framework accounts for, and how much is new. Three passes do this separately, and are then reconciled.

The folder stands alone: copy it anywhere. `scripts/influences.py` does the arithmetic, and needs only Python and PyYAML.

## Stay independent

This has been done before, and the point of doing it again is a fresh judgment. Until the report is written, neither you nor any subagent may read earlier results: files or pages named `influences*` in the lingua_franca repo or on its website, its home page, or their git history. Don't ask what the earlier answer was, and don't adjust anything because a total looks surprising. If you already know an earlier result, say so in the report. The one exception is `history.yaml` in this folder: where v4's ideas are known to have come from. It is first-hand history from Cliff Kerr, not an earlier judgment, so use it (step 2).

## What you need

Ask for anything you can't find. Record the version or commit of each.

- **Starsim v4:** the code and docs (`starsimhub/starsim`; ask which branch or release).
- **Starsim v3:** the last 3.x release of the same repo. Read it with `git show <tag>:<file>`, so that it isn't confused with v4.
- **The other frameworks:** source code and documentation. `starsimhub/lingua_franca` has a review of many of them in `docs/approaches/<name>.md`. Reviews are a good start, but they can be wrong or out of date, so source wins. Count a framework's companion packages and galleries as part of it: laser-init with LASER, `starsim_data` with Starsim v3, and the EpiModel Gallery with EpiModel.

Consider at least these, and add any you think are missing: Atomica, camdl, Catalyst, EMOD, EMULSION, EoN, epidemics, epidemik, EpiHiper, EpiModel, epinow2, epipack, epiworld, Epydemix, epymorph, flepiMoP, GLEAM, individual, Kendrick, LASER, MEmilio, Mesa, MetaCast, MIRA, NDlib, nosoi, odin, OpenABM, OpenMalaria, Optima, Pandemic Simulator, PEtab, pomp, pyABC, PyRoss, SBML, SimInf, SimpactCyan, Stan, STDSIM, summer2, SynthPops, Thanzi la Onse (TLO), Vivarium.

Count models built on Starsim or sharing its code (Covasim, HPVsim, FPsim, STIsim, TBsim, malariasim, and others) as part of Starsim v3: score Starsim v3 on what any of them has, at its last release before its Starsim v4 port.

## The scale

| Score | Meaning |
|---:|---|
| 90 | Essentially the same |
| 75 | The same idea in much the same form |
| 50 | The same idea in a different form |
| 25 | Has part of it |
| 0 | Does not have it, or only something loosely like it |

- 0 is the default, and the most common score by far. Give nothing for vague resemblance.
- Score the whole claim. A framework with one of its three parts has part of it.
- A framework without the capability an item is about scores 0, however close its ideas: one without agents gets 0 on every item for agents, one without declared models (Starsim v3 included) gets 0 on every item about declaring a disease, one without places gets 0 on places and movement, one that doesn't let you choose a solver gets 0 on choosing a solver, and one without built-in fitting (or fitting in a companion package) gets 0 on fitting.
- It counts if the framework has it as a feature or a documented pattern, not if a user could program it.
- Look wherever a framework might keep something before giving 0. For example, parameter bounds may be in a calibration class instead of a parameter class.
- Be equally strict with every framework, Starsim v3 included.

## Steps

Use a working folder outside the repos, which are read-only.

### 1. Three separate passes

Run three subagents that can't see each other's work. If you have no subagents, use three fresh sessions; three passes in one context are not independent. Give each the scale, the rules above, the inputs, and one starting point:

1. **The user's side:** v4's tutorials, user guide, and examples.
2. **The builder's side:** v4's code and design documents.
3. **The modeler's side:** the job itself. List what someone needs to build, check, run, fit, and share a disease model, then see how v4 does each.

If different AI models are available, use a different one for each pass: passes by the same model share its blind spots.

Each pass:

- **Splits v4 into 95 to 105 items of equal size**, in 12 to 20 areas. Size is how much of v4 an item is: how much of the design it accounts for, and how much it matters to someone using it. There are no weights, so the split is the judgment. Split large ideas and lump small ones.
- **Covers all of v4:** what it does, what it is like to use, and how it is built.
- **Makes each item a claim that can be checked**, with one idea in it where possible. Claims with several parts cause most of the later disagreements.
- **Balances** items for agent-based and for compartmental models, to about equal numbers. The rest apply to both. Mark an item `agents` or `compartments` only if it can't apply to the other; strains, contact matrices, and values by group apply to both.
- **Keeps each area to one capability**, so that a framework either has the area's capability or not. In particular: diseases declared as states and transitions ("declared dynamics") apart from diseases written as code ("explicit dynamics"), with features that work in both, such as strains and dwell times, elsewhere; places and movement apart from demographics; contact networks between agents apart from mixing between groups; and importing and exporting models apart from the disease library.
- **Scores every framework on every item**, checking source code for any score of 75 or more, and for every Starsim v3 score.

Each writes `pass1.yaml`, `pass2.yaml`, or `pass3.yaml`, and reports no totals:

```yaml
Area name:
  Item name:
    what: 'The claim about v4, in one line'
    paradigm: agents            # or compartments, or both
    like: {starsim: 75, camdl: 50}    # Leave out zeros; lowercase names, the same in every file
    why: 'The evidence for the main scores, in one line'
```

Check each with `python influences.py check pass1.yaml`, and agree on one spelling of each framework's name. Starsim v3 must be `starsim`.

### 2. One list of items

Read all three and write `items.yaml`: one list of about 100 items, with what each came from. Don't look at the scores while you do this.

```yaml
Area name:
  Item name:
    what: 'The claim, reworded if needed'
    paradigm: both
    from: {pass1: [Item name], pass2: [Item name, Another item], pass3: []}    # Which pass items it is made of
    sources: [camdl, siminf]    # Only if a topic in history.yaml describes it
```

Keep what two or three passes agree on. Keep an item from only one pass if it really is about 1% of v4; otherwise lump it with another, or drop it and say so. List several items from one pass only when the new item is made of them: their scores are averaged.

Then give each item that a topic in `history.yaml` describes `sources:`, the topic's list of frameworks, e.g. `sources: [camdl, siminf]`. Match on what the item claims, not its name, and leave it out where no topic fits.

Then run `python influences.py merge`. It writes `scores.yaml`, with the middle score of the passes that have each item, and `disputes.yaml`, with every score where the passes are 50 or more apart, and every score on an item that only one pass had. The scores in `disputes.yaml` are shuffled and don't say which pass gave them.

### 3. Settle the disputes

Give `items.yaml` and `disputes.yaml` to a new subagent that took no part in the passes. It decides every dispute from evidence, not by averaging: source code first, then documentation, then reviews. General knowledge is the last resort. Tell it to rule the same way for every framework on the same evidence (e.g. if bounds kept in a separate class are worth 50 for one, they are worth 50 for all), and to check this item by item at the end. It writes `rulings.yaml`:

```yaml
camdl:
  Item name: {score: 50, by: source, why: 'The evidence, with the file or page'}    # by: source, docs, review, or knowledge
```

### 4. Work out the shares

`python influences.py shares` applies the rulings and writes `results.md`. For each item:

- **New** is what the closest framework lacks. Parts that other frameworks have separately count as new, since combining them is new.
- **Known sources**, if the item has them, share what is covered by their order in `history.yaml`, the first most (only those with a score count). Starsim v3 gets nothing unless it is one of them.
- **Otherwise Starsim v3** is credited first, with its whole score, because v4 was built from it, and the others share the rest of what the closest framework has, in proportion to their scores.

Then, so that no area credits fewer than three frameworks, an area with fewer than three frameworks credited also credits those most similar on average over its items until there are three. Each gets its part of what the closest other framework covers of the rest of each item, beyond Starsim v3's score, taken from Starsim v3 and New in proportion to their shares. Areas with three or more are unchanged.

It also works out how low New would be if those separate parts counted as old and didn't overlap (scores add up).

### 5. Check, then report

Before writing, check the ten items that matter most: those with the most new, and those where Starsim v3 has 75 or more. Correct a score only for a reason in the evidence, and list each correction.

Write `report.md`, short and in plain language:

1. The shares, with New and its low bound, and Starsim v3's share without the known sources.
2. The same for each pass alone, to show how much depends on who did it.
3. Shares by area, and for agents, compartments, and both.
4. What is new, and the closest framework to each of the largest areas.
5. How far to trust it: how many disputes there were and what they were settled on, the scores you are least sure of, and whether the passes were by the same model.
6. Versions of everything, and mistakes you found in the reviews.

Say plainly that New counts what the closest framework lacks, so it includes old pieces combined in a new way. The more frameworks are surveyed, the lower it gets.
