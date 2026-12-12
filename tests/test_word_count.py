import unittest

from examples.word_count import compare, dispatch


class WordCountTests(unittest.TestCase):
    def test_total_can_hide_a_missing_contribution(self):
        numbers, checked = compare()
        self.assertEqual(numbers.status, "unchanged")
        self.assertEqual(numbers.observations, (True, True, True, True))
        self.assertEqual(checked.observations, (True, False, False, True))
        checked.require()

    def test_new_input_and_reversed_roles(self):
        lines = ("太阳 月亮", "星 星")
        ok = dispatch({"first": 1, "second": 0}, lines)
        self.assertTrue(ok["accept"])
        self.assertEqual(ok["total"], {"太阳": 1, "月亮": 1, "星": 2})
        duplicate = dispatch({"first": 1, "second": 1}, lines)
        self.assertFalse(duplicate["correct"])
        self.assertFalse(duplicate["accept"])

    def test_missing_and_invalid_lines(self):
        self.assertFalse(dispatch({"first": 0}, ("sky", ""))["accept"])
        for index in (-1, 2, False):
            with self.subTest(index=index), self.assertRaises(ValueError):
                dispatch({"first": index})
