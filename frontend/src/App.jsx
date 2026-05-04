import React, { useEffect, useMemo, useRef, useState } from "react";
import { Camera, CircleStop, Play, RefreshCw, Video } from "lucide-react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8000";
const STREAM_ID = "demo";

function App() {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const ingestSocket = useRef(null);
  const streamSocket = useRef(null);
  const timerRef = useRef(null);
  const sendNextFrameRef = useRef(false);
  const [cameraStream, setCameraStream] = useState(null);
  const [processedFrame, setProcessedFrame] = useState(null);
  const [lastRoi, setLastRoi] = useState(null);
  const [roiRows, setRoiRows] = useState([]);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");

  const isStreaming = status === "streaming";

  useEffect(() => {
    fetchRois();
    const roiTimer = window.setInterval(fetchRois, 2500);
    return () => window.clearInterval(roiTimer);
  }, []);

  useEffect(() => {
    return () => stop();
  }, []);

  const stats = useMemo(() => {
    const latest = roiRows[0];
    return {
      frames: processedFrame?.frame_index ?? 0,
      width: latest?.width ?? lastRoi?.width ?? "-",
      height: latest?.height ?? lastRoi?.height ?? "-",
    };
  }, [processedFrame, roiRows, lastRoi]);

  async function start() {
    setError("");
    setStatus("starting");
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: "user" },
        audio: false,
      });
      setCameraStream(media);
      videoRef.current.srcObject = media;
      await videoRef.current.play();
      openProcessedStream();
      openIngestStream();
      setStatus("streaming");
    } catch (err) {
      setStatus("idle");
      setError(err instanceof Error ? err.message : "Unable to start camera");
    }
  }

  function stop() {
    window.clearInterval(timerRef.current);
    sendNextFrameRef.current = false;
    ingestSocket.current?.close();
    streamSocket.current?.close();
    cameraStream?.getTracks().forEach((track) => track.stop());
    setCameraStream(null);
    setStatus("idle");
  }

  function openIngestStream() {
    const socket = new WebSocket(`${WS_BASE_URL}/ws/ingest/${STREAM_ID}`);
    ingestSocket.current = socket;
    socket.onopen = () => {
      sendNextFrameRef.current = true;
      sendFrame(socket);
    };
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "processed") {
        setLastRoi(message.roi);
        if (sendNextFrameRef.current) {
          timerRef.current = window.setTimeout(() => sendFrame(socket), 40);
        }
      }
      if (message.type === "error") {
        setError(message.detail);
      }
    };
    socket.onerror = () => setError("Ingest socket disconnected");
  }

  function openProcessedStream() {
    const socket = new WebSocket(`${WS_BASE_URL}/ws/streams/${STREAM_ID}`);
    streamSocket.current = socket;
    socket.onmessage = (event) => setProcessedFrame(JSON.parse(event.data));
    socket.onerror = () => setError("Processed stream disconnected");
  }

  function sendFrame(socket) {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || video.readyState < 2 || socket.readyState !== WebSocket.OPEN) {
      return;
    }

    canvas.width = 240;
    canvas.height = 180;
    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (blob && socket.readyState === WebSocket.OPEN) {
          socket.send(blob);
        }
      },
      "image/jpeg",
      0.58,
    );
  }

  async function fetchRois() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/streams/${STREAM_ID}/rois?limit=12`);
      if (response.ok) {
        setRoiRows(await response.json());
      }
    } catch {
      /* The live sockets surface connection failures more usefully for this UI. */
    }
  }

  return (
    <main className="shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">FastAPI / PostgreSQL / React</p>
          <h1>Face ROI Stream</h1>
        </div>
        <div className={`status ${isStreaming ? "online" : ""}`}>{status}</div>
      </section>

      <section className="workspace">
        <div className="feed">
          <div className="feedHeader">
            <div className="feedTitle">
              <Video size={18} />
              Processed feed
            </div>
            <div className="actions">
              <button className="iconButton" onClick={fetchRois} title="Refresh ROI rows">
                <RefreshCw size={18} />
              </button>
              {isStreaming ? (
                <button className="control stop" onClick={stop}>
                  <CircleStop size={18} />
                  Stop
                </button>
              ) : (
                <button className="control" onClick={start}>
                  <Play size={18} />
                  Start
                </button>
              )}
            </div>
          </div>

          <div className="videoStage">
            {processedFrame?.image ? (
              <img src={processedFrame.image} alt="Processed camera frame with ROI overlay" />
            ) : (
              <div className="placeholder">
                <Camera size={42} />
              </div>
            )}
          </div>
          {error ? <p className="error">{error}</p> : null}
        </div>

        <aside className="panel">
          <div className="metricGrid">
            <Metric label="Frames" value={stats.frames} />
            <Metric label="ROI W" value={stats.width} />
            <Metric label="ROI H" value={stats.height} />
          </div>

          <div className="tableWrap">
            <h2>ROI Records</h2>
            <table>
              <thead>
                <tr>
                  <th>Frame</th>
                  <th>X</th>
                  <th>Y</th>
                  <th>Size</th>
                </tr>
              </thead>
              <tbody>
                {roiRows.map((row) => (
                  <tr key={row.id}>
                    <td>{row.frame_index}</td>
                    <td>{row.x}</td>
                    <td>{row.y}</td>
                    <td>
                      {row.width}x{row.height}
                    </td>
                  </tr>
                ))}
                {roiRows.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="empty">
                      No ROI rows yet
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </aside>
      </section>

      <video ref={videoRef} className="hiddenVideo" muted playsInline />
      <canvas ref={canvasRef} className="hiddenCanvas" />
    </main>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
