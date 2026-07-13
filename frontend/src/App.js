import React, { createContext, useState, useEffect, useContext } from 'react';
import { HashRouter as Router, Routes, Route, Link, Navigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { 
  Activity, ShieldAlert, History, BarChart3, Settings, 
  Users, Info, LogOut, Bell, FileDown, ShieldCheck, Moon, Sun 
} from 'lucide-react';

// Pages imports (we will create these next)
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Analytics from './pages/Analytics';
import IncidentHistory from './pages/IncidentHistory';
import Reports from './pages/Reports';
import SettingsPage from './pages/Settings';
import EmergencyContacts from './pages/EmergencyContacts';
import About from './pages/About';

// Create Global Contexts
export const AuthContext = createContext(null);
export const ThemeContext = createContext(null);

const API_BASE_URL = 'http://localhost:8000';

function App() {
  const [token, setToken] = useState('');
  const [user, setUser] = useState('');
  const [role, setRole] = useState('');
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'light');
  const [systemAlarm, setSystemAlarm] = useState(false);
  
  // Clear any existing session cache on mount to force login on app start
  useEffect(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('role');
  }, []);
  const [alarmInfo, setAlarmInfo] = useState(null);
  
  // Set Axios headers on start
  if (token) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  }

  // Handle Login
  const loginUser = (accessToken, username, userRole) => {
    localStorage.setItem('token', accessToken);
    localStorage.setItem('username', username);
    localStorage.setItem('role', userRole);
    setToken(accessToken);
    setUser(username);
    setRole(userRole);
    axios.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`;
  };

  // Handle Logout
  const logoutUser = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('role');
    setToken('');
    setUser('');
    setRole('');
    delete axios.defaults.headers.common['Authorization'];
  };

  // Set up global Axios interceptor for expired/invalid token (401 Unauthorized)
  useEffect(() => {
    const interceptor = axios.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response && error.response.status === 401) {
          logoutUser();
        }
        return Promise.reject(error);
      }
    );
    return () => {
      axios.interceptors.response.eject(interceptor);
    };
  }, []);

  // Handle Theme Toggle
  const toggleTheme = () => {
    const nextTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(nextTheme);
    localStorage.setItem('theme', nextTheme);
  };

  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [theme]);

  // Global WebSocket listener for fallback alarms when on other pages
  useEffect(() => {
    if (!token || !user) return;

    let ws = null;
    const connectWS = () => {
      ws = new WebSocket(`ws://localhost:8000/dashboard/ws?username=${encodeURIComponent(user)}`);
      
      ws.onmessage = (event) => {
        try {
          const stats = JSON.parse(event.data);
          // If stats show total falls changed or alarm active (simulated alert trigger)
          // We can check backend status for falls
        } catch (e) {
          console.error("Dashboard WS parse error:", e);
        }
      };

      ws.onclose = () => {
        setTimeout(connectWS, 3000);
      };
    };

    connectWS();
    return () => {
      if (ws) ws.close();
    };
  }, [token, user]);

  return (
    <AuthContext.Provider value={{ token, user, role, loginUser, logoutUser }}>
      <ThemeContext.Provider value={{ theme, toggleTheme }}>
        <Router>
          <div className={`min-h-screen ${theme === 'dark' ? 'dark bg-slate-900 text-slate-100' : 'bg-slate-50 text-slate-900'}`}>
            {token ? (
              <Layout systemAlarm={systemAlarm} setSystemAlarm={setSystemAlarm}>
                <Routes>
                  <Route path="/dashboard" element={<Dashboard setSystemAlarm={setSystemAlarm} setAlarmInfo={setAlarmInfo} />} />
                  <Route path="/analytics" element={<Analytics />} />
                  <Route path="/incidents" element={<IncidentHistory />} />
                  <Route path="/reports" element={<Reports />} />
                  <Route path="/settings" element={<SettingsPage />} />
                  <Route path="/contacts" element={<EmergencyContacts />} />
                  <Route path="/about" element={<About />} />
                  <Route path="*" element={<Navigate to="/dashboard" />} />
                </Routes>
              </Layout>
            ) : (
              <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="*" element={<Navigate to="/login" />} />
              </Routes>
            )}

            {/* Global Emergency Alarm Modal Overlay */}
            {systemAlarm && (
              <div className="fixed inset-0 bg-red-600 bg-opacity-95 z-50 flex flex-col items-center justify-center text-white p-4 animate-pulse">
                <ShieldAlert size={120} className="mb-6 animate-bounce" />
                <h1 className="text-5xl font-black mb-4 uppercase tracking-widest text-center">🚨 Possible Fall Detected! 🚨</h1>
                <p className="text-xl mb-8 text-red-100 max-w-lg text-center">
                  The verification timer has expired and a human fall has been logged. Emergency responders have been notified.
                </p>
                <div className="flex gap-4">
                  <button 
                    onClick={() => setSystemAlarm(false)}
                    className="px-8 py-3 bg-white text-red-600 font-bold rounded-lg shadow-xl hover:bg-slate-100 transition-all text-lg hover:scale-105"
                  >
                    Acknowledge & Mute
                  </button>
                </div>
              </div>
            )}
          </div>
        </Router>
      </ThemeContext.Provider>
    </AuthContext.Provider>
  );
}

