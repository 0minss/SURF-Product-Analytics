import gzip
import io
import json
import sys
import unittest
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import surf_analytics as sa
from export import kst_day_blocks, parse_export
from sample_data import make_sample

P = "event_properties."


def log(*events):
    rows = []
    for i, e in enumerate(events):
        row = {"uuid": f"u{i}", "event_time": "2030-01-01 00:00:00", "event_type": "dwell_time", "user_id": "m1",
               "device_id": "d1", P + "[Amplitude] Page Domain": sa.PRODUCTION_DOMAIN}
        row.update(e)
        rows.append(row)
    return sa.normalize(pd.DataFrame(rows))


class ExportTest(unittest.TestCase):
    def test_kst_day_has_24_unique_utc_hours(self):
        blocks = kst_day_blocks(date(2026, 1, 22))
        self.assertEqual(blocks[0], ("20260121T15", "20260121T20"))
        self.assertEqual(blocks[-1][1], "20260122T14")
        hours = [h for a, b in blocks for h in pd.date_range(pd.to_datetime(a, format="%Y%m%dT%H"),
                                                          pd.to_datetime(b, format="%Y%m%dT%H"), freq="h")]
        self.assertEqual((len(hours), len(set(hours))), (24, 24))

    def test_zip_with_gzip_lines(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("a.json.gz", gzip.compress(b"\n".join(json.dumps({"n": n}).encode() for n in (1, 2))))
        self.assertEqual(parse_export(buffer.getvalue()), [{"n": 1}, {"n": 2}])


class CleaningTest(unittest.TestCase):
    def test_utc_is_moved_to_the_next_kst_day(self):
        df = log({"event_time": "2030-01-01 15:30:00"})
        self.assertEqual(df["date"][0], date(2030, 1, 2))

    def test_same_uuid_is_removed(self):
        self.assertEqual(len(sa.deduplicate(log({"uuid": "x"}, {"uuid": "x"}))), 1)

    def test_missing_ids_are_not_treated_as_duplicates(self):
        df = log({"uuid": None, "user_id": None, "device_id": "a"}, {"uuid": None, "user_id": None, "device_id": "b"})
        self.assertEqual(len(sa.deduplicate(df, window_seconds=3)), 2)

    def test_attempt_and_success_sharing_a_request_are_kept(self):
        df = log({"event_type": "click_comment_submit", P + "request_id": "r"},
                 {"event_type": "comment.create", P + "request_id": "r"})
        self.assertEqual(len(sa.deduplicate(df)), 2)

    def test_localhost_is_excluded(self):
        self.assertEqual(len(sa.production_only(log({}, {P + "[Amplitude] Page Domain": "localhost"}))), 1)


class MetricTest(unittest.TestCase):
    def test_missing_success_is_not_zero_percent(self):
        row = sa.kpi_table(log({"event_type": "click_comment_submit"})).set_index("지표").loc["댓글 작성"]
        self.assertTrue(pd.isna(row["전환율"]))
        self.assertIn("측정 불가", row["상태"])

    def test_conversion_uses_request_id(self):
        df = log({"event_type": "click_comment_submit", P + "request_id": "a"},
                 {"event_type": "click_comment_submit", P + "request_id": "b"},
                 {"event_type": "comment.create", P + "request_id": "a"})
        self.assertEqual(sa.kpi_table(df).set_index("지표").loc["댓글 작성", "전환율"], 0.5)

    def test_funnel_ignores_steps_out_of_order(self):
        df = log({"event_type": "b", "event_time": "2030-01-01 00:00:00"},
                 {"event_type": "a", "event_time": "2030-01-01 00:01:00"})
        self.assertEqual(list(sa.ordered_funnel(df, ["a", "b"])["도달"]), [1, 0])

    def test_dwell_uses_page_name_and_drops_long_idle(self):
        df = log({P + "page_name": "/board/1", P + "[Amplitude] Page Path": "/", P + "dwell_time_ms": 4000},
                 {P + "page_name": "/board/2", P + "[Amplitude] Page Path": "/", P + "dwell_time_ms": 99_000_000})
        out = sa.dwell_by_page(df)
        self.assertEqual((out["page"][0], out["기록"][0], out["체류_중앙값"][0]), ("/board/:id", 1, 4.0))

    def test_notice_board_id_is_matched_exactly(self):
        df = log(*[{P + "page_name": p, P + "dwell_time_ms": 3000} for p in ("/board/1", "/board/1/post/3", "/board/10")])
        self.assertEqual(sa.notice_summary(df)["기록"], 2)

    def test_active_rule_falls_back(self):
        self.assertEqual(sa.active_events(log({}))[0], "세션·조회 이벤트")
        self.assertEqual(sa.active_events(log({"event_type": "page_view", P + "page_name": "/"}))[0], "홈 page_view")

    def test_inactivity_counts_every_member_once(self):
        df = log({}, {"user_id": "m2", "event_time": "2030-01-20 00:00:00"})
        self.assertEqual(list(sa.inactivity(df)["회원"]), [1, 0, 1, 0])

    def test_sample_runs_end_to_end(self):
        report = sa.quality_report(make_sample())
        self.assertGreater(report["중복"], 0)
        self.assertEqual(report["개발 환경 이벤트"], 40)


if __name__ == "__main__":
    unittest.main()
