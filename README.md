# FORMFLOW — AI Fitness Coach

**An AI-powered fitness coaching application that analyzes exercise movements in real time, tracks repetitions, evaluates posture, and provides feedback to help users improve their workout form.**

\<p align="center">   \<img src="frontend/src/assets/hero.png" alt="FORMFLOW" width="700"/> \</p>

## Overview

FORMFLOW is an AI-powered fitness coaching application designed to make workout tracking and exercise form analysis more accessible. It uses computer vision and pose estimation to understand body movements through a webcam and analyze exercise performance in real time.

Unlike basic fitness trackers that focus primarily on counting repetitions, FORMFLOW also evaluates movement patterns, posture, range of motion, and exercise consistency.

The application currently supports Squats, Biceps Curls, and Forearm Planks through a React frontend and a Python-based FastAPI backend.

## Key Features

- **Real-Time Pose Detection:** Detects human body landmarks using MediaPipe.
- **Squat Analysis:** Tracks squat repetitions, movement phases, and exercise depth.
- **Personalized Squat Calibration:** Uses calibration to adapt squat depth thresholds to the user's range of motion.
- **Biceps Curl Tracking:** Analyzes left and right arm movements independently and counts repetitions.
- **Forearm Plank Analysis:** Measures hold duration, posture alignment, and stability.
- **Form Feedback:** Provides feedback based on detected movement and alignment.
- **Range of Motion Analysis:** Uses joint angles to evaluate exercise movements.
- **Live Camera Integration:** Streams camera frames from the React frontend to the backend.
- **CPU-Based Processing:** Designed to run locally without requiring a dedicated GPU.

## Supported Exercises

| Exercise      | Capabilities                                                       |
| ------------- | ------------------------------------------------------------------ |
| Squats        | Rep counting, movement phases, depth analysis, calibration         |
| Biceps Curls  | Independent left/right arm tracking, rep counting, range of motion |
| Forearm Plank | Hold duration, posture alignment, stability analysis               |

## Technology Stack

### Frontend

- React
- Vite
- JavaScript
- CSS
- WebSocket

### Backend

- Python
- FastAPI
- WebSockets
- Uvicorn

### Computer Vision & Pose Estimation

- MediaPipe
- OpenCV
- NumPy

### Testing

- Pytest

## System Architecture

FORMFLOW follows a client-server architecture in which the frontend handles camera input and visualization, while the backend performs pose detection and exercise analysis.

```text
              USER
                |
                v
       REACT FRONTEND
                |
                v
         CAMERA INPUT
                |
                v
        WEBSOCKET STREAM
                |
                v
        FASTAPI BACKEND
                |
                v
       MEDIAPIPE POSE
          DETECTION
                |
                v
       BODY LANDMARKS
                |
                v
       ANGLE CALCULATION
                |
                v
       EXERCISE ANALYZERS
                |
       +--------+---------+
       |        |         |
       v        v         v
     SQUAT    BICEPS    FOREARM
    ANALYSIS   CURL      PLANK
               ANALYSIS  ANALYSIS
       |        |         |
       +--------+---------+
                |
                v
       EXERCISE FEEDBACK
                |
                v
        REACT DASHBOARD
```

## How It Works

1. The user selects an exercise from the application.
2. The frontend captures live camera frames.
3. Frames are transmitted to the FastAPI backend through a WebSocket connection.
4. MediaPipe detects body landmarks.
5. The backend processes landmarks and calculates relevant joint angles.
6. The selected exercise analyzer evaluates movement patterns and exercise-specific conditions.
7. Analysis results and feedback are sent back to the frontend.
8. The dashboard displays exercise metrics and feedback in real time.

## Project Structure

```text
FORMFLOW/
│
├── backend/
│   ├── app/
│   │   ├── analysis/
│   │   │   ├── angle_calculator.py
│   │   │   ├── body_alignment.py
│   │   │   ├── landmark_processor.py
│   │   │   └── movement_analyzer.py
│   │   │
│   │   ├── api/
│   │   │   └── websocket/
│   │   │       └── pose_stream.py
│   │   │
│   │   ├── exercises/
│   │   │   ├── squat_analyzer.py
│   │   │   ├── squat_calibrator.py
│   │   │   ├── biceps_curl_analyzer.py
│   │   │   └── forearm_plank_analyzer.py
│   │   │
│   │   ├── services/
│   │   │   ├── pose_detector.py
│   │   │   ├── squat_service.py
│   │   │   ├── biceps_curl_service.py
│   │   │   ├── forearm_plank_service.py
│   │   │   └── exercise_manager.py
│   │   │
│   │   └── main.py
│   │
│   ├── models/
│   │   └── pose_landmarker_lite.task
│   │
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   │   ├── CameraPreview.jsx
│   │   │   └── CameraPreview.css
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── data/
├── docs/
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3.12
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Adhi-raaj/FORMFLOW-AI-Fitness-Coach.git
cd FORMFLOW-AI-Fitness-Coach
```

### 2. Set Up the Backend

Open a terminal in the project directory:

```powershell
cd backend
```

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

The backend will be available at:

`http://127.0.0.1:8000`

### 3. Set Up the Frontend

Open another terminal:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

The frontend will be available at:

`http://localhost:5173`

### 4. Start Using FORMFLOW

1. Start both the backend and frontend servers.
2. Open the frontend in your browser.
3. Allow camera access.
4. Select an exercise.
5. Position yourself so your body is visible to the camera.
6. Start exercising and observe the live analysis.

## Testing

The backend includes automated tests for core movement-analysis components and exercise services.

Run the tests from the backend directory:

```powershell
python -m pytest -v
```

The test suite covers areas including:

- Joint angle calculations
- Body alignment
- Movement analysis
- Squat analysis and calibration
- Biceps curl analysis
- Forearm plank analysis and stability

## Design Approach

FORMFLOW is designed around a modular architecture.

Each exercise has its own analyzer and service, allowing exercise-specific logic to be developed and tested independently.

The application separates:

- Pose detection
- Landmark processing
- Biomechanical calculations
- Exercise-specific analysis
- Feedback generation
- Frontend visualization

This makes it easier to introduce additional exercises without redesigning the entire system.

## Future Improvements

The project is being developed incrementally. Planned improvements include:

- Push-up detection and analysis.
- Additional exercise categories.
- Persistent workout history and progress reports.
- Improved exercise feedback and performance analytics.
- Unity-based 3D visualization and interactive workout experiences.
- Further improvements to the user interface and overall experience.

## Limitations

- Pose estimation accuracy depends on camera positioning, lighting, and body visibility.
- Exercise analysis relies on estimated body landmarks and geometric measurements.
- Different camera angles may affect joint-angle calculations.
- The application is intended for fitness assistance and educational purposes, not medical diagnosis or professional medical advice.

## Contributing

Contributions, suggestions, and feedback are welcome.

If you would like to contribute:

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your implementation.
5. Submit a pull request.

## License

This project is currently available for educational and portfolio purposes. A formal open-source license can be added separately.

---

**FORMFLOW — Train Smarter. Move Better.**
