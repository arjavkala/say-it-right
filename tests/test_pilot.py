import io

import pytest

from tools.pilot import FIELDS, read_orders, summarize


def csv_data(*lines):
    return io.StringIO("\n".join([",".join(FIELDS), *lines]))


TEXT = "t,text,1,1,0,0,0,0,0,0,0,600,1,0,0"
AUDIO = "a,audio,1,1,0,0,0,0,0,0,0,800,1,0.01,0"


def test_eligible_denominator_includes_unknown_abandoned_and_timeout():
    data = csv_data(
        TEXT,
        AUDIO,
        "b,audio,1,unknown,0,1,0,0,0,0,1,1000,2,0.01,0",
        "c,audio,2,1,1,0,1,1,1,1,0,3000,3,0.01,4",
    )
    result = summarize(read_orders(data))
    assert result["text"]["one_followup_rate"] == 1
    arm = result["audio"]
    assert arm["eligible"] == 3 and arm["unknown_checkout"] == 1
    assert arm["one_followup_rate"] == 1 / 3
    assert arm["median_ms"] == 1000 and arm["p95_ms"] == 3000
    assert arm["cost_per_correct_checkout"] == pytest.approx(10.03 / 2)
    assert arm["timeout"] == 1 and arm["wrong_proposal"] == 1


def test_no_correct_checkouts():
    arm = summarize(read_orders(csv_data(TEXT, AUDIO.replace(",1,1,", ",1,0,"))))[
        "audio"
    ]
    assert arm["cost_per_correct_checkout"] is None


@pytest.mark.parametrize(
    "bad",
    [
        TEXT,
        " ",
        AUDIO.replace("800", "nan"),
        AUDIO.replace("0.01", "-1"),
        AUDIO.replace("audio", "other"),
        AUDIO + ",extra",
    ],
)
def test_bad_orders(bad):
    with pytest.raises(ValueError):
        summarize(read_orders(csv_data(TEXT, bad)))
