import React, { useState, useContext } from 'react';
import axios from 'axios';
import { AuthContext } from '../App';
import { ShieldCheck, Lock, User, AlertCircle, Sparkles } from 'lucide-react';

function Login() {
  const { loginUser } = useContext(AuthContext);
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('caretaker');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      if (isRegister) {
        // Register API
        await axios.post('http://localhost:8000/auth/register', {
          username,
          password,
          role,
          full_name: fullName
        });
        setSuccess('Registration successful! Please login.');
        setIsRegister(false);
        setPassword('');
      } else {
        // Login API (OAuth2 uses urlencoded form data)
        const params = new URLSearchParams();
        params.append('username', username);
        params.append('password', password);

        const response = await axios.post('http://localhost:8000/auth/login', params, {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        });

        const { access_token, role: userRole, username: returnedUser } = response.data;
        loginUser(access_token, returnedUser, userRole);
      }
    } catch (err) {
      console.error(err);
      if (!err.response) {
        setError('Cannot connect to the backend server. Please make sure the FastAPI server is running on port 8000.');
      } else {
        setError(err.response?.data?.detail || 'An error occurred. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  // Quick Login Assist
  const handleQuickLogin = (uname, pass) => {
    setUsername(uname);
    setPassword(pass);
    setIsRegister(false);
  };

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col justify-center items-center p-4 relative overflow-hidden">
      {/* Background glowing blobs */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-hospital-700 rounded-full filter blur-[128px] opacity-20 animate-pulse"></div>
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-emergency-800 rounded-full filter blur-[128px] opacity-20"></div>
      
      {/* Card */}
      <div className="w-full max-w-md bg-slate-800/80 border border-slate-700/50 backdrop-blur-xl rounded-2xl shadow-2xl p-8 relative z-10">
        {/* Brand */}
        <div className="flex flex-col items-center mb-8">
          <div className="p-3.5 bg-hospital-500 rounded-2xl text-white shadow-lg shadow-hospital-500/30 mb-3">
            <ShieldCheck size={32} />
          </div>
          <h1 className="text-2xl font-black tracking-tight text-white">CareGuard AI</h1>
          <p className="text-sm text-slate-400">Falls Detection & Response Dashboard</p>
        </div>

        {error && (
          <div className="mb-6 p-3 bg-red-950/40 border border-red-900 rounded-lg text-red-400 text-sm flex items-center gap-2">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="mb-6 p-3 bg-green-950/40 border border-green-900 rounded-lg text-green-400 text-sm flex items-center gap-2">
            <ShieldCheck size={16} />
            <span>{success}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {isRegister && (
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Full Name</label>
              <div className="relative">
                <input
                  type="text"
                  required
                  placeholder="Enter full name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-900/60 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-hospital-500 transition-colors"
                />
                <User size={16} className="absolute left-3.5 top-3.5 text-slate-500" />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Username</label>
            <div className="relative">
              <input
                type="text"
                required
                placeholder="Enter username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 bg-slate-900/60 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-hospital-500 transition-colors"
              />
              <User size={16} className="absolute left-3.5 top-3.5 text-slate-500" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Password</label>
            <div className="relative">
              <input
                type="password"
                required
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 bg-slate-900/60 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-hospital-500 transition-colors"
              />
              <Lock size={16} className="absolute left-3.5 top-3.5 text-slate-500" />
            </div>
          </div>

          {isRegister && (
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Account Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-900/60 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-hospital-500 transition-colors"
              >
                <option value="caretaker">Caretaker Account</option>
                <option value="admin">Administrator Account</option>
                <option value="guest">Guest Observer Account</option>
              </select>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-hospital-500 text-white font-bold rounded-lg shadow-lg hover:bg-hospital-600 hover:shadow-hospital-500/20 active:scale-[0.99] transition-all flex items-center justify-center"
          >
            {loading ? (
              <span className="h-5 w-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : isRegister ? (
              'Create Account'
            ) : (
              'Sign In'
            )}
          </button>
        </form>

        <div className="mt-6 text-center">
          <button
            onClick={() => {
              setIsRegister(!isRegister);
              setError('');
              setSuccess('');
            }}
            className="text-sm text-hospital-400 hover:text-hospital-300 font-semibold"
          >
            {isRegister ? 'Already have an account? Sign In' : 'Need an account? Create one'}
          </button>
        </div>

        {/* Quick login panel */}
        {!isRegister && (
          <div className="mt-8 pt-6 border-t border-slate-700/50">
            <p className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-3 flex items-center gap-1">
              <Sparkles size={12} />
              <span>Developer Quick Login</span>
            </p>
            <div className="grid grid-cols-3 gap-2">
              <button
                onClick={() => handleQuickLogin('admin', 'admin123')}
                className="px-2 py-1.5 bg-slate-900/40 hover:bg-slate-900 border border-slate-700/50 hover:border-slate-600 rounded text-xs text-slate-300 font-semibold transition-colors"
              >
                Admin
              </button>
              <button
                onClick={() => handleQuickLogin('caretaker', 'caretaker123')}
                className="px-2 py-1.5 bg-slate-900/40 hover:bg-slate-900 border border-slate-700/50 hover:border-slate-600 rounded text-xs text-slate-300 font-semibold transition-colors"
              >
                Caretaker
              </button>
              <button
                onClick={() => handleQuickLogin('guest', 'guest123')}
                className="px-2 py-1.5 bg-slate-900/40 hover:bg-slate-900 border border-slate-700/50 hover:border-slate-600 rounded text-xs text-slate-300 font-semibold transition-colors"
              >
                Guest
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Login;
