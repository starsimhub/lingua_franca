"""
Work out and draw what Starsim v4 shares with each framework, from `influences.yaml`. The
page that shows it (docs/approaches/influences.qmd) calls these functions as it is rendered:

    overall()    One bar per framework: its share of the whole
    similarity() One bar per framework: how similar v4 is to it, before any credit is shared
    paradigms()  The shares of the items for agents, for compartments, and for both
    heatmap()    One row per area and one column per framework, shaded by share
    items()      Every item, with how much of it is new and the frameworks closest to it

`influences.yaml` has how similar each item of v4 is to each framework's version of it (0-100).
`credit()` turns these into shares. Every item counts the same.

To see what they write:

    python scripts/influences.py
"""
import html
import sciris as sc

root = sc.thispath(__file__).parent / 'docs' / 'approaches'
names = dict( # How each framework's name is written, and its review in this folder
    atomica='Atomica', camdl='camdl', emod='EMOD', emulsion='EMULSION', eon='EoN', epidemics='epidemics',
    epihiper='EpiHiper', epimodel='EpiModel', epipack='epipack', epiworld='epiworld', epydemix='Epydemix',
    epymorph='epymorph', flepimop='flepiMoP', individual='individual', laser='LASER', memilio='MEmilio',
    metacast='MetaCast', odin='odin', pandemic_simulator='Pandemic Simulator', siminf='SimInf', starsim='Starsim v3', summer2='summer2', tlo='Thanzi la Onse', vivarium='Vivarium',
)
unreviewed = dict( # Frameworks without a review here, which are added up as "Other"
    catalyst='Catalyst', epidemik='epidemik', epiestim='EpiEstim', epiilm='EpiILM', epinow2='EpiNow2', ergm='ergm', gleam='GLEAM', hubverse='hubverse',
    hybridmodels='hybridModels', kendrick='Kendrick', mesa='Mesa', mira='MIRA', ndlib='NDlib', nosoi='nosoi', openabm='OpenABM', openmalaria='OpenMalaria',
    optima='Optima', petab='PEtab', pomp='pomp', pyabc='pyABC', pyross='PyRoss', repasthpc='Repast HPC', sbml='SBML', simpactcyan='SimpactCyan', stan='Stan', stdsim='STDSIM', 
    synthpops='SynthPops', vahana='Vahana',
)
extras = dict(other='Other', new='New') # Not frameworks with a review: shown last, in gray


def credit(like, sources=None):
    """
    Share one item between the frameworks that have it, given its similarity to each (0-100), and the
    frameworks it is known to have come from (`sources`), if any.

    What the closest framework has is covered, and the rest is new, including parts that other frameworks
    have separately, since combining them is new. With known sources, they share what is covered, by
    their order: of n listed, the first gets n parts, the second n - 1, and so on. Otherwise Starsim v3, which v4 was built from, gets its similarity in
    full, and the others share the rest in proportion to theirs.
    """
    covered = max(like.values(), default=0)
    if sources:
        sources = [key for key in sources if like.get(key)] # Only those with a score
        weights = {key: len(sources) - i for i, key in enumerate(sources)} # The first listed counts most
        return {key: covered*val/sum(weights.values()) for key, val in weights.items()} | dict(new=100 - covered)
    base = like.get('starsim', 0)
    others = {key: val for key, val in like.items() if key != 'starsim'}
    shares = {key: (covered - base)*val/sum(others.values()) for key, val in others.items()}
    return shares | dict(starsim=base, new=100 - covered)


