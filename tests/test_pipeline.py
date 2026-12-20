import pytest

from midweek_lights.cli import build_parser
from midweek_lights.render.samples import SAMPLE_TABLE
from midweek_lights.video.script_spec import LiveData, ScriptError, parse_beats, to_post_meta

SPEC = {
    "slug": "md7-race",
    "title": "Who can still make the top 8?",
    "tags": ["UCL"],
    "beats": [
        {
            "scene": "score_card",
            "match": {"home": "A", "away": "B", "home_goals": 1, "away_goals": 0},
            "lines": ["One."],
        },
        {"scene": "standings", "start": 0, "highlight": ["Northbridge"], "lines": ["Two."]},
        {"scene": "scenario", "start": 2, "lines": ["Three."]},
    ],
}


def test_script_parses_into_beats():
    data = LiveData(SAMPLE_TABLE, [])
    short = parse_beats(SPEC, data)
    assert short.slug == "md7-race" and len(short.beats) == 3
    assert to_post_meta(SPEC).title.startswith("Who can")


@pytest.mark.parametrize(
    "bad",
    [
        {**SPEC, "slug": "../etc"},
        {**SPEC, "beats": [{"scene": "pitch", "lines": ["x"]}]},
        {**SPEC, "beats": [{"scene": "standings", "lines": []}]},
        {**SPEC, "beats": []},
    ],
)
def test_bad_scripts_are_rejected(bad):
    with pytest.raises(ScriptError):
        parse_beats(bad, LiveData(SAMPLE_TABLE, []))


def test_cli_has_every_pipeline_step():
    parser = build_parser()
    for step in ["snapshot", "render", "publish", "report", "sample", "voice-samples"]:
        assert parser.parse_args([step]).command == step
