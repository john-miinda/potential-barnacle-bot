from dataclasses import dataclass
from datetime import datetime
import random
import time


@dataclass(frozen=True)
class InteractionProfile:
    name: str
    min_typing_delay: float = 0.035
    max_typing_delay: float = 0.12
    pause_probability: float = 0.05
    pause_min: float = 0.12
    pause_max: float = 0.45
    work_duration: float = 20.0
    break_duration: float = 3.0
    mistake_probability: float = 0.01
    cursor_steps: int = 18
    cursor_step_delay: float = 0.008

    def validate(self):
        if not 0 <= self.pause_probability <= 1:
            raise ValueError("Pause probability must be between 0 and 1.")
        if not 0 <= self.mistake_probability <= 1:
            raise ValueError("Mistake probability must be between 0 and 1.")
        if self.min_typing_delay < 0 or self.max_typing_delay < self.min_typing_delay:
            raise ValueError("Invalid typing delay configuration.")
        if self.pause_min < 0 or self.pause_max < self.pause_min:
            raise ValueError("Invalid pause configuration.")
        if self.work_duration < 0 or self.break_duration < 0:
            raise ValueError("Work and break durations cannot be negative.")
        if self.cursor_steps < 1 or self.cursor_step_delay < 0:
            raise ValueError("Invalid cursor movement configuration.")


class InteractionEngine:

    PRESETS = {
        "focused": InteractionProfile(
            name="focused",
            min_typing_delay=0.02,
            max_typing_delay=0.08,
            pause_probability=0.03,
            mistake_probability=0.005,
            work_duration=35,
            break_duration=2
        ),
        "natural": InteractionProfile(
            name="natural"
        ),
        "careful": InteractionProfile(
            name="careful",
            min_typing_delay=0.06,
            max_typing_delay=0.16,
            pause_probability=0.08,
            mistake_probability=0.02,
            work_duration=15,
            break_duration=5
        )
    }

    def __init__(
        self,
        profile=None,
        random_source=None,
        sleep=time.sleep,
        clock=time.monotonic,
        typing_callback=None,
        cursor_callback=None,
        progress_callback=None
    ):
        if isinstance(profile, str):
            if profile not in self.PRESETS:
                raise ValueError(
                    f"Unknown interaction profile: {profile}"
                )
            profile = self.PRESETS[profile]

        self.profile = profile or self.PRESETS["natural"]
        self.profile.validate()
        self.random = random_source or random
        self.sleep = sleep
        self.clock = clock
        self.typing_callback = typing_callback
        self.cursor_callback = cursor_callback
        self.progress_callback = progress_callback
        self.logs = []
        self._work_started = None

    def configure_profile(self, profile):
        if isinstance(profile, str):
            if profile not in self.PRESETS:
                raise ValueError(
                    f"Unknown interaction profile: {profile}"
                )
            profile = self.PRESETS[profile]

        profile.validate()
        self.profile = profile

    def type_text(self, text, self_check_callback=None):
        if not isinstance(text, str):
            raise ValueError("Text must be a string.")

        for index, character in enumerate(text):
            if (
                character.strip()
                and self.random.random() < self.profile.mistake_probability
            ):
                wrong_character = self._recoverable_mistake(character)
                self._emit_character(wrong_character)
                self.log(
                    "recoverable_typing_mistake",
                    {"character": wrong_character}
                )
                self._emit_character("\b")
                self.log("typing_mistake_corrected", {})

            self._emit_character(character)

            delay = self.random.uniform(
                self.profile.min_typing_delay,
                self.profile.max_typing_delay
            )
            self.sleep(delay)

            if (
                character in " ,.?!"
                and self.random.random() < self.profile.pause_probability
            ):
                pause = self.random.uniform(
                    self.profile.pause_min,
                    self.profile.pause_max
                )
                self.log("natural_pause", {"seconds": round(pause, 3)})
                self.sleep(pause)

            self._take_work_break_if_needed()

            if self.progress_callback is not None:
                self.progress_callback(
                    index + 1,
                    len(text)
                )

        if self_check_callback is not None:
            passed = bool(self_check_callback(text))
            self.log(
                "typing_self_check",
                {"passed": passed}
            )
            if not passed:
                raise RuntimeError("Typing self-check failed.")

        return text

    def move_cursor(self, start, end):
        if not isinstance(start, (tuple, list)) or len(start) != 2:
            raise ValueError("Start cursor position must be (x, y).")
        if not isinstance(end, (tuple, list)) or len(end) != 2:
            raise ValueError("End cursor position must be (x, y).")

        start_x, start_y = start
        end_x, end_y = end

        for index in range(1, self.profile.cursor_steps + 1):
            ratio = index / self.profile.cursor_steps
            eased = ratio * ratio * (3 - 2 * ratio)
            x = start_x + (end_x - start_x) * eased
            y = start_y + (end_y - start_y) * eased

            if self.cursor_callback is not None:
                self.cursor_callback(
                    round(x),
                    round(y)
                )

            self.sleep(self.profile.cursor_step_delay)

        self.log(
            "cursor_movement",
            {"start": list(start), "end": list(end)}
        )

    def log(self, action, details=None):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "details": details or {}
        }
        self.logs.append(entry)

    def get_logs(self):
        return tuple(self.logs)

    def clear_logs(self):
        self.logs.clear()

    def self_check(self, callback):
        if not callable(callback):
            raise ValueError("Self-check callback must be callable.")

        passed = bool(callback())
        self.log(
            "interaction_self_check",
            {"passed": passed}
        )
        if not passed:
            raise RuntimeError("Interaction self-check failed.")

        return passed

    def _emit_character(self, character):
        if self.typing_callback is not None:
            self.typing_callback(character)

    def _recoverable_mistake(self, character):
        replacements = {
            "a": "s", "e": "r", "i": "o", "o": "i",
            "n": "m", "t": "y", "1": "2"
        }
        wrong = replacements.get(character.lower(), "x")
        if character.isupper():
            return wrong.upper()
        return wrong

    def _take_work_break_if_needed(self):
        now = self.clock()

        if self._work_started is None:
            self._work_started = now
            return

        if (
            self.profile.work_duration > 0
            and now - self._work_started >= self.profile.work_duration
        ):
            self.log(
                "work_break",
                {"seconds": self.profile.break_duration}
            )
            self.sleep(self.profile.break_duration)
            self._work_started = now