def top_up(items, n=3):
    """
    Give an area at least `n` influences: if fewer frameworks have a share, add those most similar on
    average over its items. On each item, an added framework gets its part of what the closest other
    framework covers of the rest of the item, beyond Starsim v3's score, which is small; it comes out of
    Starsim v3 and New in proportion to their shares.
    """
    have = {key for item in items.values() for key, val in item['shares'].items() if val and key != 'new'}
    if len(have) >= n:
        return
    mean = {}
    for item in items.values():
        for key, val in item['like'].items():
            if key not in have:
                mean[key] = mean.get(key, 0) + val/len(items)
    added = sorted(mean, key=lambda key: -mean[key])[:n - len(have)]
    for item in items.values():
        like, shares = item['like'], item['shares']
        base = like.get('starsim', 0)
        others = {key: val for key, val in like.items() if key != 'starsim'}
        rest = (100 - base)*max(others.values(), default=0)/100 # What the others cover of the rest
        give = {key: rest*others[key]/sum(others.values()) for key in added if key in others}
        pool = shares.get('starsim', 0) + shares['new']
        if not give or not pool:
            continue
        for key in ['starsim', 'new']:
            if key in shares:
                shares[key] -= sum(give.values())*shares[key]/pool
        for key, val in give.items():
            shares[key] = shares.get(key, 0) + val


def load():
    """ The areas, each with its items and shares (the mean over its items), with frameworks without a review added up as "other" """
    areas = {}
    for name, items in sc.loadyaml(root / 'influences.yaml').items():
        shares = {}
        for item in items.values():
            item['shares'] = credit(item['like'], item.get('sources'))
        top_up(items)
        for item in items.values():
            for key, val in item['shares'].items():
                key = key if key in names or key == 'new' else 'other'
                shares[key] = shares.get(key, 0) + val/len(items)
        areas[name] = dict(items=items, shares=shares)
    return areas


def totals(areas):
    """ Each framework's share of the whole, largest first and the extras last """
    keys = {key for area in areas.values() for key in area['shares']}
    n_items = sum(len(area['items']) for area in areas.values())
    share = {key: sum(area['shares'].get(key, 0)*len(area['items']) for area in areas.values())/n_items for key in keys}
    order = sorted([key for key in keys if key not in extras], key=lambda key: -share[key]) + [key for key in extras if key in keys]
    return {key: share[key] for key in order}


def similarity(n=12):
    """ A bar chart of how similar v4 is to each of the closest frameworks, before any credit is shared """
    items = [item for area in load().values() for item in area['items'].values()]
    like = {}
    for item in items:
        for key, val in item['like'].items():
            like[key] = like.get(key, 0) + val/len(items)
    out = ['```{=html}', '<div class="influence-bars">']
    for key in sorted(like, key=lambda key: -like[key])[:n]:
        name = label(key) if key in names else unreviewed.get(key, key)
        out += [f'<div class="name">{name}</div>', f'<div class="track"><div class="bar" style="width:{like[key]:.1f}%"></div><span>{like[key]:.0f}</span></div>']
    out += ['</div>', '```']
    return '\n'.join(out)


def label(key, link=True, folder=''):
    """ A framework's name, linked to its review (in `folder`, relative to the page) """
    if key in extras:
        return extras[key]
    return f'<a href="{folder}{key}.md">{names[key]}</a>' if link else names[key]


def overall():
    """ A bar chart of each framework's share of the whole design """
    areas = load()
    share = totals(areas)
    top = max(share.values())
    out = ['```{=html}', '<div class="influence-bars">']
    for key, val in share.items():
        best = sorted(areas, key=lambda name: -areas[name]['shares'].get(key, 0))[:3]
        tip = f'{label(key, link=False)}: {val:.1f}% overall. Most in: ' + ', '.join(f'{name} ({areas[name]["shares"][key]:.0f}%)' for name in best if key in areas[name]['shares'])
        kind = ' extra' if key in extras else ''
        out += [f'<div class="name">{label(key)}</div>',
                f'<div class="track" title="{html.escape(tip)}"><div class="bar{kind}" style="width:{100*val/top:.1f}%"></div><span>{f"{val:.0f}%" if val >= 0.5 else "<1%"}</span></div>']
    out += ['</div>', '```']
    return '\n'.join(out)