// Global Layout wrapper with Sidebar navigation
function Layout({ children, systemAlarm, setSystemAlarm }) {
  const { user, role, logoutUser } = useContext(AuthContext);
  const { theme, toggleTheme } = useContext(ThemeContext);
  const location = useLocation();

  const navigation = [
    { name: 'Live Dashboard', path: '/dashboard', icon: Activity, roles: ['admin', 'caretaker', 'guest'] },
    { name: 'Incident History', path: '/incidents', icon: History, roles: ['admin', 'caretaker'] },
    { name: 'Analytics Board', path: '/analytics', icon: BarChart3, roles: ['admin', 'caretaker'] },
    { name: 'Report Generator', path: '/reports', icon: FileDown, roles: ['admin', 'caretaker'] },
    { name: 'Emergency Contacts', path: '/contacts', icon: Users, roles: ['admin', 'caretaker'] },
    { name: 'System Settings', path: '/settings', icon: Settings, roles: ['admin', 'caretaker'] },
    { name: 'System Architecture', path: '/about', icon: Info, roles: ['admin', 'caretaker', 'guest'] }
  ];

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className={`w-64 border-r flex flex-col shrink-0 ${theme === 'dark' ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
        {/* Brand Header */}
        <div className={`p-6 border-b flex items-center gap-3 ${theme === 'dark' ? 'border-slate-800' : 'border-slate-100'}`}>
          <div className="p-2 bg-hospital-500 rounded-lg text-white">
            <ShieldCheck size={24} />
          </div>
          <div>
            <h1 className="font-bold text-lg leading-tight tracking-tight">CareGuard AI</h1>
            <p className="text-xs text-slate-400 font-medium">Fall Detection System</p>
          </div>
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
          {navigation
            .filter(item => item.roles.includes(role))
            .map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path;
              return (
                <Link
                  key={item.name}
                  to={item.path}
                  className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                    isActive
                      ? 'bg-hospital-500 text-white shadow-md shadow-hospital-200 dark:shadow-none'
                      : theme === 'dark'
                        ? 'text-slate-400 hover:bg-slate-800 hover:text-slate-100'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-950'
                  }`}
                >
                  <Icon size={18} />
                  <span>{item.name}</span>
                </Link>
              );
            })}
        </nav>

        {/* User Card & Logout */}
        <div className={`p-4 border-t ${theme === 'dark' ? 'border-slate-800' : 'border-slate-100'}`}>
          <div className="flex items-center justify-between mb-4 px-2">
            <div>
              <p className="font-semibold text-sm capitalize">{user}</p>
              <p className="text-xs text-slate-400 font-medium capitalize">{role} Account</p>
            </div>
            <button 
              onClick={toggleTheme}
              className={`p-1.5 rounded-lg border ${
                theme === 'dark' 
                  ? 'bg-slate-800 border-slate-700 text-yellow-400 hover:bg-slate-700' 
                  : 'bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100'
              }`}
            >
              {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
            </button>
          </div>
          <button
            onClick={logoutUser}
            className={`w-full flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-bold border transition-colors ${
              theme === 'dark'
                ? 'border-slate-800 text-red-400 bg-red-950/20 hover:bg-red-950/40 hover:border-red-900'
                : 'border-red-100 text-red-600 bg-red-50 hover:bg-red-100 hover:border-red-200'
            }`}
          >
            <LogOut size={16} />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <header className={`h-16 border-b shrink-0 flex items-center justify-between px-8 ${
          theme === 'dark' ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'
        }`}>
          <div className="flex items-center gap-4">
            <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold leading-none ${
              systemAlarm 
                ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 animate-pulse'
                : 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
            }`}>
              <span className={`h-2 w-2 rounded-full ${systemAlarm ? 'bg-red-500' : 'bg-green-500'}`} />
              System Status: {systemAlarm ? "Emergency Active" : "Monitoring Active"}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative">
              <button 
                onClick={() => setSystemAlarm(prev => !prev)}
                className={`p-2 rounded-full border hover:scale-105 transition-transform ${
                  systemAlarm
                    ? 'bg-red-50 border-red-200 text-red-500 dark:bg-red-950/20 dark:border-red-900'
                    : theme === 'dark' 
                      ? 'bg-slate-800 border-slate-700 text-slate-300' 
                      : 'bg-slate-50 border-slate-200 text-slate-600'
                }`}
              >
                <Bell size={18} className={systemAlarm ? 'animate-bounce' : ''} />
              </button>
              {systemAlarm && (
                <span className="absolute top-0.5 right-0.5 h-2 w-2 rounded-full bg-red-500 animate-ping" />
              )}
            </div>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex-1 p-8">
          {children}
        </div>
      </main>
    </div>
  );
}

export default App;
