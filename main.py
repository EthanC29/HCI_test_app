#Pydroid run kivy

import csv
import math
import random
import time
import uuid
import sys

if sys.platform == "win32":
    import ctypes
    import ctypes.wintypes

from pathlib import Path
from datetime import datetime

from kivy.config import Config

MAX_WIDTH = 1920
MAX_HEIGHT = 1080

window_width = 800
window_height = 450

if sys.platform == "win32":

    user32 = ctypes.windll.user32

    # Use DPI-unaware coordinates for sizing
    try:
        user32.SetProcessDpiAwarenessContext(
            ctypes.c_void_p(-1)
        )
    except AttributeError:
        pass

    # Get usable screen dimensions
    rect = ctypes.wintypes.RECT()

    if user32.SystemParametersInfoW(
        0x0030, 0, ctypes.byref(rect), 0
    ):
        screen_width = rect.right - rect.left
        screen_height = rect.bottom - rect.top
    else:
        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)

    # Limit the window to 85% of the usable screen
    available_width = int(screen_width * 0.85)
    available_height = int(screen_height * 0.85)

    # Maintain 16:9 aspect ratio
    scale = min(
        1.0,
        available_width / MAX_WIDTH,
        available_height / MAX_HEIGHT
    )

    window_width = int(MAX_WIDTH * scale)
    window_height = int(MAX_HEIGHT * scale)

Config.set("graphics", "width", str(window_width))
Config.set("graphics", "height", str(window_height))
Config.set("graphics", "fullscreen", "0")
Config.set("graphics", "resizable", "0")
Config.set("graphics", "position", "auto")
Config.set("graphics", "borderless", "0")
Config.set("graphics", "show_cursor", "1")

if sys.platform == "win32":
    Config.set("input", "mouse", "mouse,disable_multitouch")

# ==========================================
# ANDROID CONFIGURATION (ADD THIS)
# ==========================================

from kivy.utils import platform

if platform == "android":
    Config.set("graphics", "fullscreen", "auto")

# ==========================================
# EXISTING KIVY IMPORTS
# ==========================================

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Rectangle
from kivy.uix.widget import Widget
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner


# ==========================================
# EXPERIMENT CONFIGURATION
# ==========================================

TARGET_SIZES_MM = [5, 7.5, 10, 15, 20, 25, 30]

NUMBER_OF_SETS = 5
TARGETS_PER_SET = 20
PRACTICE_TARGETS = 10
PRACTICE_SIZE_MM = 15

TARGET_COLOR = (0.1, 0.35, 0.85, 1)
BACKGROUND_COLOR = (255, 255, 255, 1)

CALIBRATION_LENGTH_MM = 50
CSV_FILENAME = "experiment_results.csv"


# ==========================================
# CSV CONFIGURATION
# ==========================================

CSV_FIELDS = [
    "experiment_id",
    "participant_id",
    "input_method",
    "device_type",
    "session_number",
    "experiment_datetime",
    "pixels_per_mm",
    "screen_width_px",
    "screen_height_px",
    "set_number",
    "target_number",
    "attempt_number",
    "target_diameter_mm",
    "target_diameter_px",
    "target_x_px",
    "target_y_px",
    "average_target_distance_mm",
    "selection_x_px",
    "selection_y_px",
    "appearance_timestamp",
    "selection_timestamp",
    "elapsed_time_ms",
    "successful_selection",
    "distance_from_center_mm",
    "miss_distance_mm",
    "task_completion_time_ms",
    "set_elapsed_time_ms",
    "set_completion_time_ms",
    "experiment_active_elapsed_ms",
    "experiment_completion_time_ms"
]


def timestamp():
    return datetime.now().astimezone().isoformat(
        timespec="milliseconds"
    )


# ==========================================
# EXPERIMENT PARAMETER SCREEN
# ==========================================

class ParameterScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        layout.add_widget(Label(
            text="Target Selection Experiment",
            font_size=26
        ))

        self.participant = TextInput(
            multiline=False,
            hint_text="Participant ID or initials"
        )

        self.input_method = Spinner(
            text="Mouse",
            values=("Mouse", "Stylus", "Finger")
        )

        self.device_type = Spinner(
            text="Desktop",
            values=("Desktop", "Tablet")
        )

        self.session = TextInput(
            text="1",
            multiline=False
        )

        self.calibration = TextInput(
            text="",
            multiline=False,
            input_filter="float",
            hint_text="Calibrate before starting"
        )

        self.datetime_label = Label(text=timestamp())
        self.status = Label(text="")

        fields = [
            ("Participant ID", self.participant),
            ("Input method", self.input_method),
            ("Device type", self.device_type),
            ("Session / trial number", self.session),
            ("Pixels per mm", self.calibration),
            ("Date and time", self.datetime_label)
        ]

        for name, field in fields:
            row = BoxLayout(spacing=10)
            row.add_widget(Label(text=name))
            row.add_widget(field)
            layout.add_widget(row)

        calibrate_button = Button(text="Calibrate Screen")
        calibrate_button.bind(
            on_release=self.open_calibration
        )

        layout.add_widget(calibrate_button)
        layout.add_widget(self.status)

        buttons = BoxLayout(spacing=10)

        test_button = Button(text="Test")
        start_button = Button(text="Start")

        test_button.bind(
            on_release=lambda *_: self.launch(True)
        )

        start_button.bind(
            on_release=lambda *_: self.launch(False)
        )

        buttons.add_widget(test_button)
        buttons.add_widget(start_button)

        layout.add_widget(buttons)
        self.add_widget(layout)

    def on_pre_enter(self, *args):
        self.datetime_label.text = timestamp()

    def open_calibration(self, *args):
        self.manager.current = "calibration"

    def launch(self, practice):

        if not self.participant.text.strip():
            self.status.text = "Enter a participant ID."
            return

        if not self.session.text.strip():
            self.status.text = "Enter a session number."
            return

        try:
            pixels_per_mm = float(self.calibration.text)

            if pixels_per_mm <= 0:
                raise ValueError

        except ValueError:
            self.status.text = "Calibrate the screen first."
            return

        if max(TARGET_SIZES_MM) * pixels_per_mm >= min(Window.size):
            self.status.text = "Calibration or target size is too large."
            return

        self.status.text = ""

        parameters = {
            "experiment_id": str(uuid.uuid4()),
            "participant_id": self.participant.text.strip(),
            "input_method": self.input_method.text,
            "device_type": self.device_type.text,
            "session_number": self.session.text.strip(),
            "experiment_datetime": timestamp(),
            "pixels_per_mm": pixels_per_mm
        }

        experiment = self.manager.get_screen("experiment")
        experiment.prepare(parameters, practice)

        self.manager.current = "experiment"


# ==========================================
# MANUAL SCREEN CALIBRATION
# ==========================================

class CalibrationBar(Widget):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.bar_width = 190

        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *args):
        self.canvas.clear()

        with self.canvas:
            Color(1, 1, 1, 1)

            Rectangle(
                pos=(
                    self.center_x - self.bar_width / 2,
                    self.center_y - 5
                ),
                size=(self.bar_width, 10)
            )

    def adjust(self, amount):
        self.bar_width = max(
            10,
            min(self.width - 20, self.bar_width + amount)
        )

        self.draw()


class CalibrationScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=15
        )

        layout.add_widget(Label(
            text=(
                "Use a physical ruler to adjust the white bar\n"
                "until it measures exactly 50 mm."
            ),
            font_size=20
        ))

        self.bar = CalibrationBar()
        layout.add_widget(self.bar)

        controls = BoxLayout(size_hint_y=0.25)

        for amount in [-10, -1, 1, 10]:
            button = Button(text=f"{amount:+d} px")

            button.bind(
                on_release=lambda _, a=amount:
                    self.bar.adjust(a)
            )

            controls.add_widget(button)

        layout.add_widget(controls)

        save_button = Button(
            text="Save Calibration",
            size_hint_y=0.25
        )

        save_button.bind(on_release=self.save)

        layout.add_widget(save_button)
        self.add_widget(layout)

    def save(self, *args):

        pixels_per_mm = (
            self.bar.bar_width / CALIBRATION_LENGTH_MM
        )

        parameters = self.manager.get_screen("parameters")

        parameters.calibration.text = str(
            round(pixels_per_mm, 6)
        )

        self.manager.current = "parameters"


