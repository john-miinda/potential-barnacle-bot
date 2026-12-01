import unittest

from app.services.interaction_engine import (
    InteractionEngine,
    InteractionProfile
)


class FakeRandom:

    def __init__(self, value=0):
        self.value = value

    def random(self):
        return self.value

    def uniform(self, minimum, maximum):
        return minimum


class TestInteractionEngine(unittest.TestCase):

    def test_type_text_with_fixed_timing(self):
        emitted = []
        delays = []
        progress = []

        engine = InteractionEngine(
            profile=InteractionProfile(
                name="test",
                min_typing_delay=0.01,
                max_typing_delay=0.01,
                pause_probability=0,
                mistake_probability=0
            ),
            random_source=FakeRandom(0),
            sleep=lambda delay: delays.append(delay),
            typing_callback=emitted.append,
            progress_callback=lambda current, total:
                progress.append((current, total))
        )

        engine.type_text(
            "hello",
            self_check_callback=lambda text: text == "hello"
        )

        self.assertEqual(
            "".join(emitted),
            "hello"
        )
        self.assertEqual(progress[-1], (5, 5))
        self.assertEqual(
            engine.get_logs()[-1]["action"],
            "typing_self_check"
        )

    def test_recoverable_mistake_and_correction(self):
        emitted = []

        engine = InteractionEngine(
            profile=InteractionProfile(
                name="mistake",
                min_typing_delay=0,
                max_typing_delay=0,
                pause_probability=0,
                mistake_probability=1
            ),
            random_source=FakeRandom(0),
            sleep=lambda delay: None,
            typing_callback=emitted.append
        )

        engine.type_text("a")

        self.assertEqual(
            emitted,
            ["s", "\b", "a"]
        )

    def test_smooth_cursor_movement(self):
        positions = []

        engine = InteractionEngine(
            profile=InteractionProfile(
                name="cursor",
                cursor_steps=3,
                cursor_step_delay=0
            ),
            random_source=FakeRandom(0),
            sleep=lambda delay: None,
            cursor_callback=lambda x, y:
                positions.append((x, y))
        )

        engine.move_cursor((0, 0), (10, 10))

        self.assertEqual(
            positions,
            [(3, 3), (7, 7), (10, 10)]
        )

    def test_work_break(self):
        delays = []
        clock_values = iter([0, 2])

        engine = InteractionEngine(
            profile=InteractionProfile(
                name="break",
                min_typing_delay=0,
                max_typing_delay=0,
                pause_probability=0,
                mistake_probability=0,
                work_duration=1,
                break_duration=2
            ),
            random_source=FakeRandom(0),
            sleep=lambda delay: delays.append(delay),
            clock=lambda: next(clock_values)
        )

        engine.type_text("ab")

        self.assertIn(2, delays)

    def test_interaction_self_check(self):
        engine = InteractionEngine(
            profile=InteractionProfile(
                name="check"
            )
        )

        self.assertTrue(
            engine.self_check(lambda: True)
        )

        with self.assertRaises(RuntimeError):
            engine.self_check(lambda: False)

    def test_profile_validation(self):
        with self.assertRaises(ValueError):
            InteractionEngine(
                profile=InteractionProfile(
                    name="invalid",
                    min_typing_delay=-1
                )
            )


if __name__ == "__main__":
    unittest.main()
