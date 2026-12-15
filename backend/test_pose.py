
import cv2
import time

from app.services.pose_detector import PoseDetector


def main():
    detector = PoseDetector()

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("ERROR: Could not access webcam")
        detector.close()
        return

    print("FORMFLOW Pose Detection Test")
    print("Press Q to quit")

    start_time = time.monotonic()
    previous_timestamp = -1

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print("Could not read camera frame")
                break

            timestamp_ms = int(
                (time.monotonic() - start_time) * 1000
            )

            timestamp_ms = max(
                timestamp_ms,
                previous_timestamp + 1
            )
            previous_timestamp = timestamp_ms

            result = detector.detect(frame, timestamp_ms)

            if result["pose_detected"]:
                print(
                    "Detected:",
                    len(result["landmarks"]),
                    "landmarks"
                )

                for landmark in result["landmarks"]:
                    x = int(landmark["x"] * frame.shape[1])
                    y = int(landmark["y"] * frame.shape[0])

                    cv2.circle(
                        frame,
                        (x, y),
                        4,
                        (0, 255, 0),
                        -1
                    )

                cv2.putText(
                    frame,
                    "POSE DETECTED",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 255, 0),
                    2
                )
            else:
                cv2.putText(
                    frame,
                    "NO PERSON DETECTED",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    2
                )

            cv2.imshow("FORMFLOW - Pose Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()
        detector.close()


if __name__ == "__main__":
    main()
