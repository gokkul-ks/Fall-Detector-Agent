import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Search, Filter, FileText, CheckCircle2, AlertTriangle, 
  HelpCircle, Eye, RefreshCw, X, AlertOctagon, Download, Trash2 
} from 'lucide-react';

function IncidentHistory() {
  const [incidents, setIncidents] = useState([]);
  const [search, setSearch] = useState('');
  const [filterLocation, setFilterLocation] = useState('');
  const [filterStatus, setFilterStatus] = useState('all'); // 'all', 'resolved', 'active', 'false_alarm'
  const [loading, setLoading] = useState(false);

  // Modal control
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [remarks, setRemarks] = useState('');
  const [falseAlarm, setFalseAlarm] = useState(false);
  const [resolved, setResolved] = useState(false);
  const [modalLoading, setModalLoading] = useState(false);

  // Fetch incidents list
  const fetchIncidents = async () => {
    setLoading(true);
    try {
      const response = await axios.get('http://localhost:8000/incidents');
      setIncidents(response.data);
    } catch (e) {
      console.error("Failed to load incidents:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidents();
  }, []);

  // Update incident remarks and statuses
  const handleUpdateIncident = async (e) => {
    e.preventDefault();
    if (!selectedIncident) return;

    setModalLoading(true);
    try {
      await axios.put(`http://localhost:8000/incidents/${selectedIncident.id}`, {
        resolved: resolved,
        false_alarm: falseAlarm,
        remarks: remarks
      });
      fetchIncidents();
      setSelectedIncident(null);
    } catch (e) {
      alert("Failed to update incident.");
    } finally {
      setModalLoading(false);
    }
  };

  // Open modal helper
  const openModal = (incident) => {
    setSelectedIncident(incident);
    setRemarks(incident.remarks || '');
    setFalseAlarm(incident.false_alarm === 1);
    setResolved(incident.resolved === 1);
  };

  // Download CSV
  const handleDownloadCSV = () => {
    window.open('http://localhost:8000/reports/csv', '_blank');
  };

  // Clear all incidents
  const handleClearHistory = async () => {
    const confirmClear = window.confirm("Are you sure you want to clear all fall history? This will delete all logged incidents and media files permanently.");
    if (!confirmClear) return;
    
    setLoading(true);
    try {
      await axios.delete('http://localhost:8000/incidents');
      fetchIncidents();
      alert("Incident history cleared successfully.");
    } catch (e) {
      alert("Failed to clear incident history.");
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  // Filter logic
  const filteredIncidents = incidents.filter(inc => {
    // 1. Search filter (ID or location or remarks)
    const matchesSearch = 
      `#INC-${inc.id}`.toLowerCase().includes(search.toLowerCase()) ||
      inc.location.toLowerCase().includes(search.toLowerCase()) ||
      (inc.remarks && inc.remarks.toLowerCase().includes(search.toLowerCase()));

    // 2. Location filter
    const matchesLocation = filterLocation === '' || inc.location === filterLocation;

    // 3. Status filter
    let matchesStatus = true;
    if (filterStatus === 'resolved') {
      matchesStatus = inc.resolved === 1 && inc.false_alarm === 0;
    } else if (filterStatus === 'active') {
      matchesStatus = inc.resolved === 0;
    } else if (filterStatus === 'false_alarm') {
      matchesStatus = inc.false_alarm === 1;
    }

    return matchesSearch && matchesLocation && matchesStatus;
  });

  // Extract unique locations for filter options
  const uniqueLocations = Array.from(new Set(incidents.map(i => i.location)));

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight">Incident Logs & History</h2>
          <p className="text-sm text-slate-400 font-medium">Browse, investigate media verification files, and resolve logged fall incidents.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleClearHistory}
            className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-bold shadow-md hover:shadow-red-600/20 active:scale-95 transition-all flex items-center gap-2"
          >
            <Trash2 size={16} />
            <span>Clear History</span>
          </button>
          <button
            onClick={handleDownloadCSV}
            className="px-4 py-2 bg-hospital-500 hover:bg-hospital-600 text-white rounded-lg font-bold shadow-md hover:shadow-hospital-500/20 active:scale-95 transition-all flex items-center gap-2"
          >
            <Download size={16} />
            <span>Export logs to CSV</span>
          </button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm flex flex-col md:flex-row gap-4">
        {/* Search */}
        <div className="flex-1 relative">
          <input
            type="text"
            placeholder="Search by ID, location, remarks..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500 transition-colors"
          />
          <Search size={16} className="absolute left-3.5 top-3 text-slate-400" />
        </div>

        {/* Location filter */}
        <div className="relative">
          <select
            value={filterLocation}
            onChange={(e) => setFilterLocation(e.target.value)}
            className="pl-10 pr-8 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500 transition-colors appearance-none"
          >
            <option value="">All Locations</option>
            {uniqueLocations.map(loc => (
              <option key={loc} value={loc}>{loc}</option>
            ))}
          </select>
          <Filter size={16} className="absolute left-3.5 top-3 text-slate-400 pointer-events-none" />
        </div>

        {/* Status filter */}
        <div className="relative">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="pl-10 pr-8 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500 transition-colors appearance-none"
          >
            <option value="all">All Statuses</option>
            <option value="active">Active/Unresolved</option>
            <option value="resolved">Resolved Cases</option>
            <option value="false_alarm">False Alarms</option>
          </select>
          <Filter size={16} className="absolute left-3.5 top-3 text-slate-400 pointer-events-none" />
        </div>
        
        {/* Refresh */}
        <button 
          onClick={fetchIncidents}
          className="p-2 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg transition-colors text-slate-500 dark:text-slate-300"
        >
          <RefreshCw size={18} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Incidents Table */}
      <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-900/30 text-xs font-bold text-slate-400 uppercase tracking-wider border-b border-slate-100 dark:border-slate-700/50">
                <th className="px-6 py-4">Incident ID</th>
                <th className="px-6 py-4">Timestamp</th>
                <th className="px-6 py-4">Location</th>
                <th className="px-6 py-4">Confidence</th>
                <th className="px-6 py-4">Alert Dispatched</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-700/50 text-sm">
              {filteredIncidents.length > 0 ? (
                filteredIncidents.map((inc) => {
                  let statusBadge = (
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-red-100 text-red-700 dark:bg-red-950/20 dark:text-red-400">
                      <AlertOctagon size={12} />
                      Active / Alert
                    </span>
                  );
                  if (inc.false_alarm === 1) {
                    statusBadge = (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-orange-100 text-orange-700 dark:bg-orange-950/20 dark:text-orange-400">
                        <AlertTriangle size={12} />
                        False Alarm
                      </span>
                    );
                  } else if (inc.resolved === 1) {
                    statusBadge = (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-green-100 text-green-700 dark:bg-green-950/20 dark:text-green-400">
                        <CheckCircle2 size={12} />
                        Resolved
                      </span>
                    );
                  }

                  // Date conversion
                  let dateFormatted = inc.timestamp;
                  try {
                    const dt = new Date(inc.timestamp);
                    dateFormatted = dt.toLocaleString();
                  } catch (e) {}

                  return (
                    <tr key={inc.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">
                      <td className="px-6 py-4 font-bold text-hospital-500">#INC-{inc.id}</td>
                      <td className="px-6 py-4 font-mono text-xs">{dateFormatted}</td>
                      <td className="px-6 py-4">{inc.location}</td>
                      <td className="px-6 py-4 font-bold">{(inc.confidence * 100).toFixed(0)}%</td>
                      <td className="px-6 py-4">
                        {inc.alert_sent === 1 ? (
                          <span className="text-xs font-semibold text-hospital-500">SMS / Email Sent</span>
                        ) : (
                          <span className="text-xs text-slate-400">None</span>
                        )}
                      </td>
                      <td className="px-6 py-4">{statusBadge}</td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => openModal(inc)}
                          className="p-1.5 bg-slate-100 dark:bg-slate-700 hover:bg-hospital-500 hover:text-white dark:hover:bg-hospital-500 rounded text-slate-500 dark:text-slate-300 transition-colors inline-flex items-center gap-1 text-xs font-bold"
                        >
                          <Eye size={14} />
                          <span>Verify & Edit</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan="7" className="px-6 py-12 text-center text-slate-400 font-semibold">
                    No incidents match the active search and filter constraints.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Resolution & Details Modal Overlay */}
      {selectedIncident && (
        <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs z-40 flex items-center justify-center p-4">
          <div className="w-full max-w-4xl bg-white dark:bg-slate-800 rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-700 overflow-hidden flex flex-col max-h-[90vh]">
            
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex items-center justify-between bg-slate-50 dark:bg-slate-900/30">
              <h3 className="font-bold text-lg text-slate-800 dark:text-white">
                Incident Review: <span className="text-hospital-500">#INC-{selectedIncident.id}</span>
              </h3>
              <button 
                onClick={() => setSelectedIncident(null)}
                className="p-1 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-full transition-colors text-slate-500"
              >
                <X size={20} />
              </button>
            </div>

            {/* Modal Body */}
            <div className="flex-1 p-6 overflow-y-auto grid grid-cols-1 md:grid-cols-2 gap-6">
              
              {/* Left Column: Media review (Screenshot / Video player) */}
              <div className="space-y-4">
                <h4 className="font-bold text-sm text-slate-400 uppercase tracking-wider">Verification Media</h4>
                
                {/* Fall Screenshot */}
                {selectedIncident.screenshot_path ? (
                  <div className="rounded-lg overflow-hidden border border-slate-200 dark:border-slate-700 bg-slate-900 aspect-video flex items-center justify-center relative">
                    <img 
                      src={`http://localhost:8000${selectedIncident.screenshot_path}`} 
                      alt="Fall Incident Capture"
                      className="w-full h-full object-contain"
                    />
                    <span className="absolute bottom-2 right-2 px-2 py-1 bg-slate-950/70 text-[10px] text-white rounded font-mono">
                      Screenshot Frame
                    </span>
                  </div>
                ) : (
                  <div className="rounded-lg border border-dashed border-slate-300 dark:border-slate-700 aspect-video flex items-center justify-center text-slate-400">
                    No screenshot frame captured.
                  </div>
                )}

                {/* 15s Video Clip Player */}
                {selectedIncident.video_path ? (
                  <div className="rounded-lg overflow-hidden border border-slate-200 dark:border-slate-700 bg-slate-900 aspect-video">
                    <video 
                      src={`http://localhost:8000${selectedIncident.video_path}`} 
                      controls 
                      className="w-full h-full object-contain"
                      poster={selectedIncident.screenshot_path ? `http://localhost:8000${selectedIncident.screenshot_path}` : undefined}
                    />
                  </div>
                ) : (
                  <div className="p-6 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800 text-center space-y-2">
                    <RefreshCw size={24} className="mx-auto text-hospital-500 animate-spin" />
                    <p className="text-xs font-bold text-slate-500">Video clip is being finalized...</p>
                    <p className="text-[10px] text-slate-400">
                      The system is compiling the 15-second pre-and-post-fall context video file in the background. Close/reopen modal in a moment.
                    </p>
                  </div>
                )}
              </div>

              {/* Right Column: Resolution settings */}
              <form onSubmit={handleUpdateIncident} className="space-y-5 flex flex-col justify-between">
                <div className="space-y-4">
                  <h4 className="font-bold text-sm text-slate-400 uppercase tracking-wider">Incident Details</h4>
                  
                  <div className="grid grid-cols-2 gap-4 text-xs font-bold bg-slate-50 dark:bg-slate-900/20 p-4 rounded-xl border border-slate-100 dark:border-slate-800">
                    <div>
                      <p className="text-slate-400 uppercase tracking-wider">Timestamp</p>
                      <p className="text-slate-700 dark:text-slate-200 mt-1 font-mono">{new Date(selectedIncident.timestamp).toLocaleString()}</p>
                    </div>
                    <div>
                      <p className="text-slate-400 uppercase tracking-wider">Location</p>
                      <p className="text-slate-700 dark:text-slate-200 mt-1">{selectedIncident.location}</p>
                    </div>
                    <div className="mt-2">
                      <p className="text-slate-400 uppercase tracking-wider">Model Confidence</p>
                      <p className="text-slate-700 dark:text-slate-200 mt-1 text-sm font-black">{(selectedIncident.confidence * 100).toFixed(1)}%</p>
                    </div>
                    <div className="mt-2">
                      <p className="text-slate-400 uppercase tracking-wider">Notifications</p>
                      <p className="text-hospital-500 mt-1">Dispatched</p>
                    </div>
                  </div>

                  <h4 className="font-bold text-sm text-slate-400 uppercase tracking-wider">Resolution Flags</h4>
                  
                  {/* Checkboxes */}
                  <div className="space-y-3">
                    <label className="flex items-center gap-3 p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-200 dark:border-slate-700 cursor-pointer">
                      <input 
                        type="checkbox"
                        checked={resolved}
                        onChange={(e) => setResolved(e.target.checked)}
                        className="h-4.5 w-4.5 rounded border-slate-300 text-hospital-600 focus:ring-hospital-500"
                      />
                      <div>
                        <p className="text-sm font-bold">Mark as Resolved</p>
                        <p className="text-[10px] text-slate-400">The patient has been attended to and environment is safe.</p>
                      </div>
                    </label>

                    <label className="flex items-center gap-3 p-3 bg-slate-50 dark:bg-slate-900/30 rounded-lg border border-slate-200 dark:border-slate-700 cursor-pointer">
                      <input 
                        type="checkbox"
                        checked={falseAlarm}
                        onChange={(e) => setFalseAlarm(e.target.checked)}
                        className="h-4.5 w-4.5 rounded border-slate-300 text-hospital-600 focus:ring-hospital-500"
                      />
                      <div>
                        <p className="text-sm font-bold text-orange-600">Flag as False Alarm</p>
                        <p className="text-[10px] text-slate-400">Model triggered erroneously (e.g. sit, bend, shadow).</p>
                      </div>
                    </label>
                  </div>

                  {/* Remarks */}
                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Caretaker Remarks</label>
                    <textarea
                      placeholder="Add logging details about this fall (e.g., patient checked, false positive explanation, ambulance called, etc.)"
                      value={remarks}
                      onChange={(e) => setRemarks(e.target.value)}
                      rows={3}
                      className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:border-hospital-500 transition-colors"
                    />
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-100 dark:border-slate-700 flex gap-3">
                  <button
                    type="button"
                    onClick={() => setSelectedIncident(null)}
                    className="flex-1 py-2.5 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 rounded-lg font-bold text-sm text-slate-700 dark:text-slate-200 transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={modalLoading}
                    className="flex-1 py-2.5 bg-hospital-500 hover:bg-hospital-600 text-white rounded-lg font-bold text-sm shadow-md hover:shadow-hospital-500/20 transition-all flex items-center justify-center"
                  >
                    {modalLoading ? (
                      <span className="h-4 w-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    ) : (
                      'Save Changes'
                    )}
                  </button>
                </div>
              </form>

            </div>

          </div>
        </div>
      )}

    </div>
  );
}

export default IncidentHistory;
