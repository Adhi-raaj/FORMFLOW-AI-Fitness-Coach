
import { useEffect, useRef, useState } from "react";
import "./CameraPreview.css";

const WS_URL =
  import.meta.env.VITE_WS_URL || "ws://127.0.0.1:8000/ws/pose";

const CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 7],
  [0, 4], [4, 5], [5, 6], [6, 8],
  [9, 10], [11, 12],
  [11, 13], [13, 15], [15, 17], [15, 19], [15, 21],
  [17, 19],
  [12, 14], [14, 16], [16, 18], [16, 20], [16, 22],
  [18, 20],
  [11, 23], [12, 24], [23, 24],
  [23, 25], [25, 27], [27, 29], [29, 31], [27, 31],
  [24, 26], [26, 28], [28, 30], [30, 32], [28, 32],
];

function CameraPreview() {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const captureCanvasRef = useRef(null);
  const streamRef = useRef(null);
  const socketRef = useRef(null);
  const animationRef = useRef(null);
  const lastFrameTimeRef = useRef(0);
  const frameInProgressRef = useRef(false);

  const [cameraActive, setCameraActive] = useState(false);
  const [poseDetected, setPoseDetected] = useState(false);
  const [landmarkCount, setLandmarkCount] = useState(0);
  const [error, setError] = useState("");
  const [connectionStatus, setConnectionStatus] = useState("Disconnected");
  const [selectedExercise, setSelectedExercise] = useState("squat");
  const [selectionMessage, setSelectionMessage] = useState("");

  const exercises = [
    { id: "squat", label: "Squats", description: "Lower-body strength", status: "implemented", icon: "◒" },
    { id: "biceps_curl", label: "Biceps Curls", description: "Upper-body strength", status: "implemented", icon: "↗" },
    { id: "forearm_plank", label: "Forearm Plank", description: "Core stability", status: "implemented", icon: "▰" },
  ];

  // Live squat-analysis and personalized calibration state
  const [squatAnalysis, setSquatAnalysis] = useState(null);
  const [calibrationStatus, setCalibrationStatus] = useState("not_started");
  const [calibrationProgress, setCalibrationProgress] = useState(0);
  const [calibrationResult, setCalibrationResult] = useState(null);
  const [latestRepSummary, setLatestRepSummary] = useState(null);
  const [repHistory, setRepHistory] = useState([]);
  const [persistentCoaching, setPersistentCoaching] = useState(null);
  const [plankSessionHistory, setPlankSessionHistory] = useState([]);
  const lastCoachingKeyRef = useRef("");

  const drawSkeleton = (landmarks) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;

    if (!canvas || !video) return;

    const width = video.videoWidth;
    const height = video.videoHeight;

    if (!width || !height) return;

    canvas.width = width;
    canvas.height = height;

    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, width, height);

    if (!landmarks || landmarks.length !== 33) return;

    ctx.strokeStyle = "#55E6A5";
    ctx.lineWidth = 3;

    CONNECTIONS.forEach(([start, end]) => {
      const a = landmarks[start];
      const b = landmarks[end];

      if (!a || !b) return;
      if (a.visibility < 0.5 || b.visibility < 0.5) return;

      ctx.beginPath();
      ctx.moveTo(a.x * width, a.y * height);
      ctx.lineTo(b.x * width, b.y * height);
      ctx.stroke();
    });

    landmarks.forEach((point) => {
      if (point.visibility < 0.5) return;

      ctx.beginPath();
      ctx.arc(
        point.x * width,
        point.y * height,
        5,
        0,
        Math.PI * 2
      );

      ctx.fillStyle = "#FFFFFF";
      ctx.fill();

      ctx.strokeStyle = "#28C987";
      ctx.lineWidth = 2;
      ctx.stroke();
    });
  };

  const startFrameStreaming = () => {
    const video = videoRef.current;
    const captureCanvas = captureCanvasRef.current;
    const socket = socketRef.current;

    if (!video || !captureCanvas || !socket) return;

    const context = captureCanvas.getContext("2d");

    const sendFrame = (timestamp) => {
      if (socket.readyState !== WebSocket.OPEN) return;

      if (
        timestamp - lastFrameTimeRef.current >= 100 &&
        !frameInProgressRef.current &&
        video.readyState >= 2
      ) {
        lastFrameTimeRef.current = timestamp;
        frameInProgressRef.current = true;

        captureCanvas.width = video.videoWidth;
        captureCanvas.height = video.videoHeight;

        context.drawImage(
          video,
          0,
          0,
          captureCanvas.width,
          captureCanvas.height
        );

        captureCanvas.toBlob(
          (blob) => {
            if (blob && socket.readyState === WebSocket.OPEN) {
              socket.send(blob);
            } else {
              frameInProgressRef.current = false;
            }
          },
          "image/jpeg",
          0.7
        );
      }

      animationRef.current = requestAnimationFrame(sendFrame);
    };

    animationRef.current = requestAnimationFrame(sendFrame);
  };

  const sendCommand = (action, extra = {}) => {
    const socket = socketRef.current;

    if (!socket || socket.readyState !== WebSocket.OPEN) {
      setError("Start the camera to send commands to the workout analyzer.");
      return;
    }

    socket.send(JSON.stringify({ action, ...extra }));
  };

  const selectExercise = (exercise) => {
    const selected = exercises.find((item) => item.id === exercise);
    if (!selected || selected.status !== "implemented") return;

    setSelectedExercise(exercise);
    setSelectionMessage(`${selected.label} selected.`);
    setError("");
    setSquatAnalysis(null);
    setLastPlankSession(null);
    setLatestRepSummary(null);
    setRepHistory([]);
    setPersistentCoaching(null);
    lastCoachingKeyRef.current = "";
    setCalibrationStatus("not_started");
    setCalibrationProgress(0);
    setCalibrationResult(null);

    if (cameraActive) {
      sendCommand("select_exercise", { exercise });
    }
  };

  const startCalibration = () => {
    setError("");
    setCalibrationStatus("calibrating");
    setCalibrationProgress(0);
    setCalibrationResult(null);
    sendCommand("start_calibration");
  };

  const cancelCalibration = () => {
    sendCommand("cancel_calibration");
    setCalibrationStatus("cancelled");
  };

  const startCamera = async () => {
    try {
      setError("");
      setPoseDetected(false);
      setLandmarkCount(0);
      setSquatAnalysis(null);
      setCalibrationStatus("not_started");
      setCalibrationProgress(0);
      setCalibrationResult(null);
      setLatestRepSummary(null);
      setRepHistory([]);
      setPersistentCoaching(null);
      lastCoachingKeyRef.current = "";

      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: "user",
          width: { ideal: 640 },
          height: { ideal: 480 },
        },
        audio: false,
      });

      streamRef.current = stream;
      videoRef.current.srcObject = stream;

      await videoRef.current.play();

      const socket = new WebSocket(WS_URL);
      socketRef.current = socket;

      setConnectionStatus("Connecting");

      socket.onopen = () => {
        setConnectionStatus("Connected");
        setCameraActive(true);
        socket.send(JSON.stringify({ action: "select_exercise", exercise: selectedExercise }));
        startFrameStreaming();
      };

      socket.onmessage = (event) => {
        // Control messages are separate from camera-frame responses.
        try {
          const result = JSON.parse(event.data);

          if (result.type === "control_response") {
            if (result.action === "select_exercise") {
              if (result.status === "selected") {
                setSelectedExercise(result.selected_exercise);
                setSelectionMessage(result.message ?? "Exercise selected.");
              } else {
                setError(result.message ?? "Could not select this exercise.");
              }
            } else if (result.action === "start_calibration") {
              setCalibrationStatus(result.status);
              setCalibrationProgress(result.completed_reps ?? 0);
              setCalibrationResult(null);
            } else if (result.action === "cancel_calibration") {
              setCalibrationStatus("cancelled");
            }

            if (result.status === "error") {
              setError(result.message ?? "Calibration command failed.");
            }

            return;
          }

          frameInProgressRef.current = false;

          setPoseDetected(Boolean(result.pose_detected));

          if (result.pose_detected) {
            setLandmarkCount(result.landmarks?.length ?? 0);
            drawSkeleton(result.landmarks);
          } else {
            setLandmarkCount(0);
            drawSkeleton([]);
          }

          const analysis = result.squat_analysis ?? null;

          // A completed plank is a one-frame backend event. Capture its
          // summary before the analyzer resets the live session counters.
          if (
            analysis?.exercise === "forearm_plank" &&
            analysis?.session_completed &&
            analysis?.session_summary
          ) {
            setPlankSessionHistory((previous) => {
              const completed = analysis.session_summary;
              const next = [completed, ...previous.filter(
                (session) => session.session_number !== completed.session_number
              )];
              return next.slice(0, 3);
            });
          }

          setSquatAnalysis(analysis);
          if (result.selected_exercise) setSelectedExercise(result.selected_exercise);

          // A completed repetition is an event: preserve its review until
          // another repetition is completed or a new session starts.
          if (analysis?.rep_completed && analysis?.rep_summary) {
            setLatestRepSummary(analysis.rep_summary);
            setRepHistory((previous) => [
              analysis.rep_summary,
              ...previous.filter(
                (item) => item.repetition !== analysis.rep_summary.repetition
              ),
            ].slice(0, 5));
          }

          // Keep meaningful coaching cues on screen. Neutral/live phase
          // messages must not replace advice the user still needs to read.
          const cue = analysis?.coaching;
          if (
            cue?.message &&
            ["guidance", "positive"].includes(cue.severity)
          ) {
            const cueKey = `${cue.severity}|${cue.title}|${cue.message}`;
            if (cueKey !== lastCoachingKeyRef.current) {
              lastCoachingKeyRef.current = cueKey;
              setPersistentCoaching(cue);
            }
          }

          // Calibration progress arrives with each analyzed camera frame.
          const calibration = analysis?.calibration;

          if (calibration) {
            setCalibrationStatus(calibration.status ?? "calibrating");
            setCalibrationProgress(calibration.completed_reps ?? 0);

            if (calibration.status === "completed" && calibration.calibration) {
              setCalibrationResult(calibration.calibration);
              setCalibrationProgress(
                calibration.completed_reps ?? calibration.calibration.samples_used ?? 3
              );
            }
          }
        } catch {
          frameInProgressRef.current = false;
          setError("Could not read pose detection response.");
        }
      };

      socket.onerror = () => {
        setError("WebSocket connection failed. Check the backend.");
        setConnectionStatus("Connection error");
      };

      socket.onclose = () => {
        setConnectionStatus("Disconnected");
        setCameraActive(false);
        frameInProgressRef.current = false;
      };

    } catch (err) {
      stopCamera();

      setError(
        err.name === "NotAllowedError"
          ? "Camera permission was denied."
          : "Unable to start camera or connect to pose detection."
      );
    }
  };

  const stopCamera = () => {
    cancelAnimationFrame(animationRef.current);

    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    const canvas = canvasRef.current;

    if (canvas) {
      const ctx = canvas.getContext("2d");
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }

    frameInProgressRef.current = false;

    setCameraActive(false);
    setPoseDetected(false);
    setLandmarkCount(0);
    setSquatAnalysis(null);
    setCalibrationStatus("not_started");
    setCalibrationProgress(0);
    setCalibrationResult(null);
    setConnectionStatus("Disconnected");
  };

  useEffect(() => {
    return () => {
      cancelAnimationFrame(animationRef.current);
      streamRef.current?.getTracks().forEach((track) => track.stop());
      socketRef.current?.close();
    };
  }, []);

  const phaseLabel = (phase) => {
    const labels = {
      standing: "Standing",
      descending: "Descending",
      bottom: "Bottom position",
      ascending: "Ascending",
      extended: "Arm extended",
      curling: "Curling",
      holding: "Holding",
      adjust_position: "Adjust position",
    };

    return labels[phase] ?? "Waiting";
  };

  const formatDuration = (seconds) => {
    if (seconds == null || !Number.isFinite(Number(seconds))) return "0:00";
    const total = Math.max(0, Math.floor(Number(seconds)));
    const minutes = Math.floor(total / 60);
    const remainder = total % 60;
    return `${minutes}:${String(remainder).padStart(2, "0")}`;
  };

  // Keep the completed session in the main dashboard after the live analyzer
  // resets. As soon as a new session becomes active, show its live values.
  const latestPlankSession = plankSessionHistory[0] ?? null;
  const plankDisplay = squatAnalysis?.session_active
    ? squatAnalysis
    : latestPlankSession ?? squatAnalysis;

  return (
    <section className="camera-section">
      <div className="exercise-selector-section">
        <div className="exercise-selector-heading">
          <div>
            <span className="squat-eyebrow">CHOOSE YOUR WORKOUT</span>
            <h2>Select an exercise</h2>
            <p>Choose an available movement to activate its live form analysis.</p>
          </div>
          <span className="exercise-count">3 exercises available</span>
        </div>
        <div className="exercise-selector-grid">
          {exercises.map((exercise) => {
            const isSelected = selectedExercise === exercise.id;
            const isAvailable = exercise.status === "implemented";
            return (
              <button
                type="button"
                key={exercise.id}
                className={`exercise-option ${isSelected ? "selected" : ""} ${!isAvailable ? "unavailable" : ""}`}
                onClick={() => selectExercise(exercise.id)}
                disabled={!isAvailable}
                aria-pressed={isSelected}
              >
                <span className="exercise-option-icon" aria-hidden="true">{exercise.icon}</span>
                <span className="exercise-option-copy">
                  <strong>{exercise.label}</strong>
                  <small>{exercise.description}</small>
                </span>
                <span className={`exercise-option-status ${isAvailable ? "available" : "planned"}`}>
                  {isSelected ? "Selected" : isAvailable ? "Available" : "Coming soon"}
                </span>
              </button>
            );
          })}
        </div>
        {selectionMessage && <p className="exercise-selection-message">{selectionMessage}</p>}
      </div>

      <div className="workout-layout">
        <div className="workout-camera-column">
          <div className="camera-header">
        <div>
          <h2>Live Pose Detection</h2>
          <p>Position your full body in front of the camera.</p>
        </div>

        <span className={poseDetected ? "status active" : "status"}>
          {poseDetected ? "Pose Detected" : "Waiting for Pose"}
        </span>
      </div>

      <div className="camera-container">
        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          className="camera-video"
        />

        <canvas
          ref={canvasRef}
          className="pose-canvas"
        />

        <canvas
          ref={captureCanvasRef}
          className="capture-canvas"
        />

        {!cameraActive && (
          <div className="camera-placeholder">
            <span>📷</span>
            <p>Start the camera to begin pose detection</p>
          </div>
        )}
      </div>

      <div className="pose-information">
        <div>
          <span>WebSocket</span>
          <strong>{connectionStatus}</strong>
        </div>

        <div>
          <span>Pose Status</span>
          <strong>{poseDetected ? "Detected" : "Not detected"}</strong>
        </div>

        <div>
          <span>Landmarks</span>
          <strong>{landmarkCount} / 33</strong>
        </div>
          </div>

          {error && <p className="camera-error">{error}</p>}

          <div className="camera-controls">
            {!cameraActive ? (
              <button onClick={startCamera}>Start Pose Detection</button>
            ) : (
              <button onClick={stopCamera} className="stop-button">Stop Camera</button>
            )}
          </div>
        </div>

        <div className="workout-side-column">
          <div className="squat-dashboard">
            <div className="squat-dashboard-header">
              <div>
                <span className="squat-eyebrow">EXERCISE TRACKING</span>
                <h3>
                  {selectedExercise === "squat"
                    ? "Squat Analysis"
                    : selectedExercise === "biceps_curl"
                      ? "Biceps Curl Analysis"
                      : "Forearm Plank Analysis"}
                </h3>
              </div>
              <span className="squat-live-indicator">{cameraActive ? "LIVE" : "OFFLINE"}</span>
            </div>

            {selectedExercise === "forearm_plank" ? (
              <div className="plank-stats-grid">
                <div className="plank-stat plank-primary-stat">
                  <span>Total valid hold</span>
                  <strong>{plankDisplay ? formatDuration(plankDisplay.hold_duration_seconds) : "—"}</strong>
                  <small>{squatAnalysis?.session_active ? "Current plank session" : "Latest completed session"}</small>
                </div>
                <div className="plank-stat">
                  <span>Longest uninterrupted hold</span>
                  <strong>{plankDisplay ? formatDuration(plankDisplay.best_hold_seconds) : "—"}</strong>
                  <small>Best continuous interval</small>
                </div>
                <div className="plank-stat">
                  <span>Form stability</span>
                  <strong>{plankDisplay?.stability_score != null ? `${Number(plankDisplay.stability_score).toFixed(0)}%` : "—"}</strong>
                  <small>Alignment quality + consistency</small>
                </div>
              </div>
            ) : (
              <div className="squat-stats">
                <div className="squat-stat rep-stat">
                  <span>Repetitions</span>
                  <strong>{squatAnalysis?.repetitions ?? 0}</strong>
                </div>
                <div className="squat-stat">
                  <span>Current Phase</span>
                  <strong>{squatAnalysis?.phase ? phaseLabel(squatAnalysis.phase) : "Waiting"}</strong>
                </div>
              </div>
            )}

            {selectedExercise === "squat" ? (
              <div className="squat-angle-grid">
                <div className="squat-angle-card">
                  <span>Left Knee</span>
                  <strong>{squatAnalysis?.knee_angles?.left != null ? `${squatAnalysis.knee_angles.left.toFixed(1)}°` : "--"}</strong>
                  <small>Confidence: {squatAnalysis?.knee_confidence?.left != null ? `${(squatAnalysis.knee_confidence.left * 100).toFixed(0)}%` : "--"}</small>
                </div>
                <div className="squat-angle-card">
                  <span>Right Knee</span>
                  <strong>{squatAnalysis?.knee_angles?.right != null ? `${squatAnalysis.knee_angles.right.toFixed(1)}°` : "--"}</strong>
                  <small>Confidence: {squatAnalysis?.knee_confidence?.right != null ? `${(squatAnalysis.knee_confidence.right * 100).toFixed(0)}%` : "--"}</small>
                </div>
              </div>
            ) : selectedExercise === "biceps_curl" ? (
              <div className="squat-angle-grid">
                <div className="squat-angle-card">
                  <span>Left Elbow</span>
                  <strong>{squatAnalysis?.elbow_angles?.left != null ? `${squatAnalysis.elbow_angles.left.toFixed(1)}°` : "--"}</strong>
                  <small>{squatAnalysis?.arm_repetitions?.left ?? 0} left-arm reps</small>
                </div>
                <div className="squat-angle-card">
                  <span>Right Elbow</span>
                  <strong>{squatAnalysis?.elbow_angles?.right != null ? `${squatAnalysis.elbow_angles.right.toFixed(1)}°` : "--"}</strong>
                  <small>{squatAnalysis?.arm_repetitions?.right ?? 0} right-arm reps</small>
                </div>
              </div>
            ) : (
              <div className="plank-alignment-grid">
                <div className="squat-angle-card">
                  <span>Hip angle</span>
                  <strong>{(plankDisplay?.hip_angle ?? latestPlankSession?.hip_angle) != null ? `${(plankDisplay?.hip_angle ?? latestPlankSession.hip_angle).toFixed(1)}°` : "--"}</strong>
                  <small>Target near a straight body line</small>
                </div>
                <div className="squat-angle-card">
                  <span>Hip angle deviation</span>
                  <strong>{(plankDisplay?.hip_angle_error ?? latestPlankSession?.hip_angle_error) != null ? `${(plankDisplay?.hip_angle_error ?? latestPlankSession.hip_angle_error).toFixed(1)}°` : "--"}</strong>
                  <small>Lower deviation indicates straighter alignment</small>
                </div>
                <div className="squat-angle-card">
                  <span>Body line angle</span>
                  <strong>{(plankDisplay?.body_line_angle ?? latestPlankSession?.body_line_angle) != null ? `${(plankDisplay?.body_line_angle ?? latestPlankSession.body_line_angle).toFixed(1)}°` : "--"}</strong>
                  <small>Relative to horizontal</small>
                </div>
                <div className="squat-angle-card">
                  <span>Hip deviation</span>
                  <strong>{(plankDisplay?.hip_deviation_ratio ?? latestPlankSession?.hip_deviation_ratio) != null ? `${((plankDisplay?.hip_deviation_ratio ?? latestPlankSession.hip_deviation_ratio) * 100).toFixed(1)}%` : "--"}</strong>
                  <small>Measured from shoulder-to-ankle line</small>
                </div>
              </div>
            )}

            {selectedExercise === "forearm_plank" && plankSessionHistory.length > 1 && (
              <div className="rep-history-card plank-history-card">
                <div className="rep-summary-heading">
                  <span className="form-coaching-eyebrow">PREVIOUS PLANK SESSIONS</span>
                  <strong>Last {plankSessionHistory.length - 1}</strong>
                </div>
                <div className="rep-history-list">
                  {plankSessionHistory.slice(1, 3).map((session) => (
                    <div className="rep-history-row plank-history-row" key={session.session_number}>
                      <strong>Session {session.session_number}</strong>
                      <span>Total: {formatDuration(session.hold_duration_seconds)}</span>
                      <span>Longest: {formatDuration(session.best_hold_seconds)}</span>
                      <span>Form stability: {session.stability_score != null ? `${Number(session.stability_score).toFixed(0)}%` : "—"}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="squat-feedback live-status-card">
              <span>LIVE EXERCISE STATUS</span>
              <p>{cameraActive ? (poseDetected ? (squatAnalysis?.message ?? `Current movement: ${phaseLabel(squatAnalysis?.phase)}`) : "Pose not detected — move back into the camera frame.") : "Start the camera to begin exercise analysis."}</p>
            </div>

            <div className={`form-coaching-card ${persistentCoaching?.severity ?? "info"}`}>
              <span className="form-coaching-eyebrow">FORMFLOW COACH · PERSISTENT FEEDBACK</span>
              <strong>{persistentCoaching?.title ?? "Ready when you are"}</strong>
              <p>{persistentCoaching?.message ?? "Start the camera to receive exercise-specific coaching. Useful feedback will stay here until a new coaching cue replaces it."}</p>
              {persistentCoaching?.confidence > 0 && <small>Measurement confidence: {(persistentCoaching.confidence * 100).toFixed(0)}%</small>}
            </div>

            {latestRepSummary && (
              <div className="rep-summary-card">
                <div className="rep-summary-heading">
                  <span className="form-coaching-eyebrow">LATEST REP REVIEW</span>
                  <strong>Rep {latestRepSummary.repetition}</strong>
                </div>
                <div className="rep-summary-grid">
                  <div><span>Range of motion</span><strong>{latestRepSummary.range_of_motion ?? "--"}°</strong></div>
                  <div><span>{selectedExercise === "squat" ? "Lowest knee angle" : "Lowest elbow angle"}</span><strong>{selectedExercise === "squat" ? (latestRepSummary.lowest_knee_angle ?? "--") : (latestRepSummary.lowest_elbow_angle ?? "--")}°</strong></div>
                  {selectedExercise === "squat" && <div><span>Avg. knee asymmetry</span><strong>{latestRepSummary.average_knee_angle_asymmetry == null ? "Unavailable" : `${latestRepSummary.average_knee_angle_asymmetry}°`}</strong></div>}
                  {selectedExercise === "squat" && <div><span>Min. confidence</span><strong>{latestRepSummary.minimum_measurement_confidence != null ? `${(latestRepSummary.minimum_measurement_confidence * 100).toFixed(0)}%` : "--"}</strong></div>}
                </div>
                <p>Measurements are descriptive indicators, not a medical or universal form score.</p>
              </div>
            )}

            {repHistory.length > 1 && (
              <div className="rep-history-card">
                <div className="rep-summary-heading"><span className="form-coaching-eyebrow">RECENT REP HISTORY</span><strong>Last {repHistory.length} reps</strong></div>
                <div className="rep-history-list">
                  {repHistory.map((rep) => (
                    <div className="rep-history-row" key={rep.repetition}>
                      <strong>Rep {rep.repetition}</strong>
                      <span>ROM: {rep.range_of_motion ?? "--"}°</span>
                      <span>Lowest: {selectedExercise === "squat" ? (rep.lowest_knee_angle ?? "--") : (rep.lowest_elbow_angle ?? "--")}°</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {squatAnalysis && !squatAnalysis.valid && (
              <p className="squat-warning">
                {selectedExercise === "squat"
                  ? "Measurements are currently unreliable. Adjust your position so your knees, hips and ankles are visible."
                  : selectedExercise === "biceps_curl"
                    ? "Arm measurements are currently unreliable. Keep both shoulders, elbows and wrists visible to the camera."
                    : "Plank hold is paused. Turn side-on and keep your shoulder, hip, knee and ankle visible while adjusting your alignment."}
              </p>
            )}
          </div>
        </div>
      </div>

      {selectedExercise === "squat" && (
      <div className="calibration-panel">
        <div className="calibration-header">
          <div>
            <span className="squat-eyebrow">PERSONALIZED SETUP</span>
            <h3>Squat Calibration</h3>
            <p>Let FORMFLOW learn your comfortable squat range.</p>
          </div>
          <span className={`calibration-badge ${calibrationStatus}`}>
            {calibrationStatus === "completed"
              ? "Calibrated"
              : calibrationStatus === "calibrating"
                ? "In progress"
                : calibrationStatus === "cancelled"
                  ? "Cancelled"
                  : "Not started"}
          </span>
        </div>

        <div className="calibration-progress-row">
          <strong>{calibrationProgress} / 3</strong>
          <span>completed repetitions</span>
        </div>

        <div
          className="calibration-progress-track"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={3}
          aria-valuenow={Math.min(calibrationProgress, 3)}
        >
          <div
            className="calibration-progress-fill"
            style={{ width: `${Math.min(calibrationProgress / 3, 1) * 100}%` }}
          />
        </div>

        <p className="calibration-instruction">
          {calibrationStatus === "completed"
            ? "Calibration complete. Your personalized threshold is ready."
            : calibrationStatus === "calibrating"
              ? "Stand upright first, then perform three comfortable squats. Do not force extra depth."
              : calibrationStatus === "cancelled"
                ? "Calibration was cancelled. You can start again whenever you're ready."
                : "Connect your camera, then start calibration. Remain visible and perform three comfortable squats."}
        </p>

        {calibrationResult && (
          <div className="calibration-result">
            <div>
              <span>Personalized threshold</span>
              <strong>{calibrationResult.bottom_threshold}°</strong>
            </div>
            <div>
              <span>Comfortable bottom angle</span>
              <strong>{calibrationResult.comfortable_bottom_angle}°</strong>
            </div>
            <div>
              <span>Measurement confidence</span>
              <strong>{(calibrationResult.average_confidence * 100).toFixed(0)}%</strong>
            </div>
          </div>
        )}

        <div className="calibration-actions">
          <button
            type="button"
            className="calibration-start-button"
            onClick={startCalibration}
            disabled={!cameraActive || calibrationStatus === "calibrating"}
          >
            {calibrationStatus === "completed" ? "Calibrate Again" : "Start Calibration"}
          </button>

          <button
            type="button"
            className="calibration-cancel-button"
            onClick={cancelCalibration}
            disabled={!cameraActive || calibrationStatus !== "calibrating"}
          >
            Cancel
          </button>
        </div>

        {!cameraActive && (
          <p className="calibration-hint">
            Start the camera before beginning calibration.
          </p>
        )}
      </div>
      )}

    </section>
  );
}

export default CameraPreview;
