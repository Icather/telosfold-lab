import json
import unittest

from telosfold import demo, probe


def review(run, **overrides):
    options = dict(inputs={"writer": "done", "reviewer": "approved"},
                   member="reviewer", replace_with="revise",
                   observe=lambda row: row["destination"], expect=("live", "drafts"))
    return probe(run, **{**options, **overrides})


class InterventionTests(unittest.TestCase):
    def test_positive_and_negative_control(self):
        live, tape = demo()
        live.require()
        self.assertEqual(live.observations, ("published", "drafts", "drafts", "published"))
        self.assertEqual(tape.status, "unchanged")
        with self.assertRaises(AssertionError):
            tape.require()

    def test_same_conditions_and_fresh_inputs(self):
        inputs = {"writer": {"pieces": [1]}, "reviewer": "approved"}
        path = []

        def pipeline(messages):
            path.append(messages["reviewer"])
            self.assertEqual(list(messages), ["writer", "reviewer"])
            self.assertEqual(messages["writer"]["pieces"].pop(), 1)
            messages.pop("writer")
            return {"destination": "live" if messages["reviewer"] == "approved" else "drafts"}

        r = review(pipeline, inputs=inputs)
        self.assertEqual(inputs["writer"]["pieces"], [1])
        self.assertEqual(path, ["approved", "revise", "revise", "approved"])
        self.assertEqual(r.status, "observed")
        self.assertNotIn("pieces", json.dumps(r.as_dict()))

    def test_changed_logs_do_not_imply_changed_effects(self):
        r = review(lambda m: {"destination": "live", "logs": m})
        self.assertEqual(r.status, "unchanged")

    def test_reused_object_is_snapshotted(self):
        state = {}
        def run(m):
            state["queue"] = "live" if m["reviewer"] == "approved" else "drafts"
            return state
        review(run, observe=lambda x: x,
               expect=({"queue": "live"}, {"queue": "drafts"})).require()

    def test_noisy_baseline_or_replacement(self):
        for sequence in (["live", "drafts", "drafts", "oops"],
                         ["live", "oops", "drafts", "live"]):
            it = iter(sequence)
            r = review(lambda _: {"destination": next(it)})
            self.assertEqual(r.status, "unstable")

    def test_stable_but_wrong_result(self):
        wrong = review(lambda _: {"destination": "archived"})
        self.assertEqual(wrong.status, "baseline_mismatch")
        wrong = review(lambda m: {"destination": "live" if m["reviewer"] == "approved" else "gone"})
        self.assertEqual(wrong.status, "unexpected")

    def test_invalid_or_null_interventions(self):
        def run(_):
            self.fail("Invalid interventions must fail before the first run.")
        for overrides in ({"member": "missing"}, {"replace_with": "approved"},
                          {"expect": ("live", "live")}, {"expect": ("live",)},
                          {"replace_with": float("inf")}, {"replace_with": {1: "value"}},
                          {"replace_with": ["x", {"a": object()}]},
                          {"inputs": {"reviewer": {"x": 1, "y": 2}}, "replace_with": {"y": 2, "x": 1}}):
            with self.subTest(overrides=overrides):
                with self.assertRaises((ValueError, TypeError)):
                    review(run, **overrides)

    def test_types_are_preserved(self):
        r = review(lambda m: {"destination": True if m["reviewer"] == "approved" else 1},
                   expect=(True, 1))
        self.assertTrue(r.passed)

    def test_execution_error_is_never_reported_as_an_effect(self):
        def crash(_):
            raise RuntimeError("unavailable")
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            review(crash)


if __name__ == "__main__":
    unittest.main()