def why(key, area):
    """ The items behind a framework's share of an area, largest first, for the hover text """
    parts = {}
    for name, item in area['items'].items():
        for source, val in item['shares'].items():
            if source == key or (key == 'other' and source not in names and source != 'new'):
                parts[name if key != 'other' else f'{unreviewed.get(source, source)}, {name}'] = val
    best = sorted([name for name in parts if parts[name]], key=lambda name: -parts[name])[:4]
    return 'Most from: ' + '; '.join(best)


def cell(key, val, top, tip, low=0):
    """ One cell of the heatmap: shaded by the share, with what was taken on hover; blank if under `low` """
    if not val or val < low:
        return '<td></td>'
    kind = 'extra' if key in extras else 'source'
    dark = ' dark' if kind == 'source' and val/top > 0.45 else '' # White text on the darker blue cells only
    text = f'{val:.0f}' if val >= 0.5 else '<1'
    return f'<td class="{kind}{dark}" style="--share:{val/top:.2f}" title="{html.escape(tip)}">{html.escape(text)}</td>'


def heatmap(folder='', low=0):
    """ A table of areas by frameworks, each cell shaded by the share and explained on hover, with the overall share at the bottom; `folder` is where the reviews are, relative to the page, and area shares under `low` (%) are left blank """
    areas = load()
    share = totals(areas)
    keys = list(share)
    top = max(val for area in areas.values() for val in area['shares'].values())
    out = ['```{=html}', '<div class="influence-map"><table>', '<thead><tr><th></th>']
    out += [f'<th><div>{label(key, folder=folder)}</div></th>' for key in keys]
    out += ['</tr></thead><tbody>']
    for name, area in areas.items():
        out += [f'<tr><th title="{"&#10;".join(html.escape(item) for item in area["items"])}">{html.escape(name)}</th>']
        for key in keys:
            val = area['shares'].get(key, 0)
            out += [cell(key, val, top, f'{label(key, link=False)}, {name}: {val:.0f}%. ' + why(key, area), low=low)]
        out += ['</tr>']
    out += ['<tr class="overall"><th>Overall</th>'] # Shaded on the same scale as the areas, so it is paler
    out += [cell(key, share[key], top, f'{label(key, link=False)}: {share[key]:.1f}% of the whole design, ') for key in keys]
    out += ['</tr></tbody></table></div>', '```']
    return '\n'.join(out)


def paradigms():
    """ A table of the largest shares among the items for agents, for compartments, and for both """
    items = [item for area in load().values() for item in area['items'].values()]
    out = ['| Items for | Number | Starsim v3 | Other frameworks | New |', '|---|---:|---:|---:|---:|']
    for kind in ['agents', 'compartments', 'both']:
        these = [item['shares'] for item in items if item['paradigm'] == kind]
        starsim, new = [sum(shares.get(key, 0) for shares in these)/len(these) for key in ['starsim', 'new']]
        out += [f'| {kind.capitalize()} | {len(these)} | {starsim:.0f}% | {100 - starsim - new:.0f}% | {new:.0f}% |']
    return '\n'.join(out)


def items():
    """ A table of every item, with how much of it is new and the frameworks closest to it """
    out = ['| Item | What it is | New | Closest (similarity) |', '|---|---|---:|---|']
    for name, area in load().items():
        out += [f'| **{name}** | | **{area["shares"]["new"]:.0f}%** | |']
        for title, item in area['items'].items():
            like = item['like']
            best = sorted(like, key=lambda key: -like[key])[:4]
            closest = ', '.join(f'{names.get(key) or unreviewed.get(key, key)} ({like[key]})' for key in best)
            out += [f'| {title} | {item["what"]} | {item["shares"]["new"]:.0f}% | {closest} |']
    return '\n'.join(out)


if __name__ == '__main__':
    print(overall())
    print(similarity())
    print(paradigms())
    print(heatmap())
    print(items())
