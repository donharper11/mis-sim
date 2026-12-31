"""Repeat the frozen W22 matrix, controls and rotating competition under W22A–D."""

from concurrent.futures import ProcessPoolExecutor
from itertools import chain, product
from functools import partial
import csv
from scripts.w22_review import jobs, additional, run, opening
from scripts.w22_league import league
from scripts.w22_results import aggregate, ROOT


def simulate(fn, trials, path):
    with ProcessPoolExecutor(12) as pool, path.open("w") as out:
        for i, rows in enumerate(pool.map(partial(fn, commercial=True), trials)):
            if not i:
                writer = csv.DictWriter(
                    out, fieldnames=rows[0], lineterminator="\n", restval=""
                )
                writer.writeheader()
            writer.writerows(rows)
            out.flush()


if __name__ == "__main__":
    opening(*([True] * 11), commercial=True)
    opening(*([True] * 10), planning=False, commercial=False)
    simulate(league, product((0, 1), range(6)), ROOT / "w22ad-league.csv")
    simulate(run, chain(jobs(), additional()), ROOT / "w22ad-rounds.csv")
    for title, cols, rows in aggregate("w22ad"):
        with (ROOT / ("w22ad-" + title.lower().replace(" ", "-") + ".csv")).open(
            "w"
        ) as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(cols)
            writer.writerows(
                [
                    [round(v, 6) if isinstance(v, float) else v for v in row]
                    for row in rows
                ]
            )