# ==========================================
# EXPERIMENT SCREEN
# ==========================================

class ExperimentScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.active = False

    def prepare(self, parameters, practice):

        self.parameters = parameters
        self.practice = practice

        self.set_index = 0
        self.target_number = 0
        self.attempt_number = 0

        self.total_active_time = 0

        if practice:
            self.set_sizes = [PRACTICE_SIZE_MM]
            self.targets_per_set = PRACTICE_TARGETS

        else:
            self.set_sizes = random.sample(
                TARGET_SIZES_MM,
                NUMBER_OF_SETS
            )

            self.targets_per_set = TARGETS_PER_SET

    def on_enter(self, *args):
        self.start_set()

    def start_set(self):

        self.target_number = 0
        self.set_start_time = time.perf_counter()

        # Reset distance tracking for each set
        self.previous_target_x = None
        self.previous_target_y = None
        self.total_target_distance_mm = 0.0
        self.average_target_distance_mm = 0.0

        self.active = True
        self.show_target()

    def show_target(self):

        self.target_number += 1
        self.attempt_number = 0

        self.diameter_mm = self.set_sizes[self.set_index]

        self.diameter_px = (
            self.diameter_mm *
            self.parameters["pixels_per_mm"]
        )

        self.radius = self.diameter_px / 2

        # Keep the entire target within the screen.
        self.target_x = random.uniform(
            self.radius,
            self.width - self.radius
        )

        self.target_y = random.uniform(
            self.radius,
            self.height - self.radius
        )

        # Calculate distance from the previous target
        if self.previous_target_x is not None:

            distance_px = math.hypot(
                self.target_x - self.previous_target_x,
                self.target_y - self.previous_target_y
            )

            distance_mm = (
                distance_px / self.parameters["pixels_per_mm"]
            )

            self.total_target_distance_mm += distance_mm

            self.average_target_distance_mm = (
                self.total_target_distance_mm /
                (self.target_number - 1)
            )

        else:
            self.average_target_distance_mm = 0.0

        # Store current coordinates for the next target
        self.previous_target_x = self.target_x
        self.previous_target_y = self.target_y

        self.canvas.clear()

        with self.canvas:

            Color(*BACKGROUND_COLOR)

            Rectangle(
                pos=self.pos,
                size=self.size
            )

            Color(*TARGET_COLOR)

            Ellipse(
                pos=(
                    self.target_x - self.radius,
                    self.target_y - self.radius
                ),
                size=(
                    self.diameter_px,
                    self.diameter_px
                )
            )

        self.appearance_timestamp = timestamp()
        self.appearance_time = time.perf_counter()

    def on_touch_down(self, touch):

        if not self.active:
            return True

        if getattr(touch, "is_mouse_scrolling", False):
            return True

        selection_time = time.perf_counter()
        selection_timestamp = timestamp()

        self.attempt_number += 1

        x, y = touch.pos

        distance_px = math.hypot(
            x - self.target_x,
            y - self.target_y
        )

        distance_mm = (
            distance_px /
            self.parameters["pixels_per_mm"]
        )

        hit = distance_px <= self.radius

        elapsed_ms = (
            selection_time - self.appearance_time
        ) * 1000

        set_elapsed_ms = (
            selection_time - self.set_start_time
        ) * 1000

        set_finished = (
            hit and
            self.target_number == self.targets_per_set
        )

        experiment_finished = (
            set_finished and
            self.set_index == len(self.set_sizes) - 1
        )

        active_elapsed_ms = (
            self.total_active_time + set_elapsed_ms
        )

        if not self.practice:

            row = {
                **self.parameters,

                "screen_width_px": self.width,
                "screen_height_px": self.height,

                "set_number": self.set_index + 1,
                "target_number": self.target_number,
                "attempt_number": self.attempt_number,

                "target_diameter_mm": self.diameter_mm,
                "target_diameter_px": self.diameter_px,

                "target_x_px": round(self.target_x, 3),
                "target_y_px": round(self.target_y, 3),

                "average_target_distance_mm":
                    round(self.average_target_distance_mm, 3),

                "selection_x_px": round(x, 3),
                "selection_y_px": round(y, 3),

                "appearance_timestamp":
                    self.appearance_timestamp,

                "selection_timestamp":
                    selection_timestamp,

                "elapsed_time_ms":
                    round(elapsed_ms, 3),

                "successful_selection": int(hit),

                "distance_from_center_mm":
                    round(distance_mm, 3),

                "miss_distance_mm":
                    "" if hit else round(distance_mm, 3),

                "task_completion_time_ms":
                    round(elapsed_ms, 3) if hit else "",

                "set_elapsed_time_ms":
                    round(set_elapsed_ms, 3),

                "set_completion_time_ms":
                    round(set_elapsed_ms, 3)
                    if set_finished else "",

                "experiment_active_elapsed_ms":
                    round(active_elapsed_ms, 3),

                "experiment_completion_time_ms":
                    round(active_elapsed_ms, 3)
                    if experiment_finished else ""
            }

            App.get_running_app().save_attempt(row)

        # A missed selection does not advance the target.
        if not hit:
            return True

        # Immediately display the next target.
        if not set_finished:
            self.show_target()
            return True

        self.active = False
        self.total_active_time += set_elapsed_ms

        if experiment_finished:

            parameters = self.manager.get_screen(
                "parameters"
            )

            parameters.status.text = (
                "Practice completed."
                if self.practice
                else "Experiment completed. Results saved."
            )

            self.manager.current = "parameters"

        else:

            interim = self.manager.get_screen("interim")

            interim.message.text = (
                f"Set {self.set_index + 1} "
                f"of {len(self.set_sizes)} completed.\n\n"
                "Continue when you are ready."
            )

            self.set_index += 1
            self.manager.current = "interim"

        return True


