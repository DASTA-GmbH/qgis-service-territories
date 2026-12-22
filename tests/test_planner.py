import random
import unittest
from dataclasses import replace

from dasta_service_territories.planner import Job, PlanError, plan, MAX_ROWS


class PlanningTests(unittest.TestCase):
    def assert_rejected(self, key, jobs, teams=1, hours=60, wgs84=False):
        with self.assertRaises(PlanError) as error:
            plan(jobs, teams, hours, wgs84)
        self.assertEqual(error.exception.key, key)

    def test_exact_capacity_in_minutes(self):
        for minutes in (59, 60, 61):
            team, = plan([Job(1, 0, 0, 12, minutes)], 1, 12)
            self.assertEqual(team.spare, 12 * (60 - minutes))

    def test_one_heavy_site_beats_equal_counts(self):
        jobs = [Job(i, i, 0, 1, work) for i, work in enumerate((60, 20, 20, 20))]
        teams = plan(jobs, 2, 1)
        self.assertEqual([len(t.jobs) for t in teams], [1, 3])
        self.assertEqual([t.spare for t in teams], [0, 0])

    def test_duplicate_location_preserved(self):
        jobs = [Job(i, x, 0, 2, 20) for i, x in enumerate((1, 1, 2))]
        a, b = plan(jobs, 2, 1)
        self.assertEqual([r.fid for r in a.jobs], [0, 1])
        self.assertEqual((a.spare, b.spare), (-20, 20))
        self.assert_rejected("sites", jobs, 3)
        self.assert_rejected("duplicate", [jobs[0]] * 2)

    def test_longitude_scaling_affects_direction(self):
        jobs = [Job(i, x, y, 1, 60)
                for i, (x, y) in enumerate(((0, 60), (2, 60), (0, 61.5), (2, 61.5)))]
        self.assertEqual({j.fid for j in plan(jobs, 2, 1, True)[0].jobs}, {0, 1})
        self.assertEqual({j.fid for j in plan(jobs, 2, 1)[0].jobs}, {0, 2})

    def test_reject_extents_and_positions(self):
        a = Job(1, 0, 0, 1, 60)
        for x, y in ((-181, 0), (181, 0), (0, 81), (0, -81)):
            self.assert_rejected("coordinates", [replace(a, x=x, y=y)], wgs84=True)
        for x, y in ((7, 0), (0, 7)):
            b = replace(a, fid=2, x=x, y=y)
            self.assert_rejected("extent", [a, b], wgs84=True)
        for bad in (float("inf"), float("nan")):
            self.assert_rejected("geometry", [replace(a, x=bad)])

    def test_bad_values_and_bounds(self):
        a = Job(1, 0, 0, 1, 60)
        self.assert_rejected("empty", [])
        for bad in (None, -1, 0, "4", True, 2.5, 100001, float("inf"), float("nan")):
            self.assert_rejected("visits", [replace(a, visits=bad)])
            self.assert_rejected("minutes", [replace(a, minutes=bad)])
            self.assert_rejected("teams", [a], bad)
            self.assert_rejected("hours", [a], 1, bad)
        self.assert_rejected("teams", [a], 13)
        self.assert_rejected("minutes", [replace(a, minutes=1441)])

    def test_deterministic_unique_and_conserved(self):
        rand = random.Random(421)
        for n in range(1, 36):
            jobs = [Job(i, rand.randint(1, 5), i, rand.randint(1, 99),
                        rand.randint(1, 120)) for i in range(n)]
            for count in range(1, min(n, 12) + 1):
                teams = plan(jobs, count, 270)
                rand.shuffle(jobs)
                self.assertEqual(teams, plan(jobs, count, 270))
                self.assertEqual(len(teams), count)
                self.assertTrue(all(t.jobs for t in teams))
                self.assertEqual(sorted(job.fid for t in teams for job in t.jobs),
                                 list(range(n)))
                self.assertEqual(sum(t.workload for t in teams),
                                 sum(j.visits * j.minutes for j in jobs))

    def test_limit_and_large_workloads(self):
        jobs = [Job(i, i, 0, 100000, 1440) for i in range(MAX_ROWS + 1)]
        self.assert_rejected("size", jobs)
        territory, = plan(jobs[:-1], 1, 1)
        self.assertEqual(territory.workload, 1440000000000)
