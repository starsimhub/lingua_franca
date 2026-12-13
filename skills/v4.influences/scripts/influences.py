"""
The arithmetic for the v4.influences skill. Run it in the folder with the YAML files:

    python influences.py check pass1.yaml    Check one pass, and count its items
    python influences.py merge               items.yaml and the passes -> scores.yaml and disputes.yaml
    python influences.py shares              The above, rulings.yaml, and union.yaml -> results.md
"""
import random
import statistics
import sys
from pathlib import Path

import yaml

scale = [0, 25, 50, 75, 90]
passes = ['pass1', 'pass2', 'pass3']
first = 'starsim' # Credited before the others, as v4 was built from it
kinds = ['agents', 'compartments', 'both']


def load(name):
    return yaml.safe_load(Path(name).read_text())


def save(name, data):
    Path(name).write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000))
    print(f'Wrote {name}')


def flatten(areas):
    """ All items by name, without the areas; names must be unique """
    out = {}
    for area, items in areas.items():
        for name, item in items.items():
            if name in out:
                raise ValueError(f'Two items are called "{name}"')
            out[name] = item | dict(area=area)
    return out


def nearest(val):
    """ The nearest score on the scale, or the lower of two that are equally near """
    return min(scale, key=lambda score: (abs(score - val), score))


def check(name):
    """ Check one pass, and print what is in it """
    items = flatten(load(name))
    for key, item in items.items():
        bad = {framework: score for framework, score in (item['like'] or {}).items() if score not in scale}
        if bad:
            raise ValueError(f'"{key}" has scores that are not on the scale: {bad}')
        if item['paradigm'] not in kinds:
            raise ValueError(f'"{key}" has paradigm "{item["paradigm"]}", not one of {kinds}')
    print(f'{len(items)} items: ' + ', '.join(f'{sum(item["paradigm"] == kind for item in items.values())} {kind}' for kind in kinds))
    print('Frameworks: ' + ', '.join(sorted({framework for item in items.values() for framework in item['like'] or {}})))


def merge():
    """ The middle score for each item and framework, and the scores to settle """
    data = {name: flatten(load(f'{name}.yaml')) for name in passes}
    items = flatten(load('items.yaml'))
    rng = random.Random(1)
    scores, disputes = {}, {}
    for key, item in items.items():
        given = [] # One set of scores for each pass that has the item
        for name in passes:
            likes = [data[name][source]['like'] or {} for source in item['from'].get(name) or []]
            if likes:
                given.append({framework: nearest(sum(like.get(framework, 0) for like in likes)/len(likes)) for framework in set().union(*likes)})
        if not given:
            raise ValueError(f'"{key}" does not come from any pass')
        scores[key] = {}
        for framework in sorted(set().union(*given)):
            vals = [like.get(framework, 0) for like in given]
            scores[key][framework] = nearest(statistics.median(vals))
            if len(vals) == 1 or max(vals) - min(vals) >= 50:
                rng.shuffle(vals)
                disputes.setdefault(framework, {})[key] = vals
    save('scores.yaml', scores)
    save('disputes.yaml', dict(sorted(disputes.items())))
    print(f'{len(items)} items, {sum(len(val) for val in disputes.values())} scores to settle')
    for name in passes:
        unused = set(data[name]) - {source for item in items.values() for source in item['from'].get(name) or []}
        print(f'Not used from {name}: {", ".join(sorted(unused)) or "none"}')


def credit(like, covered):
    """ Share one item: the first framework in full, the others in proportion up to what is covered, and the rest is new """
    base = like.get(first, 0)
    others = {key: val for key, val in like.items() if key != first and val}
    total = sum(others.values())
    if not others:
        covered = base
    shares = {key: (covered - base)*val/total for key, val in others.items()}
    return shares | {first: base, 'new': 100 - covered}


