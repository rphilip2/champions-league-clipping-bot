"""A complete sample short built from invented sample data (no real clubs, no real results).

python -m midweek_lights.video.sample   # writes output/shorts/sample-table-race.mp4
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from midweek_lights.data.qualification import outlooks
from midweek_lights.render.samples import SAMPLE_MATCH, SAMPLE_TABLE
from midweek_lights.render.scenario import draw_scenario
from midweek_lights.render.score_card import draw_score_card
from midweek_lights.render.standings import draw_standings
from midweek_lights.video.assemble import Beat, Short, build_short
from midweek_lights.voice.kokoro_tts import Narrator


def sample_short() -> Short:
    looks = outlooks(SAMPLE_TABLE, Counter({r.team: 2 for r in SAMPLE_TABLE}))
    pts = sorted((r.points for r in SAMPLE_TABLE), reverse=True)
    return Short(
        slug="sample-table-race",
        beats=[
            Beat(
                lambda t: draw_score_card(SAMPLE_MATCH, t),
                ["Sample data, invented teams.", "Northbridge win a five-goal thriller."],
            ),
            Beat(
                lambda t: draw_standings(SAMPLE_TABLE, highlight={"Northbridge"}, t=t),
                ["That sends them top of the table.", "And look how tight it is behind them."],
            ),
            Beat(
                lambda t: draw_scenario(looks[3:13], pts[7], pts[-1], t=t),
                [
                    "With two games left, six teams can still finish eighth.",
                    "Follow for the full picture after every matchday.",
                ],
            ),
        ],
    )


def main() -> None:
    out = build_short(sample_short(), Narrator(), Path(".cache/work"), Path("output/shorts"))
    print(out)


if __name__ == "__main__":
    main()
