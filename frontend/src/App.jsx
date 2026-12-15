import CameraPreview from "./components/CameraPreview";
import "./App.css";

function App() {
  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="app-eyebrow">YOUR PERSONAL TRAINING SPACE</p>
          <h1>FORMFLOW</h1>
          <p className="app-subtitle">AI Fitness Coach</p>
        </div>
        <div className="app-header-status">
          <span className="app-status-dot" />
          Local workout session
        </div>
      </header>

      <CameraPreview />
    </main>
  );
}

export default App;
