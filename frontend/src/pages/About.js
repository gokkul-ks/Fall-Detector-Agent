import React from 'react';
import { 
  Info, Cpu, ArrowRight, Eye, ShieldAlert, 
  Settings, Server, MessageSquare, Terminal 
} from 'lucide-react';

function About() {
  const steps = [
    { title: 'Video Capture', desc: 'OpenCV streams frames asynchronously in a dedicated high-speed background thread.', icon: Eye },
    { title: 'AI Inference', desc: 'YOLOv11s model evaluates each frame to locate human subjects with confidence scores.', icon: Cpu },
    { title: 'Centroid Tracker', desc: 'Human boxes are mapped across frames to calculate fall speed, aspect ratio, and inactivity.', icon: Terminal },
    { title: 'Verification Countdown', desc: 'If a fall is suspected, a 3-5 second verification timer ticks. Stood up resets count.', icon: ShieldAlert },
    { title: 'Emergency Engine', desc: 'Timer expiration confirms fall. Main thread stays responsive while dispatcher alerts.', icon: Server },
    { title: 'Emergency Alerts', desc: 'Triggers Twilio WhatsApp/SMS, SMTP email (with screenshot), local alarms, and OS notifications.', icon: MessageSquare }
  ];

  const futureScopes = [
    { title: 'Voice Assistant Integration', desc: 'Adds microphones in rooms to listen for distress phrases ("Help me", "I fell") to trigger override alerts.' },
    { title: 'GPS Location Tracking', desc: 'Allows mobile wearables to report latitude/longitude coordinates on out-of-facility patient falls.' },
    { title: 'Wearable Sensor Integration', desc: 'Aggregates accelerometer and gyroscope data from smartwatches to combine fall heuristics.' },
    { title: 'Face Recognition & Nurse HUD', desc: 'Identifies which patient fell and projects name, medical history, and blood type on a Central Nurse HUD.' }
  ];

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Title */}
      <div>
        <h2 className="text-2xl font-extrabold tracking-tight">System Architecture & Technical Documentation</h2>
        <p className="text-sm text-slate-400 font-medium">Under the hood breakdown of CareGuard AI, multi-threaded pipelines, and engineering design.</p>
      </div>

      {/* Main Intro */}
      <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
        <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
          <Info size={18} className="text-hospital-500" />
          <span>Project Abstract</span>
        </h3>
        <p className="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">
          The <strong>CareGuard AI Fall Detection and Emergency Response System</strong> is a production-ready, hybrid edge intelligence application. By coupling real-time computer vision (YOLOv11s) with low-latency communication channels (WebSockets, Twilio, SMTP), the system guarantees immediate notifications when a patient falls. 
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">
          Designed specifically to prevent the fatal "long lie" (lying on the floor for hours), the system incorporates a <strong>3-5 second verification timer</strong>. This filters false alarms (e.g., squatting or sitting) by verifying post-fall inactivity before alarming caretakers.
        </p>
      </div>

      {/* Interactive System Flow Diagram */}
      <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
        <h3 className="font-bold border-b border-slate-100 dark:border-slate-700 pb-3">
          Intelligent Telemetry Pipeline Flow
        </h3>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {steps.map((step, idx) => {
            const Icon = step.icon;
            return (
              <div 
                key={step.title}
                className="p-4 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800 flex gap-4"
              >
                <div className="p-3 bg-hospital-500 text-white rounded-xl h-fit shrink-0">
                  <Icon size={18} />
                </div>
                <div>
                  <h4 className="font-bold text-sm text-slate-800 dark:text-white flex items-center gap-1.5">
                    <span className="text-xs text-hospital-400">0{idx + 1}.</span>
                    <span>{step.title}</span>
                  </h4>
                  <p className="text-xs text-slate-500 mt-1 leading-relaxed">{step.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Future Scopes */}
      <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
        <h3 className="font-bold border-b border-slate-100 dark:border-slate-700 pb-3">
          Future Scope & Extended API Roadmap
        </h3>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {futureScopes.map(scope => (
            <div key={scope.title} className="space-y-1">
              <h4 className="font-bold text-sm text-hospital-500">{scope.title}</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{scope.desc}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}

export default About;
