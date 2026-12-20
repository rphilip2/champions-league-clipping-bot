from collections import Counter

from PIL import Image

from midweek_lights.data.models import Match, StandingRow
from midweek_lights.data.qualification import games_left, outlooks
from midweek_lights.render import style
from midweek_lights.render.frames import render_scene
from midweek_lights.render.samples import SAMPLE_MATCH, SAMPLE_TABLE
from midweek_lights.render.scenario import draw_scenario
from midweek_lights.render.score_card import draw_score_card
from midweek_lights.render.standings import draw_standings, zone


def _table(points):
    return [StandingRow(i + 1, f"T{i}", 6, 0, 0, 0, 0, p) for i, p in enumerate(points)]


def test_clinched_and_out_are_safe_bounds():
    # 36 teams; leader far ahead with one game left, bottom team hopeless.
    pts = [30] + [12] * 34 + [0]
    table = _table(pts)
    looks = {o.team: o for o in outlooks(table, Counter({r.team: 1 for r in table}))}
    assert looks["T0"].clinched_top8
    assert looks["T35"].out_of_top24
    mid = looks["T10"]
    assert not mid.clinched_top8 and not mid.out_of_top8


def test_games_left_ignores_finished():
    played = Match("A", "B", 1, 0, "FINISHED", "", "LEAGUE_STAGE", 1)
    upcoming = Match("A", "C", None, None, "SCHEDULED", "", "LEAGUE_STAGE", 7)
    assert games_left([played, upcoming]) == Counter({"A": 1, "C": 1})


def test_zone_labels():
    assert zone(8)[1] == "Round of 16"
    assert zone(9)[1] == "Play-off"
    assert zone(25)[1] == "Out"


def test_each_renderer_draws_full_size_frame(tmp_path):
    looks = outlooks(SAMPLE_TABLE, Counter({r.team: 2 for r in SAMPLE_TABLE}))
    figs = [
        draw_score_card(SAMPLE_MATCH),
        draw_standings(SAMPLE_TABLE),
        draw_scenario(looks, cut8_points=10, cut24_points=4),
    ]
    for i, fig in enumerate(figs):
        style.save_frame(fig, tmp_path / f"{i}.png")
        assert Image.open(tmp_path / f"{i}.png").size == (1080, 1920)


def test_render_scene_renders_intro_then_holds(tmp_path):
    scene = render_scene(
        lambda t: draw_score_card(SAMPLE_MATCH, t), tmp_path, duration=4, intro=0.2, fps=10
    )
    assert len(scene.frames) == 3
    assert abs(scene.duration - 4) < 0.11
