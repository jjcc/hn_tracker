import sqlite3
import unittest
import hn


def fixture(first=1):
    html = ""
    for rank in range(1, 31):
        i = first if rank == 1 else rank
        job = rank == 30
        label = "discuss" if rank == 1 else f"{rank}&nbsp;comments"
        score = "" if job else f'<span class="score">{first+rank} points</span> by <a class="hnuser">abc</a>'
        comments = "" if job else f'<a href="item?id={i}">{label}</a>'
        html += f"""<tr class="athing submission {'job' if job else ''}" id="{i}">
        <td><span class="rank">{rank}.</span></td>
        <td><span class="titleline"><a href="item?id={i}">A &amp; B</a>
        <span>(<a href="from?site=x">x</a>)</span></span></td></tr>
        <tr><td class="subtext"><span class="subline">{score}
        <span class="age" title="2026-01-01T00:00:00 1767225600">
        <a href="item?id={i}">1 hour ago</a></span> | {comments}</span></td></tr>"""
    return html.encode()


class Test(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        hn.init(self.db)

    def test_fields(self):
        rows = hn.parse(fixture())
        self.assertEqual(rows[0], (1, 1, "A & B", hn.HOME+"item?id=1",
                         "news.ycombinator.com", "abc", 1767225600, 2, 0, 0))
        self.assertEqual(rows[1][-2], 2)
        self.assertEqual(rows[-1][-3:], (None, None, 1))

    def test_change(self):
        for t, i in [(60, 1), (120, 31), (180, 1)]:
            self.assertIsNone(hn.record(self.db, t, 60, 200, fixture(i)))
        self.assertEqual(self.db.execute(
            "SELECT story_id,next_rank FROM changes WHERE outcome='exit' ORDER BY ts"
            ).fetchall(), [(1, None), (31, None)])
        self.assertEqual(self.db.execute(
            "SELECT points_delta FROM changes WHERE story_id=2 AND ts=60").fetchone(), (30,))

    def test_gap(self):
        for t in [60, 180, 600]:
            hn.record(self.db, t, 60, 200, fixture())
        self.assertTrue(hn.record(self.db, 120, 60, 200, fixture()[:500]))
        self.assertEqual(self.db.execute("SELECT count(*) FROM changes").fetchone(), (0,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM observations").fetchone(), (90,))


if __name__ == "__main__":
    unittest.main()