def average(shares):
    """ The mean share of each framework over several items, largest first, with new at the end """
    keys = {key for share in shares for key in share}
    mean = {key: sum(share.get(key, 0) for share in shares)/len(shares) for key in keys}
    return dict(sorted(mean.items(), key=lambda pair: (pair[0] == 'new', -pair[1])))


def shares():
    """ Apply the rulings and the overlap, and write the shares """
    items, scores, disputes, rulings, union = flatten(load('items.yaml')), load('scores.yaml'), load('disputes.yaml'), load('rulings.yaml'), load('union.yaml')
    missing = [f'{framework}: {key}' for framework, keys in disputes.items() for key in keys if key not in rulings.get(framework, {})]
    missing += [f'overlap: {key}' for key in items if key not in union]
    if missing:
        raise ValueError('Not settled yet: ' + '; '.join(missing))
    for framework, keys in rulings.items():
        for key, ruling in keys.items():
            if ruling['score'] not in scale:
                raise ValueError(f'The ruling on "{key}" for {framework} is not on the scale')
            scores[key][framework] = ruling['score']

    result = {}
    for key in items:
        best, covered = max(scores[key].values(), default=0), union[key]['covered']
        if not best <= covered <= 100:
            print(f'"{key}" has {covered} covered, but its highest score is {best}: using {min(max(covered, best), 100)}')
        result[key] = credit(scores[key], min(max(covered, best), 100))

    closest = lambda likes: average([credit(like, max(like.values(), default=0)) for like in likes])
    total = average(list(result.values()))
    most = statistics.mean(100 - max(like.values(), default=0) for like in scores.values())
    least = statistics.mean(max(0, 100 - sum(like.values())) for like in scores.values())
    out = ['# Results', '', f'{len(items)} items. New is {total["new"]:.0f}%: between {least:.0f}% if frameworks did not overlap and {most:.0f}% if they overlapped completely.', '']
    out += ['| Framework | Share |', '|---|---:|'] + [f'| {key} | {val:.1f}% |' for key, val in total.items()]

    out += ['', '## Each pass alone', '', 'Counting only the closest framework for each item, so compare these with each other, not with the table above.', '']
    alone = [closest([item['like'] or {} for item in flatten(load(f'{name}.yaml')).values()]) for name in passes] + [closest(list(scores.values()))]
    out += ['| Framework | ' + ' | '.join(passes) + ' | Reconciled |', '|---|' + '---:|'*4]
    out += [f'| {key} | ' + ' | '.join(f'{val.get(key, 0):.1f}%' for val in alone) + ' |' for key in total]

    for title, field in [('By kind of item', 'paradigm'), ('By area', 'area')]:
        out += ['', f'## {title}', '', '| | Items | Starsim 3 | New | Other frameworks |', '|---|---:|---:|---:|---|']
        for group in dict.fromkeys(item[field] for item in items.values()):
            these = [result[key] for key, item in items.items() if item[field] == group]
            mean = average(these)
            rest = ', '.join(f'{key} {val:.0f}%' for key, val in [pair for pair in mean.items() if pair[0] not in [first, 'new']][:4])
            out += [f'| {group} | {len(these)} | {mean[first]:.0f}% | {mean["new"]:.0f}% | {rest} |']

    out += ['', '## By item', '', '| Item | Starsim 3 | New | Closest others (score) | What nobody has |', '|---|---:|---:|---|---|']
    for key, share in sorted(result.items(), key=lambda pair: -pair[1]['new']):
        near = sorted([pair for pair in scores[key].items() if pair[0] != first and pair[1]], key=lambda pair: -pair[1])[:4]
        out += [f'| {key} | {share[first]:.0f}% | {share["new"]:.0f}% | {", ".join(f"{name} ({val})" for name, val in near)} | {union[key].get("why", "")} |']
    Path('results.md').write_text('\n'.join(out) + '\n')
    print('Wrote results.md')


if __name__ == '__main__':
    commands = dict(check=check, merge=merge, shares=shares)
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])
