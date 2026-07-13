import React, { useState, useEffect, useContext } from 'react';
import axios from 'axios';
import { ThemeContext } from '../App';
import { Settings, Save, AlertCircle, RefreshCw, Smartphone, Mail, Sliders, PlayCircle } from 'lucide-react';

function SettingsPage() {
  const { theme, toggleTheme } = useContext(ThemeContext);
  
  // Settings states
  const [conf, setConf] = useState(0.5);
  const [volume, setVolume] = useState(80);
  const [delay, setDelay] = useState(4);
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [whatsapp, setWhatsapp] = useState('');
  const [cameraSource, setCameraSource] = useState('0');
  const [customSource, setCustomSource] = useState('');
  const [inactivity, setInactivity] = useState(10.0);
  const [detectionMode, setDetectionMode] = useState('motion');
  const [mirrorMode, setMirrorMode] = useState('false');

  // Status/Loading states
  const [loading, setLoading] = useState(false);
  const [reloadingModel, setReloadingModel] = useState(false);
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  // Pre-configured video options for ease of testing
  const videoOptions = [
    { label: 'Laptop Webcam (Index 0)', value: '0' },
    { label: 'Sample Video 1 (Normal Room Fall)', value: 'data set/video (1)_ilovemp4.mp4' },
    { label: 'Sample Video 2 (Coffee Room Fall)', value: 'data set/video (9)_ilovemp4.mp4' },
    { label: 'Sample Video 3 (Lecture Room Fall)', value: 'data set/video (46).mp4' },
    { label: 'Custom Input Source...', value: 'custom' }
  ];

  // Fetch settings from API
  const fetchSettings = async () => {
    try {
      const response = await axios.get('http://localhost:8000/settings');
      const data = response.data;
      setConf(parseFloat(data.confidence_threshold || '0.5'));
      setVolume(parseInt(data.alarm_volume || '80'));
      setDelay(parseInt(data.alert_delay || '4'));
      setEmail(data.emergency_email || '');
      setPhone(data.emergency_phone || '');
      setWhatsapp(data.emergency_whatsapp || '');
      
      const source = data.camera_source || '0';
      // If it's a sample video option or webcam, select it. Otherwise set custom.
      const isPreconfigured = videoOptions.some(opt => opt.value === source);
      if (isPreconfigured) {
        setCameraSource(source);
        setCustomSource('');
      } else {
        setCameraSource('custom');
        setCustomSource(source);
      }
      
      setInactivity(parseFloat(data.inactivity_threshold || '10.0'));
      setDetectionMode(data.detection_mode || 'motion');
      setMirrorMode(data.mirror_mode || 'false');
    } catch (e) {
      console.error("Failed to load settings:", e);
      setError("Failed to fetch server settings.");
    }
  };

  useEffect(() => {
    fetchSettings();
  }, []);

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMsg('');
    setError('');

    const source = cameraSource === 'custom' ? customSource : cameraSource;

    try {
      await axios.post('http://localhost:8000/settings', {
        confidence_threshold: conf.toFixed(2),
        alarm_volume: volume.toString(),
        alert_delay: delay.toString(),
        emergency_email: email,
        emergency_phone: phone,
        emergency_whatsapp: whatsapp,
        camera_source: source,
        theme_mode: theme,
        inactivity_threshold: inactivity.toFixed(1),
        detection_mode: detectionMode,
        mirror_mode: mirrorMode
      });
      setMsg("Settings successfully updated and applied in real time.");
    } catch (err) {
      setError("Failed to save settings. Make sure backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const handleReloadModel = async () => {
    setReloadingModel(true);
    setMsg('');
    setError('');
    
    const source = cameraSource === 'custom' ? customSource : cameraSource;

    try {
      await axios.post('http://localhost:8000/settings', {
        confidence_threshold: conf.toFixed(2),
        alarm_volume: volume.toString(),
        alert_delay: delay.toString(),
        emergency_email: email,
        emergency_phone: phone,
        emergency_whatsapp: whatsapp,
        camera_source: source,
        theme_mode: theme,
        inactivity_threshold: inactivity.toFixed(1),
        detection_mode: detectionMode,
        mirror_mode: mirrorMode,
        reload_model: true // Send reload flag to backend
      });
      setMsg("YOLO Model weights reloaded from weights/best.pt successfully.");
    } catch (err) {
      setError("Failed to reload model weights. Verify best.pt is present.");
    } finally {
      setReloadingModel(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Title */}
      <div>
        <h2 className="text-2xl font-extrabold tracking-tight">System Configuration Settings</h2>
        <p className="text-sm text-slate-400 font-medium">Fine-tune detection sensitivity, change emergency alert contacts, and manage camera feeds.</p>
      </div>

      {msg && (
        <div className="p-3 bg-green-50 border border-green-200 rounded-lg text-green-700 text-sm font-semibold flex items-center gap-2 dark:bg-green-950/20 dark:border-green-900 dark:text-green-400">
          <Save size={16} />
          <span>{msg}</span>
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm font-semibold flex items-center gap-2 dark:bg-red-950/20 dark:border-red-900 dark:text-red-400">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSaveSettings} className="space-y-6">
        
        {/* Detection Parameters Card */}
        <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
          <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <Sliders size={18} className="text-hospital-500" />
            <span>Detection Sensitivity Parameters</span>
          </h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Confidence */}
            <div>
              <div className="flex justify-between text-sm font-bold mb-1">
                <span className="text-slate-500">Confidence Threshold</span>
                <span className="text-hospital-500">{(conf * 100).toFixed(0)}%</span>
              </div>
              <input 
                type="range"
                min="0.10"
                max="0.95"
                step="0.05"
                value={conf}
                onChange={(e) => setConf(parseFloat(e.target.value))}
                className="w-full h-2 bg-slate-100 rounded-lg appearance-none cursor-pointer dark:bg-slate-700 accent-hospital-500"
              />
              <p className="text-[10px] text-slate-400 mt-1">Lower values are more sensitive but can generate false detections. Recommened 50%.</p>
            </div>

            {/* Delay */}
            <div>
              <label className="block text-sm font-bold text-slate-500 mb-1">Verification Countdown Delay</label>
              <select
                value={delay}
                onChange={(e) => setDelay(parseInt(e.target.value))}
                className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
              >
                <option value="3">3 Seconds</option>
                <option value="4">4 Seconds</option>
                <option value="5">5 Seconds</option>
              </select>
              <p className="text-[10px] text-slate-400 mt-1">Countdown wait period to confirm falls. Resets if they stand up in this time.</p>
            </div>

            {/* Audio Alarm */}
            <div>
              <div className="flex justify-between text-sm font-bold mb-1">
                <span className="text-slate-500">Local Siren Volume</span>
                <span className="text-hospital-500">{volume}%</span>
              </div>
              <input 
                type="range"
                min="0"
                max="100"
                step="10"
                value={volume}
                onChange={(e) => setVolume(parseInt(e.target.value))}
                className="w-full h-2 bg-slate-100 rounded-lg appearance-none cursor-pointer dark:bg-slate-700 accent-hospital-500"
              />
              <p className="text-[10px] text-slate-400 mt-1">Volume scale for the hardware speaker beep and UI sirens (0 to mute).</p>
            </div>

            {/* Detection Engine Mode */}
            <div>
              <label className="block text-sm font-bold text-slate-500 mb-1">Detection Engine Mode</label>
              <select
                value={detectionMode}
                onChange={(e) => setDetectionMode(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
              >
                <option value="motion">Motion-based (Fast, Low CPU)</option>
                <option value="yolo">AI YOLOv11 (Accurate, High CPU)</option>
              </select>
              <p className="text-[10px] text-slate-400 mt-1">Motion mode runs instantly on any CPU. YOLO mode uses deep learning scanning.</p>
            </div>

            {/* Camera View Mode */}
            <div>
              <label className="block text-sm font-bold text-slate-500 mb-1">Camera View Mode</label>
              <select
                value={mirrorMode}
                onChange={(e) => setMirrorMode(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
              >
                <option value="false">Real View (Unmirrored)</option>
                <option value="true">Mirror View (Horizontally Flipped)</option>
              </select>
              <p className="text-[10px] text-slate-400 mt-1">Choose between real environment view or flipped mirror view.</p>
            </div>

            {/* Reload Weights Helper */}
            <div className="flex flex-col justify-end">
              <button
                type="button"
                onClick={handleReloadModel}
                disabled={reloadingModel}
                className="w-full py-2 bg-slate-100 hover:bg-slate-200 dark:bg-slate-700 dark:hover:bg-slate-600 rounded-lg text-xs font-bold text-slate-700 dark:text-slate-300 transition-colors flex items-center justify-center gap-2 border border-slate-200 dark:border-slate-600"
              >
                <RefreshCw size={14} className={reloadingModel ? 'animate-spin' : ''} />
                <span>Reload Custom Model (best.pt)</span>
              </button>
              <p className="text-[10px] text-slate-400 mt-1 text-center">Click after copying weights to weights/best.pt folder.</p>
            </div>
          </div>
        </div>

        {/* Contacts Card */}
        <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
          <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <Smartphone size={18} className="text-hospital-500" />
            <span>Emergency Notification Contacts</span>
          </h3>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Phone (SMS) */}
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Caretaker Mobile (SMS)</label>
              <div className="relative">
                <input
                  type="text"
                  placeholder="+1234567890"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
                />
                <Smartphone size={14} className="absolute left-3.5 top-3.5 text-slate-400" />
              </div>
            </div>

            {/* WhatsApp */}
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">WhatsApp Number</label>
              <div className="relative">
                <input
                  type="text"
                  placeholder="+1234567890"
                  value={whatsapp}
                  onChange={(e) => setWhatsapp(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
                />
                <Smartphone size={14} className="absolute left-3.5 top-3.5 text-slate-400" />
              </div>
            </div>

            {/* Email */}
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Caretaker Email Address</label>
              <div className="relative">
                <input
                  type="email"
                  placeholder="caretaker@gmail.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
                />
                <Mail size={14} className="absolute left-3.5 top-3.5 text-slate-400" />
              </div>
            </div>
          </div>
        </div>

        {/* Camera Source Selector Card */}
        <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
          <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
            <PlayCircle size={18} className="text-hospital-500" />
            <span>Active Camera Feed Source</span>
          </h3>
          
          <div className="grid grid-cols-1 gap-4">
            <div>
              <label className="block text-sm font-bold text-slate-500 mb-1">Select Feed Input</label>
              <select
                value={cameraSource}
                onChange={(e) => setCameraSource(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
              >
                {videoOptions.map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            {cameraSource === 'custom' && (
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Enter Custom Source Link / Path</label>
                <input
                  type="text"
                  placeholder="e.g. rtsp://admin:pass@192.168.1.100:554/stream1, or video file path, or USB camera index"
                  value={customSource}
                  onChange={(e) => setCustomSource(e.target.value)}
                  className="w-full px-4 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500"
                />
                <p className="text-[10px] text-slate-400 mt-1">
                  Supports: RTSP URLs, absolute/relative local MP4 video file paths, or USB camera index values (integer like 1, 2).
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Buttons */}
        <div className="flex gap-4">
          <button
            type="submit"
            disabled={loading}
            className="flex-1 py-3 bg-hospital-500 hover:bg-hospital-600 text-white font-bold rounded-lg shadow-lg hover:shadow-hospital-500/20 active:scale-[0.99] transition-all flex items-center justify-center gap-2"
          >
            {loading ? (
              <span className="h-5 w-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <>
                <Save size={18} />
                <span>Save and Apply Settings</span>
              </>
            )}
          </button>
        </div>

      </form>
    </div>
  );
}

export default SettingsPage;