# ==========================================
# INTERIM SCREEN
# ==========================================

class InterimScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=50,
            spacing=25
        )

        self.message = Label(font_size=25)

        continue_button = Button(
            text="Continue",
            size_hint_y=0.3
        )

        continue_button.bind(
            on_release=self.continue_experiment
        )

        layout.add_widget(self.message)
        layout.add_widget(continue_button)

        self.add_widget(layout)

    def continue_experiment(self, *args):
        self.manager.current = "experiment"


# ==========================================
# MAIN APPLICATION
# ==========================================

class TargetExperimentApp(App):

    def build(self):

        self.title = "Target Selection Experiment"

        if platform == "win" and Window is not None:
            Window.show_cursor = True

        if getattr(sys, "frozen", False):
            app_dir = Path(sys.executable).resolve().parent
        else:
            app_dir = Path(__file__).resolve().parent

        self.csv_path = app_dir / CSV_FILENAME

        manager = ScreenManager()

        # Disable screen transition animations.
        manager.transition.duration = 0

        manager.add_widget(
            ParameterScreen(name="parameters")
        )

        manager.add_widget(
            CalibrationScreen(name="calibration")
        )

        manager.add_widget(
            ExperimentScreen(name="experiment")
        )

        manager.add_widget(
            InterimScreen(name="interim")
        )

        print(f"CSV location: {self.csv_path}")

        return manager

    def save_attempt(self, row):

        self.csv_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        write_header = (
            not self.csv_path.exists() or
            self.csv_path.stat().st_size == 0
        )

        with open(
            self.csv_path,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=CSV_FIELDS
            )

            if write_header:
                writer.writeheader()

            writer.writerow(row)


if __name__ == "__main__":
    TargetExperimentApp().run()
