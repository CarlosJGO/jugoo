"""Pack groups into shared horizontal tracks, reusing gaps below shorter groups."""
from math import ceil, sqrt


def board_layout(notes, available_width):
    width = max(240, int(available_width))
    grouped = {}
    for note in notes:
        key = ('group', note['group']) if note.get('group') else ('note', note['id'])
        grouped.setdefault(key, []).append(note)
    groups = list(grouped.items())
    columns = max(1, width // 250)
    track = width / columns
    weights = [sqrt(len(members)) for _, members in groups]
    total = sum(weights) or 1
    spans = [max(1, min(len(members), int(columns * weight / total)))
             for (_, members), weight in zip(groups, weights)]
    while sum(spans) < columns:
        candidates = [i for i, (_, members) in enumerate(groups) if spans[i] < len(members)]
        if not candidates:
            break
        index = max(candidates, key=lambda i: (ceil(len(groups[i][1]) / spans[i]) - ceil(len(groups[i][1]) / (spans[i] + 1)), len(groups[i][1]) / spans[i]))
        spans[index] += 1
    skyline = [0] * columns
    items, bands = [], []
    for (key, members), span in zip(groups, spans):
        compact = key[0] == 'group' and len(members) > 1
        cell_h = 242 if compact else 294
        header = 28 if compact else 0
        slot = min(range(columns - span + 1), key=lambda i: (max(skyline[i:i + span]), i))
        y = max(skyline[slot:slot + span])
        height = ceil(len(members) / span) * cell_h + header
        if compact:
            bands.append(dict(x=slot * track, y=y, width=span * track - 10, height=height, name=key[1]))
        for index, note in enumerate(members):
            items.append(dict(note=note, compact=compact, x=(slot + index % span) * track,
                              y=y + header + index // span * cell_h, width=track, height=cell_h))
        skyline[slot:slot + span] = [y + height + 16] * span
    return dict(items=items, bands=bands, height=max(skyline, default=0))
