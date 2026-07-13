import React, { useState, useEffect, useRef, useContext } from 'react';
import axios from 'axios';
import { AuthContext } from '../App';
import { 
  Play, Square, Camera, RefreshCw, AlertTriangle, 
  CheckCircle2, Flame, ShieldAlert, Cpu, Timer, Eye 
} from 'lucide-react';

function Dashboard({ setSystemAlarm, setAlarmInfo }) {
  const { role, user } = useContext(AuthContext);
  const [active, setActive] = useState(false);
  const [cameraConnected, setCameraConnected] = useState(false);
  const [cameraSource, setCameraSource] = useState('');
  const [frame, setFrame] = useState(null);
  const [fps, setFps] = useState(0.0);
  const [status, setStatus] = useState('Safe'); // 'Safe', 'Warning', 'Fall Detected'
  const [stats, setStats] = useState({
    total_falls: 0,
    todays_falls: 0,
    alerts_sent: 0,
    active_cameras: 0,
    system_uptime: '00h 00m 00s',
    detection_accuracy: '100%'
  });
  
  const [loading, setLoading] = useState(false);
  const [wsError, setWsError] = useState(false);
  
  // Alarm interval ref
  const sirenIntervalRef = useRef(null);

  // 1. Fetch current status & settings on load
  const fetchStatus = async () => {
    try {
      const response = await axios.get('http://localhost:8000/detection/status');
      setActive(response.data.active);
      setCameraConnected(response.data.camera_connected);
      setCameraSource(response.data.camera_source);
    } catch (e) {
      console.error("Error reading system status:", e);
    }
  };

  useEffect(() => {
    fetchStatus();
    
    // Cleanup siren on unmount
    return () => {
      if (sirenIntervalRef.current) {
        clearInterval(sirenIntervalRef.current);
      }
    };
  }, []);

  // 2. Play Web Audio Siren when status is "Fall Detected"
  const triggerBrowserSiren = () => {
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      
      const playTone = (freq, duration, type = 'sawtooth') => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, audioCtx.currentTime);
        
        // Rapid pitch sweep to sound like a warning siren
        osc.frequency.linearRampToValueAtTime(freq * 1.5, audioCtx.currentTime + duration * 0.5);
        osc.frequency.linearRampToValueAtTime(freq, audioCtx.currentTime + duration);
        
        gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration - 0.05);
        
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start();
        osc.stop(audioCtx.currentTime + duration);
      };

      // Play high and low alternating tones
      playTone(880, 0.4);
      setTimeout(() => playTone(660, 0.4), 400);
      
    } catch (err) {
      console.warn("AudioContext block by browser auto-play policy:", err);
    }
  };

  useEffect(() => {
    if (status === 'Fall Detected') {
      setSystemAlarm(true);
      // Start siren repeating every second
      if (!sirenIntervalRef.current) {
        triggerBrowserSiren();
        sirenIntervalRef.current = setInterval(triggerBrowserSiren, 1000);
      }
    } else {
      setSystemAlarm(false);
      if (sirenIntervalRef.current) {
        clearInterval(sirenIntervalRef.current);
        sirenIntervalRef.current = null;
      }
    }
  }, [status]);

  // 3. WebSockets Connection for Frame Stream (only when detection is active)
  useEffect(() => {
    if (!active) {
      setFrame(null);
      setFps(0);
      setStatus('Safe');
      return;
    }

    let ws = null;
    let keepAliveInterval = null;
    
    const connectStreamWS = () => {
      setWsError(false);
      ws = new WebSocket('ws://localhost:8000/detection/ws');
      
      ws.onopen = () => {
        logger_client("WS stream channel connected.");
        // Keepalive ping
        keepAliveInterval = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 10000);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.keepalive) return;
          
          if (data.frame) {
            setFrame(`data:image/jpeg;base64,${data.frame}`);
          }
          setFps(data.fps);
          setStatus(data.status);
        } catch (e) {
          console.error("Frame WS parsing error:", e);
        }
      };

      ws.onerror = (err) => {
        console.error("Stream WS error:", err);
        setWsError(true);
      };

      ws.onclose = () => {
        logger_client("WS stream closed. Reconnecting...");
        clearInterval(keepAliveInterval);
        // Retry
        if (active) {
          setTimeout(connectStreamWS, 2000);
        }
      };
    };

    connectStreamWS();

    return () => {
      clearInterval(keepAliveInterval);
      if (ws) {
        ws.onclose = null;
        ws.onerror = null;
        ws.onmessage = null;
        if (ws.readyState === WebSocket.OPEN) {
          ws.close();
        } else if (ws.readyState === WebSocket.CONNECTING) {
          ws.onopen = () => {
            try {
              ws.close();
            } catch (e) {}
          };
        }
      }
    };
  }, [active]);

  // 4. WebSockets Connection for Dashboard Telemetry (continuous)
  useEffect(() => {
    if (!user) return;
    let ws = new WebSocket(`ws://localhost:8000/dashboard/ws?username=${encodeURIComponent(user)}`);
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setStats(data);
        setCameraConnected(data.camera_status === 'Online');
      } catch (e) {
        console.error("Dashboard stats WS parsing error:", e);
      }
    };

    ws.onclose = () => {
      setTimeout(() => {
        // Reconnect logic inside secondary useEffect
      }, 5000);
    };

    return () => {
      if (ws) {
        ws.onclose = null;
        ws.onerror = null;
        ws.onmessage = null;
        if (ws.readyState === WebSocket.OPEN) {
          ws.close();
        } else if (ws.readyState === WebSocket.CONNECTING) {
          ws.onopen = () => {
            try {
              ws.close();
            } catch (e) {}
          };
        }
      }
    };
  }, [user]);

  // 5. System Control triggers
  const handleStartSystem = async () => {
    setLoading(true);
    try {
      const res = await axios.post('http://localhost:8000/detection/start');
      if (res.data.status === 'started' || res.data.status === 'running') {
        setActive(true);
        fetchStatus();
      }
    } catch (e) {
      alert("Failed to start detection system. Verify backend log connection.");
    } finally {
      setLoading(false);
    }
  };

  const handleStopSystem = async () => {
    setLoading(true);
    try {
      const res = await axios.post('http://localhost:8000/detection/stop');
      if (res.data.status === 'stopped') {
        setActive(false);
        fetchStatus();
      }
    } catch (e) {
      alert("Failed to stop detection system.");
    } finally {
      setLoading(false);
    }
  };

  const handleResetAlarm = () => {
    setStatus('Safe');
  };

  return (
    <div className="space-y-6">
      {/* Top Banner Control */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm gap-4">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight">System Control Panel</h2>
          <p className="text-sm text-slate-400 font-medium">
            Active Camera Source: <span className="text-hospital-500 font-bold">{cameraSource || 'Not Selected'}</span>
          </p>
        </div>
        <div className="flex gap-3">
          {role !== 'guest' ? (
            active ? (
              <button
                onClick={handleStopSystem}
                disabled={loading}
                className="px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white rounded-lg font-bold shadow-md hover:shadow-red-600/20 active:scale-95 transition-all flex items-center gap-2"
              >
                <Square size={16} />
                <span>Stop Detection</span>
              </button>
            ) : (
              <button
                onClick={handleStartSystem}
                disabled={loading}
                className="px-5 py-2.5 bg-hospital-500 hover:bg-hospital-600 text-white rounded-lg font-bold shadow-md hover:shadow-hospital-500/20 active:scale-95 transition-all flex items-center gap-2"
              >
                <Play size={16} />
                <span>Start Detection</span>
              </button>
            )
          ) : (
            <span className="text-xs font-bold text-slate-400 border border-slate-700 px-3 py-1.5 rounded bg-slate-800">
              Control restricted to Admin/Caretaker
            </span>
          )}
          {status === 'Fall Detected' && (
            <button
              onClick={handleResetAlarm}
              className="px-5 py-2.5 bg-green-600 hover:bg-green-700 text-white rounded-lg font-bold shadow-md hover:shadow-green-600/20 active:scale-95 transition-all flex items-center gap-2"
            >
              <CheckCircle2 size={16} />
              <span>Resolve / Mute Alarm</span>
            </button>
          )}
        </div>
      </div>

      {/* Main Stream & Quick Stats Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Stream Window */}
        <div className="lg:col-span-2 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm overflow-hidden flex flex-col h-[520px]">
          <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700/50 flex items-center justify-between bg-slate-50 dark:bg-slate-900/30">
            <h3 className="font-bold flex items-center gap-2">
              <Camera size={18} className="text-hospital-500" />
              <span>Real-Time Intelligent Video Feed</span>
            </h3>
            {active && (
              <div className="flex items-center gap-4 text-xs font-bold">
                <span className="text-slate-400 flex items-center gap-1">
                  <Cpu size={12} />
                  <span>FPS: {fps}</span>
                </span>
                <span className="text-slate-400 flex items-center gap-1">
                  <Eye size={12} />
                  <span>Source: {cameraConnected ? 'Online' : 'Offline'}</span>
                </span>
              </div>
            )}
          </div>
          
          <div className="flex-1 bg-slate-900 flex items-center justify-center relative group">
            {active ? (
              frame ? (
                <img 
                  src={frame} 
                  alt="Live Camera Feed Stream" 
                  className={`w-full h-full object-contain ${status === 'Fall Detected' ? 'alarm-active' : ''}`}
                />
              ) : (
                <div className="text-center text-slate-400 space-y-3">
                  <RefreshCw className="mx-auto animate-spin text-hospital-500" size={32} />
                  <p className="text-sm font-semibold">Connecting to live feed WebSocket stream...</p>
                </div>
              )
            ) : (
              <div className="text-center text-slate-400 space-y-2">
                <Square className="mx-auto text-slate-700" size={48} />
                <p className="text-sm font-bold">Detection System is Offline</p>
                <p className="text-xs text-slate-500 max-w-xs mx-auto">
                  Click 'Start Detection' above to connect camera streams and initialize custom YOLOv11s inference.
                </p>
              </div>
            )}

            {/* Status Overlays */}
            {active && (
              <div className="absolute top-4 left-4 z-10">
                <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-black uppercase tracking-wider text-white shadow-lg ${
                  status === 'Fall Detected'
                    ? 'bg-red-600 animate-pulse shadow-red-600/30'
                    : status === 'Warning'
                      ? 'bg-orange-500 shadow-orange-500/30'
                      : 'bg-green-600 shadow-green-600/30'
                }`}>
                  {status === 'Fall Detected' ? <ShieldAlert size={16} /> : <CheckCircle2 size={16} />}
                  <span>{status}</span>
                </span>
              </div>
            )}

            {wsError && (
              <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm z-20 flex flex-col items-center justify-center text-center p-4">
                <AlertTriangle size={48} className="text-orange-500 mb-3" />
                <p className="font-bold text-white">Stream Socket Connection Interrupted</p>
                <p className="text-xs text-slate-400 mt-1 max-w-xs">
                  Lost connection to uvicorn stream WebSocket. The backend may be offline or starting up.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Telemetry Status Cards */}
        <div className="space-y-6 flex flex-col justify-between">
          {/* Main Status Panel */}
          <div className={`p-6 rounded-xl border shadow-sm text-center flex flex-col items-center justify-center flex-1 min-h-[160px] transition-all ${
            status === 'Fall Detected'
              ? 'bg-red-50 dark:bg-red-950/20 border-red-200 dark:border-red-900 text-red-700 dark:text-red-400'
              : status === 'Warning'
                ? 'bg-orange-50 dark:bg-orange-950/20 border-orange-200 dark:border-orange-900 text-orange-700 dark:text-orange-400'
                : 'bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-900 text-green-700 dark:text-green-400'
          }`}>
            {status === 'Fall Detected' ? (
              <>
                <ShieldAlert size={56} className="mb-3 animate-bounce" />
                <h4 className="text-xl font-black uppercase tracking-wider">CRITICAL ALARM ACTIVE</h4>
                <p className="text-xs text-red-500 dark:text-red-300 mt-1 max-w-[220px]">
                  Emergency SMS, WhatsApp, and Emails dispatched. Beeps active. Check room location immediately!
                </p>
              </>
            ) : status === 'Warning' ? (
              <>
                <AlertTriangle size={56} className="mb-3 animate-pulse text-orange-500" />
                <h4 className="text-xl font-black uppercase tracking-wider">PERSON DOWN SUSPECT</h4>
                <p className="text-xs text-orange-500 dark:text-orange-300 mt-1 max-w-[220px]">
                  Countdown active. If subject stands up, alert cancels. Otherwise alert triggers.
                </p>
              </>
            ) : (
              <>
                <CheckCircle2 size={56} className="mb-3 text-green-500" />
                <h4 className="text-xl font-black uppercase tracking-wider">Environment Secure</h4>
                <p className="text-xs text-green-500 dark:text-green-300 mt-1">
                  Scanning for anomalies. Subject is safe.
                </p>
              </>
            )}
          </div>

          {/* Quick Metrics grid */}
          <div className="grid grid-cols-2 gap-4">
            
            {/* Today's Falls */}
            <div className="p-5 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Today's Falls</p>
              <h3 className="text-3xl font-black mt-2 text-slate-800 dark:text-white">{stats.todays_falls}</h3>
              <span className="text-[10px] text-red-500 font-bold mt-1 inline-block">Today's Incidents</span>
            </div>

            {/* Total Falls */}
            <div className="p-5 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Total Falls</p>
              <h3 className="text-3xl font-black mt-2 text-slate-800 dark:text-white">{stats.total_falls}</h3>
              <span className="text-[10px] text-slate-400 font-bold mt-1 inline-block">Historical Log</span>
            </div>

            {/* Alerts Dispatched */}
            <div className="p-5 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Alerts Sent</p>
              <h3 className="text-3xl font-black mt-2 text-slate-800 dark:text-white">{stats.alerts_sent}</h3>
              <span className="text-[10px] text-hospital-500 font-bold mt-1 inline-block">Email/SMS/WhatsApp</span>
            </div>

            {/* System Accuracy */}
            <div className="p-5 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Accuracy</p>
              <h3 className="text-3xl font-black mt-2 text-slate-800 dark:text-white">{stats.detection_accuracy}</h3>
              <span className="text-[10px] text-green-500 font-bold mt-1 inline-block">True Positives</span>
            </div>

          </div>

          {/* System Uptime Container */}
          <div className="p-4 bg-slate-50 dark:bg-slate-900/30 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-slate-200 dark:bg-slate-800 rounded-lg text-slate-500">
                <Timer size={18} />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Server Uptime</p>
                <p className="font-mono text-sm font-bold mt-0.5">{stats.system_uptime}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Active Feeds</p>
              <p className="text-sm font-bold text-slate-800 dark:text-white mt-0.5">{stats.active_cameras} / 1</p>
            </div>
          </div>

        </div>

      </div>
    </div>
  );
}

function logger_client(msg) {
  console.log(`[CareGuard WS Client] ${msg}`);
}

export default Dashboard;
