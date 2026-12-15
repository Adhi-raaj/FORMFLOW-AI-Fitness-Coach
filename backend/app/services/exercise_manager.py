"""Central dispatcher for exercise-specific analysis."""
from app.services.squat_service import SquatService
from app.services.biceps_curl_service import BicepsCurlService
from app.services.forearm_plank_service import ForearmPlankService

class ExerciseManager:
    EXERCISES = {
        "squat": {"label": "Squats", "status": "implemented"},
        "biceps_curl": {"label": "Biceps Curls", "status": "implemented"},
        "forearm_plank": {"label": "Forearm Plank", "status": "implemented"},
    }

    def __init__(self):
        self.selected_exercise = "squat"
        self._analyzers = {
            "squat": SquatService(),
            "biceps_curl": BicepsCurlService(),
            "forearm_plank": ForearmPlankService(),
        }

    @property
    def active_analyzer(self):
        return self._analyzers[self.selected_exercise]

    def select_exercise(self, exercise):
        exercise = str(exercise or "").strip().lower()
        if exercise not in self.EXERCISES:
            return {"status": "error",
                    "message": f"Unknown exercise: {exercise or 'empty selection'}.",
                    "selected_exercise": self.selected_exercise}
        if exercise != self.selected_exercise:
            self.selected_exercise = exercise
            self.active_analyzer.reset()
        return {"status": "selected",
                "message": f"{self.EXERCISES[exercise]['label']} selected.",
                "selected_exercise": self.selected_exercise,
                "available_exercises": self.exercise_catalog()}

    @classmethod
    def exercise_catalog(cls):
        return [{"id": key, "label": value["label"], "status": value["status"]}
                for key, value in cls.EXERCISES.items()]

    def start_calibration(self):
        if self.selected_exercise == "squat":
            return self.active_analyzer.start_calibration()
        return {"status": "unavailable",
                "message": "Calibration is not available for this exercise yet."}

    def cancel_calibration(self):
        if self.selected_exercise == "squat":
            return self.active_analyzer.cancel_calibration()
        return {"status": "unavailable",
                "message": "Calibration is not available for this exercise yet."}

    def reset(self):
        self.active_analyzer.reset()

    def process_pose(self, pose_result, image_width, image_height, timestamp=None):
        return self.active_analyzer.process_pose(
            pose_result, image_width=image_width,
            image_height=image_height, timestamp=timestamp)
