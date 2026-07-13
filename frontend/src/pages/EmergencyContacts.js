import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Users, Smartphone, Mail, ShieldAlert, HeartPulse, 
  MapPin, Bell, UserCheck, RefreshCw, Clock 
} from 'lucide-react';

function EmergencyContacts() {
  const [contacts, setContacts] = useState({
    email: '',
    phone: '',
    whatsapp: ''
  });
  const [recentIncidents, setRecentIncidents] = useState([]);
  const [notificationLogs, setNotificationLogs] = useState('');
  const [loading, setLoading] = useState(false);

  // Fetch settings & logs
  const fetchData = async () => {
    setLoading(true);
    try {
      // 1. Get settings
      const settingsRes = await axios.get('http://localhost:8000/settings');
      setContacts({
        email: settingsRes.data.emergency_email || 'Not configured',
        phone: settingsRes.data.emergency_phone || 'Not configured',
        whatsapp: settingsRes.data.emergency_whatsapp || 'Not configured'
      });

      // 2. Get incidents
      const incidentsRes = await axios.get('http://localhost:8000/incidents');
      setRecentIncidents(incidentsRes.data.slice(0, 3)); // Display last 3

      // 3. Get notification logs
      const alertsRes = await axios.get('http://localhost:8000/alerts');
      setNotificationLogs(alertsRes.data.logs || 'No logs registered.');

    } catch (e) {
      console.error("Failed to load contacts telemetry:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight">Caretaker Control & Emergency contacts</h2>
          <p className="text-sm text-slate-400 font-medium">Monitor patient status, view notification history, and coordinate response contacts.</p>
        </div>
        <button 
          onClick={fetchData}
          className="p-2 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg text-slate-500 transition-colors"
        >
          <RefreshCw size={18} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Column: Patient Status */}
        <div className="space-y-6 lg:col-span-1">
          <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
            <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
              <HeartPulse size={18} className="text-hospital-500" />
              <span>Patient Telemetry Overview</span>
            </h3>
            
            <div className="space-y-4 text-sm font-bold">
              <div className="flex justify-between p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400">Current Status</span>
                <span className="text-green-600 dark:text-green-400 uppercase">SAFE / STABLE</span>
              </div>
              <div className="flex justify-between p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400">Last Seen Active</span>
                <span className="text-slate-700 dark:text-slate-200 font-mono text-xs">
                  {recentIncidents.length > 0 ? new Date(recentIncidents[0].timestamp).toLocaleString() : 'Just now'}
                </span>
              </div>
              <div className="flex justify-between p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400">Estimated Activity</span>
                <span className="text-slate-700 dark:text-slate-200">Sedentary</span>
              </div>
              <div className="flex justify-between p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400">Assigned Ward</span>
                <span className="text-hospital-500 flex items-center gap-1">
                  <MapPin size={12} />
                  <span>Geriatric Ward A, Bed 4</span>
                </span>
              </div>
            </div>
          </div>

          {/* Quick Active Contacts */}
          <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
            <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
              <UserCheck size={18} className="text-hospital-500" />
              <span>Configured Caretakers</span>
            </h3>
            
            <div className="space-y-3">
              {/* Phone card */}
              <div className="p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800 flex items-center gap-3">
                <div className="p-2 bg-hospital-50 dark:bg-slate-700 text-hospital-500 rounded-lg">
                  <Smartphone size={16} />
                </div>
                <div>
                  <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">SMS Recipient</p>
                  <p className="text-xs font-bold text-slate-700 dark:text-slate-200">{contacts.phone}</p>
                </div>
              </div>

              {/* WhatsApp card */}
              <div className="p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800 flex items-center gap-3">
                <div className="p-2 bg-green-50 dark:bg-slate-700 text-green-500 rounded-lg">
                  <Smartphone size={16} />
                </div>
                <div>
                  <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">WhatsApp Contact</p>
                  <p className="text-xs font-bold text-slate-700 dark:text-slate-200">{contacts.whatsapp}</p>
                </div>
              </div>

              {/* Email card */}
              <div className="p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800 flex items-center gap-3">
                <div className="p-2 bg-red-50 dark:bg-slate-700 text-red-500 rounded-lg">
                  <Mail size={16} />
                </div>
                <div>
                  <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Email Alert Inbox</p>
                  <p className="text-xs font-bold text-slate-700 dark:text-slate-200">{contacts.email}</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Center/Right Columns: Notifications History & Audit */}
        <div className="lg:col-span-2 space-y-6">
          {/* Notifications Log Output */}
          <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm flex flex-col h-[400px]">
            <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3 mb-4">
              <Bell size={18} className="text-hospital-500" />
              <span>Simulated SMS & Email Dispatches log</span>
            </h3>
            
            <div className="flex-1 bg-slate-900 text-green-400 p-4 rounded-lg font-mono text-xs overflow-y-auto whitespace-pre-wrap select-text">
              {notificationLogs}
            </div>
            <p className="text-[10px] text-slate-400 mt-2">
              * Showing outgoing simulated SMS and Email alerts. Configured Twilio output is recorded dynamically inside `backend/static/mock_alerts.log`.
            </p>
          </div>

          {/* Incident Log overview list */}
          <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm space-y-4">
            <h3 className="font-bold flex items-center gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
              <ShieldAlert size={18} className="text-hospital-500" />
              <span>Recent Incident History Log</span>
            </h3>
            
            <div className="space-y-3">
              {recentIncidents.length > 0 ? (
                recentIncidents.map(inc => (
                  <div key={inc.id} className="p-3.5 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-3">
                      <span className="font-bold text-red-500">#INC-{inc.id}</span>
                      <span className="font-mono text-slate-400">{new Date(inc.timestamp).toLocaleString()}</span>
                      <span className="text-slate-500">[{inc.location}]</span>
                    </div>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                      inc.resolved === 1 ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                    }`}>
                      {inc.resolved === 1 ? 'Resolved' : 'Active'}
                    </span>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-400 font-semibold text-center py-4">No incidents logged.</p>
              )}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

export default EmergencyContacts;
