"""Render one still of each renderer to ./output/samples for a quick visual check.

python scripts/render_samples.py
"""

from collections import Counter
from pathlib import Path

from midweek_lights.data.qualification import outlooks
from midweek_lights.render import style
from midweek_lights.render.samples import SAMPLE_MATCH, SAMPLE_TABLE
from midweek_lights.render.scenario import draw_scenario
from midweek_lights.render.score_card import draw_score_card
from midweek_lights.render.standings import draw_standings

out = Path("output/samples")
out.mkdir(parents=True, exist_ok=True)
style.save_frame(draw_score_card(SAMPLE_MATCH), out / "score_card.png")
style.save_frame(draw_standings(SAMPLE_TABLE, highlight={"Northbridge"}), out / "standings.png")
looks = outlooks(SAMPLE_TABLE, Counter({r.team: 2 for r in SAMPLE_TABLE}))
pts = sorted((r.points for r in SAMPLE_TABLE), reverse=True)
style.save_frame(
    draw_scenario(looks[3:13], cut8_points=pts[7], cut24_points=pts[-1]), out / "scenario.png"
)
print(f"wrote {out}")
