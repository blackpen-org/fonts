"""Train the trees that correct the name rules, one model for Slovak and Czech.

  python -m piifont.build --names rules && python -m piifont.build --names probe
  python -m piifont.train extract data.jsonl build/words.npz
  python -m piifont.train fit build/words.npz

The font itself cuts the text into words, so training sees exactly what the font will
see: word classes, gaps and endings. No name from a document reaches the font.

Every word starts with the rules' verdict as a score: +KEEP when they call it a name,
-(KEEP + ADD) when not. The trees learn from a start of +KEEP or -KEEP, so ADD is how much
surer they must be to add a mark than to keep one. To choose the sizes,
each source was left out in turn, and no source may lose by the model.
"""

import json
import random
import re
import sys
from collections import defaultdict
from multiprocessing import Pool

import lightgbm as lgb
import numpy as np

from .corpus import held_out, kind
from .detect import Detector
from .model import ALIKE, CAPITAL, DATA, FEATURES, JUDGED, JUDGED_ALONE, WINDOW, values

SCALE = 32  # sum steps for one unit of log-odds
KEEP, ADD = 2, 1
TREES, LEAVES, RATE = 60, 12, 0.3
PARTS = ("gap", "ending", "class")
INDEX = {part: {v: i for i, v in enumerate(values(part))} for part in PARTS}
INDEX["class"] |= {new: INDEX["class"][old] for new, old in ALIKE.items()}
KNOWN = {*INDEX["gap"], *INDEX["ending"], *INDEX["class"], "s.0"}
fonts = {}


def source(row):
    """Where a row comes from: the kind of a real document, the generator of a synthetic one."""
    name = kind(row)
    return row["language"] + " " + (re.sub(r"[-_]?v?\d[\d.m]*", "", row["info"]["source"]) if name == "synthetic" else name)


def words(font, row):
    """Features of each capitalised word, whether it belongs to a person, and where it starts."""
    text, name = row["text"], set()
    for key, places in row["spans"].items():
        if key.split(":")[0] in ("first_name", "last_name"):
            for a, b in places:
                name.update(range(a, b))
    features, labels, starts, at = [], [], [], 0
    for line in text.split("\n"):
        seen = [(n, c) for n, c in font.glyphs(line) if n in KNOWN]
        table = []
        for i in range(0, len(seen), 4):
            gap, ending, _, word = (n for n, _ in seen[i : i + 4])
            table.append((INDEX["gap"][gap], INDEX["ending"][ending], INDEX["class"][word]))
        for i in range(WINDOW, len(table) - WINDOW):
            word, cluster = seen[4 * i + 3]
            if word not in ("w.lower", "w.number", "w.long", "w.identifier", "w.pad"):
                features.append([v for t in table[i - WINDOW : i + WINDOW + 1] for v in t])
                labels.append(at + cluster in name)
                starts.append(at + cluster)
        at += len(line) + 1
    return features, labels, starts


def judge(row):
    code = row["language"]
    if code not in fonts:
        fonts[code] = [Detector(f"zataino-sans-{code}-{kind}") for kind in ("probe", "rules")]
    probe, rules = fonts[code]
    x, y, starts = words(probe, row)
    named = {i for a, b, k in rules.spans(row["text"]) if k == "nm" for i in range(a, b)}
    return source(row), x, y, [p in named for p in starts]


def extract(data, out, limit=1500):
    """Words of up to `limit` rows of every source, training part only."""
    groups = defaultdict(list)
    for line in open(data, encoding="utf-8"):
        if '"sk"' in line or '"cz"' in line:
            row = json.loads(line)
            if row["language"] in ("sk", "cz") and not held_out(row):
                groups[source(row)].append(row)
    pick = random.Random(5)
    rows = [r for g in groups.values() if len(g) >= 150 for r in pick.sample(g, min(limit, len(g)))]
    pick.shuffle(rows)
    x, y, r, s = [], [], [], []
    with Pool(8) as pool:
        for name, a, b, c in pool.imap_unordered(judge, rows, chunksize=20):
            x += a; y += b; r += c; s += [name] * len(b)
    np.savez_compressed(out, x=np.array(x, np.int16), y=np.array(y, bool), r=np.array(r, bool), s=np.array(s))
    print(len(rows), "rows,", len(y), "words,", len(groups), "sources")


def load(path):
    data = np.load(path)
    return (data[k] for k in "xyrs")


def weights(s):
    """Every source counts the same, a real one twice."""
    names, where, count = np.unique(s, return_inverse=True, return_counts=True)
    real = np.array([" ".join(n.split()[1:]) in ("contracts", "court decisions", "supreme court", "legal notices", "Czech court") for n in names])
    return ((1 + real) * len(s) / len(names) / count)[where]


def judged(x, r):
    """The words the trees may decide on (see model.py)."""
    column = lambda k, part: x[:, FEATURES.index((k, part))]
    among = lambda values_, kinds: np.isin(values_, [INDEX["class"][c] for c in kinds])
    space = INDEX["gap"]["g.space"]
    beside = (column(0, "gap") == space) & among(column(-1, "class"), CAPITAL) | (column(1, "gap") == space) & among(column(1, "class"), CAPITAL)
    return beside & among(column(0, "class"), JUDGED) | among(column(0, "class"), JUDGED_ALONE) & ~r


def boost(x, y, r, s, trees=TREES, leaves=LEAVES, rate=RATE, keep=KEEP):
    params = dict(objective="binary", num_leaves=leaves, learning_rate=rate, min_data_in_leaf=200, cat_smooth=50,
                  max_cat_threshold=16, cat_l2=30, lambda_l2=20, feature_fraction=0.7, verbose=-1, num_threads=3, seed=1)
    ours = judged(x, r)
    x, y, r, s = x[ours], y[ours], r[ours], s[ours]
    data = lgb.Dataset(x, y, weight=weights(s), init_score=np.where(r, keep, -keep), categorical_feature=list(range(len(FEATURES))))
    return lgb.train(params, data, trees)


def verdict(booster, x, r, keep=KEEP, add=ADD):
    return np.where(judged(x, r), booster.predict(x, raw_score=True) + np.where(r, keep, -keep - add) > 0, r)


def measure(marked, truth):
    p, r = (marked & truth).sum() / max(1, marked.sum()), (marked & truth).sum() / max(1, truth.sum())
    return p, r, 2 * p * r / max(1e-9, p + r)


def nested(node):
    """LightGBM's tree as [feature, values that go left, left, right]."""
    if "leaf_value" in node:
        return round(node["leaf_value"] * SCALE)
    left = [values(FEATURES[node["split_feature"]][1])[int(v)] for v in str(node["threshold"]).split("||")]
    return [node["split_feature"], left, nested(node["left_child"]), nested(node["right_child"])]


def fit(path):
    booster = boost(*load(path))
    trees = [nested(t["tree_structure"]) for t in booster.dump_model()["tree_info"]]
    start = [round(-(KEEP + ADD) * SCALE), round(KEEP * SCALE)]
    (DATA / "model.json").write_text(json.dumps({"start": start, "trees": trees}, ensure_ascii=False))
    booster.save_model("build/model.txt")
    print(len(trees), "trees saved")


if __name__ == "__main__":
    {"extract": extract, "fit": fit}[sys.argv[1]](*sys.argv[2:])
