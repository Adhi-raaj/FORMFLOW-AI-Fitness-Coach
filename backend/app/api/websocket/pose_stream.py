import json
import time

import cv2
import numpy as np

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.pose_detector import PoseDetector
from app.services.exercise_manager import ExerciseManager


router = APIRouter()


@router.websocket("/ws/pose")
async def pose_stream(websocket: WebSocket):
    await websocket.accept()

    detector = None
    exercise_manager = None

    start_time = time.monotonic()
    previous_timestamp = -1

    try:
        detector = PoseDetector()
        exercise_manager = ExerciseManager()

        while True:
            message = await websocket.receive()

            if message["type"] == "websocket.disconnect":
                break

            # Handle commands from React.
            if message.get("text") is not None:
                try:
                    command = json.loads(message["text"])
                    action = command.get("action")

                    if action == "start_calibration":
                        result = exercise_manager.start_calibration()

                    elif action == "cancel_calibration":
                        result = exercise_manager.cancel_calibration()

                    elif action == "select_exercise":
                        result = exercise_manager.select_exercise(
                            command.get("exercise")
                        )

                    elif action == "reset":
                        exercise_manager.reset()
                        result = {
                            "status": "reset",
                            "message": "Exercise session reset.",
                            "selected_exercise": exercise_manager.selected_exercise,
                        }

                    else:
                        result = {
                            "status": "error",
                            "message": "Unknown command.",
                        }

                    await websocket.send_json({
                        "type": "control_response",
                        "action": action,
                        **result,
                    })

                except (json.JSONDecodeError, TypeError):
                    await websocket.send_json({
                        "type": "control_response",
                        "status": "error",
                        "message": "Invalid command.",
                    })

                continue

            # Handle binary webcam frames.
            frame_bytes = message.get("bytes")

            if frame_bytes is None:
                continue

            image_array = np.frombuffer(frame_bytes, dtype=np.uint8)
            frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

            if frame is None:
                await websocket.send_json({
                    "pose_detected": False,
                    "landmarks": [],
                    "error": "Invalid image frame",
                })
                continue

            height, width = frame.shape[:2]

            timestamp_ms = int((time.monotonic() - start_time) * 1000)
            timestamp_ms = max(timestamp_ms, previous_timestamp + 1)
            previous_timestamp = timestamp_ms

            pose_result = detector.detect(frame, timestamp_ms)

            exercise_result = exercise_manager.process_pose(
                pose_result,
                image_width=width,
                image_height=height,
                timestamp=timestamp_ms / 1000.0,
            )

            response = dict(pose_result)
            # Keep the existing response key so the current React component
            # and squat dashboard continue working unchanged.
            response["squat_analysis"] = exercise_result
            response["selected_exercise"] = exercise_manager.selected_exercise

            await websocket.send_json(response)

    except WebSocketDisconnect:
        print("Pose WebSocket disconnected")

    except Exception as error:
        print(f"Pose processing error: {error}")
        try:
            await websocket.close(code=1011)
        except Exception:
            pass

    finally:
        if detector is not None:
            detector.close()

        print("Exercise analysis session ended")
