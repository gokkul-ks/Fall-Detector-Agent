import React from 'react';
import { FileText, FileSpreadsheet, Download, ShieldCheck, HeartPulse } from 'lucide-react';

function Reports() {
  const handleDownloadPDF = () => {
    window.open('http://localhost:8000/reports/pdf', '_blank');
  };

  const handleDownloadCSV = () => {
    window.open('http://localhost:8000/reports/csv', '_blank');
  };

  return (
    <div className="space-y-6">
      {/* Title */}
      <div>
        <h2 className="text-2xl font-extrabold tracking-tight">Report Generator & Exporter</h2>
        <p className="text-sm text-slate-400 font-medium">Export administrative audit logs, medical summaries, and CSV data spreadsheets.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        
        {/* PDF Card */}
        <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm flex flex-col justify-between space-y-6">
          <div className="space-y-4">
            <div className="p-3.5 bg-red-50 dark:bg-red-950/20 text-red-600 dark:text-red-400 rounded-2xl w-fit">
              <FileText size={32} />
            </div>
            <div>
              <h3 className="text-lg font-bold">Formal Medical PDF Summary</h3>
              <p className="text-sm text-slate-400 mt-1.5 leading-relaxed">
                Generates a printable, branded PDF containing system telemetry, true positive metrics, alert logs, and a summary breakdown of the latest 20 fall incidents. Suitable for hospital audits or physician reviews.
              </p>
            </div>
            <ul className="text-xs font-bold text-slate-400 space-y-1 bg-slate-50 dark:bg-slate-900/30 p-4 rounded-lg border border-slate-100 dark:border-slate-800">
              <li className="flex items-center gap-2">
                <HeartPulse size={12} className="text-hospital-500" />
                <span>Branded Hospital Audit Format</span>
              </li>
              <li className="flex items-center gap-2">
                <HeartPulse size={12} className="text-hospital-500" />
                <span>Key Stats Summary (Accuracy, False Alarms)</span>
              </li>
              <li className="flex items-center gap-2">
                <HeartPulse size={12} className="text-hospital-500" />
                <span>Log of Recent Confirmed Incidents</span>
              </li>
            </ul>
          </div>
          <button
            onClick={handleDownloadPDF}
            className="w-full py-3 bg-red-600 hover:bg-red-700 text-white font-bold rounded-lg shadow-md hover:shadow-red-600/20 active:scale-[0.99] transition-all flex items-center justify-center gap-2 text-sm"
          >
            <Download size={16} />
            <span>Generate & Download PDF</span>
          </button>
        </div>

        {/* CSV Card */}
        <div className="p-6 bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700/50 shadow-sm flex flex-col justify-between space-y-6">
          <div className="space-y-4">
            <div className="p-3.5 bg-green-50 dark:bg-green-950/20 text-green-600 dark:text-green-400 rounded-2xl w-fit">
              <FileSpreadsheet size={32} />
            </div>
            <div>
              <h3 className="text-lg font-bold">Raw Incident Audit Spreadsheet (CSV)</h3>
              <p className="text-sm text-slate-400 mt-1.5 leading-relaxed">
                Compiles the complete historical database records of fall incidents into a standard CSV spreadsheet file. Ideal for importing into Excel, Google Sheets, or python scripts for research and custom analytics.
              </p>
            </div>
            <ul className="text-xs font-bold text-slate-400 space-y-1 bg-slate-50 dark:bg-slate-900/30 p-4 rounded-lg border border-slate-100 dark:border-slate-800">
              <li className="flex items-center gap-2">
                <ShieldCheck size={12} className="text-hospital-500" />
                <span>Full Unfiltered DB Log Records</span>
              </li>
              <li className="flex items-center gap-2">
                <ShieldCheck size={12} className="text-hospital-500" />
                <span>Timestamp, Location, and Confidence Columns</span>
              </li>
              <li className="flex items-center gap-2">
                <ShieldCheck size={12} className="text-hospital-500" />
                <span>Caretaker Remarks & Resolution Logs</span>
              </li>
            </ul>
          </div>
          <button
            onClick={handleDownloadCSV}
            className="w-full py-3 bg-green-600 hover:bg-green-700 text-white font-bold rounded-lg shadow-md hover:shadow-green-600/20 active:scale-[0.99] transition-all flex items-center justify-center gap-2 text-sm"
          >
            <Download size={16} />
            <span>Generate & Download CSV</span>
          </button>
        </div>

      </div>
    </div>
  );
}

export default Reports;
