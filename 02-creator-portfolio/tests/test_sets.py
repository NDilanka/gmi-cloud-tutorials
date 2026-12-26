import unittest

from portfolio_gen.sets import PROJECTS_PER_SET, load_sets


class SetTests(unittest.TestCase):
    def test_four_sets_of_five_projects(self):
        sets = load_sets()
        self.assertEqual([s.id for s in sets], ["set_01", "set_02", "set_03", "set_04"])
        for portfolio_set in sets:
            self.assertEqual(len(portfolio_set.projects), PROJECTS_PER_SET, portfolio_set.id)

    def test_project_names_are_unique_across_sets(self):
        names = [p.name for s in load_sets() for p in s.projects]
        self.assertEqual(len(names), len(set(names)))

    def test_each_set_repeats_a_tag_so_the_filters_mean_something(self):
        for portfolio_set in load_sets():
            self.assertTrue(any(count >= 2 for count in portfolio_set.tag_counts().values()), portfolio_set.id)


if __name__ == "__main__":
    unittest.main()
