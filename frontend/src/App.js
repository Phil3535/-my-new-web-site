import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation, Link } from 'react-router-dom';
import { 
  Bot, TrendingUp, Settings, LogOut, Menu, X, ChevronRight, 
  Zap, Shield, BarChart3, Play, Pause, Trash2, Plus, 
  DollarSign, Activity, Clock, Check, AlertCircle, Loader2,
  ArrowUpRight, ArrowDownRight, Wallet, Link2, Unlink,
  Globe, Image, Gamepad2, Building2, Coins, Trophy, ExternalLink
} from 'lucide-react';
import './App.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Helper function to handle API responses properly using XMLHttpRequest
const apiRequest = (url, options = {}) => {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(options.method || 'GET', url, true);
    
    // Set headers
    if (options.headers) {
      Object.entries(options.headers).forEach(([key, value]) => {
        xhr.setRequestHeader(key, value);
      });
    }
    
    xhr.onload = function() {
      let data = {};
      try {
        data = JSON.parse(xhr.responseText);
      } catch (e) {
        data = { message: xhr.responseText };
      }
      
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(data);
      } else {
        reject(new Error(data.detail || data.message || `Request failed with status ${xhr.status}`));
      }
    };
    
    xhr.onerror = function() {
      reject(new Error('Network error'));
    };
    
    xhr.send(options.body || null);
  });
};

// Auth Context
const AuthContext = createContext();

const useAuth = () => useContext(AuthContext);

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      fetchProfile();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchProfile = async () => {
    try {
      const res = await fetch(`${API_URL}/api/user/profile`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setUser(data);
      } else {
        logout();
      }
    } catch (err) {
      console.error('Profile fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    const data = await apiRequest(`${API_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    localStorage.setItem('token', data.access_token);
    setToken(data.access_token);
    return data;
  };

  const register = async (email, password, name) => {
    const data = await apiRequest(`${API_URL}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, name })
    });
    localStorage.setItem('token', data.access_token);
    setToken(data.access_token);
    return data;
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, fetchProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

// Protected Route
const ProtectedRoute = ({ children }) => {
  const { token, loading } = useAuth();
  if (loading) return <LoadingScreen />;
  if (!token) return <Navigate to="/login" />;
  return children;
};

// Loading Screen
const LoadingScreen = () => (
  <div className="loading-screen">
    <Loader2 className="animate-spin" size={48} />
    <p>Loading...</p>
  </div>
);

// Landing Page
const LandingPage = () => {
  const { token } = useAuth();
  const navigate = useNavigate();
  
  if (token) return <Navigate to="/dashboard" />;

  return (
    <div className="landing-page">
      <nav className="landing-nav">
        <div className="logo">
          <Bot size={32} />
          <span>CryptoBot Pro</span>
        </div>
        <div className="nav-links">
          <Link to="/pricing">Pricing</Link>
          <Link to="/login" className="btn-secondary">Login</Link>
          <Link to="/register" className="btn-primary">Start Free Trial</Link>
        </div>
      </nav>

      <section className="hero">
        <div className="hero-content">
          <div className="badge">
            <Zap size={14} /> 7-Day Free Trial
          </div>
          <h1>Automate Your<br /><span className="gradient-text">Crypto Trading</span></h1>
          <p>Deploy smart trading bots that work 24/7. Grid trading, DCA, and trend following strategies — all managed from one dashboard.</p>
          <div className="hero-cta">
            <button onClick={() => navigate('/register')} className="btn-primary btn-lg" data-testid="hero-start-btn">
              Start Trading <ChevronRight size={20} />
            </button>
            <button onClick={() => navigate('/pricing')} className="btn-secondary btn-lg">
              View Plans
            </button>
          </div>
          <div className="hero-stats">
            <div className="stat">
              <span className="stat-value">$2.5M+</span>
              <span className="stat-label">Trading Volume</span>
            </div>
            <div className="stat">
              <span className="stat-value">5,000+</span>
              <span className="stat-label">Active Bots</span>
            </div>
            <div className="stat">
              <span className="stat-value">99.9%</span>
              <span className="stat-label">Uptime</span>
            </div>
          </div>
        </div>
      </section>

      <section className="features">
        <h2>Why CryptoBot Pro?</h2>
        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon"><TrendingUp /></div>
            <h3>Smart Strategies</h3>
            <p>Grid Trading, DCA, and Trend Following — proven strategies that adapt to market conditions.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon"><Shield /></div>
            <h3>Secure & Private</h3>
            <p>Your API keys are encrypted. We never have access to withdraw your funds.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon"><BarChart3 /></div>
            <h3>Real-time Analytics</h3>
            <p>Track performance, profits, and trades in real-time from your dashboard.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon"><Clock /></div>
            <h3>24/7 Trading</h3>
            <p>Bots never sleep. Capture opportunities around the clock, even while you rest.</p>
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        <p>© 2025 CryptoBot Pro. All rights reserved.</p>
      </footer>
    </div>
  );
};

// Auth Pages
const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, token } = useAuth();
  const navigate = useNavigate();

  if (token) return <Navigate to="/dashboard" />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <Link to="/" className="auth-logo">
          <Bot size={32} />
          <span>CryptoBot Pro</span>
        </Link>
        <h1>Welcome Back</h1>
        <p>Sign in to access your trading dashboard</p>
        
        {error && <div className="error-message"><AlertCircle size={16} /> {error}</div>}
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Email</label>
            <input 
              type="email" 
              value={email} 
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
              data-testid="login-email"
            />
          </div>
          <div className="form-group">
            <label>Password</label>
            <input 
              type="password" 
              value={password} 
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              data-testid="login-password"
            />
          </div>
          <button type="submit" className="btn-primary btn-block" disabled={loading} data-testid="login-submit">
            {loading ? <Loader2 className="animate-spin" size={20} /> : 'Sign In'}
          </button>
        </form>
        
        <p className="auth-switch">
          Don't have an account? <Link to="/register">Start free trial</Link>
        </p>
      </div>
    </div>
  );
};

const RegisterPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register, token } = useAuth();
  const navigate = useNavigate();

  if (token) return <Navigate to="/dashboard" />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register(email, password, name);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <Link to="/" className="auth-logo">
          <Bot size={32} />
          <span>CryptoBot Pro</span>
        </Link>
        <h1>Start Free Trial</h1>
        <p>7 days free. No credit card required.</p>
        
        {error && <div className="error-message"><AlertCircle size={16} /> {error}</div>}
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Name</label>
            <input 
              type="text" 
              value={name} 
              onChange={(e) => setName(e.target.value)}
              placeholder="John Doe"
              data-testid="register-name"
            />
          </div>
          <div className="form-group">
            <label>Email</label>
            <input 
              type="email" 
              value={email} 
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
              data-testid="register-email"
            />
          </div>
          <div className="form-group">
            <label>Password</label>
            <input 
              type="password" 
              value={password} 
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Min. 6 characters"
              required
              minLength={6}
              data-testid="register-password"
            />
          </div>
          <button type="submit" className="btn-primary btn-block" disabled={loading} data-testid="register-submit">
            {loading ? <Loader2 className="animate-spin" size={20} /> : 'Create Account'}
          </button>
        </form>
        
        <p className="auth-switch">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
};

// Dashboard Layout
const DashboardLayout = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const navItems = [
    { path: '/dashboard', icon: BarChart3, label: 'Dashboard' },
    { path: '/bots', icon: Bot, label: 'Trading Bots' },
    { path: '/exchange', icon: Wallet, label: 'Exchange' },
    { path: '/web3', icon: Globe, label: 'Web3 Hub' },
    { path: '/nft', icon: Image, label: 'NFT Gallery' },
    { path: '/gamefi', icon: Gamepad2, label: 'GameFi' },
    { path: '/rwa', icon: Building2, label: 'RWA Assets' },
    { path: '/pricing', icon: DollarSign, label: 'Upgrade' },
  ];

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="dashboard-layout">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <div className="logo">
            <Bot size={28} />
            <span>CryptoBot Pro</span>
          </div>
          <button className="sidebar-close" onClick={() => setSidebarOpen(false)}>
            <X size={24} />
          </button>
        </div>
        
        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              onClick={() => setSidebarOpen(false)}
            >
              <item.icon size={20} />
              <span>{item.label}</span>
            </Link>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-info">
            <div className="user-avatar">{user?.name?.[0] || user?.email?.[0] || 'U'}</div>
            <div className="user-details">
              <span className="user-name">{user?.name || 'User'}</span>
              <span className="user-plan">{user?.subscription_plan || 'Trial'}</span>
            </div>
          </div>
          <button className="logout-btn" onClick={handleLogout} data-testid="logout-btn">
            <LogOut size={20} />
          </button>
        </div>
      </aside>

      <main className="main-content">
        <header className="top-header">
          <button className="menu-btn" onClick={() => setSidebarOpen(true)}>
            <Menu size={24} />
          </button>
          <h1>{navItems.find(i => i.path === location.pathname)?.label || 'Dashboard'}</h1>
        </header>
        <div className="content-area">
          {children}
        </div>
      </main>
    </div>
  );
};

// Dashboard Page
const DashboardPage = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token, fetchProfile } = useAuth();
  const location = useLocation();

  useEffect(() => {
    fetchStats();
    // Check for payment success
    const params = new URLSearchParams(location.search);
    const sessionId = params.get('session_id');
    if (sessionId) {
      pollPaymentStatus(sessionId);
    }
  }, []);

  const pollPaymentStatus = async (sessionId, attempts = 0) => {
    if (attempts >= 5) return;
    try {
      const res = await fetch(`${API_URL}/api/subscription/status/${sessionId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        if (data.payment_status === 'paid') {
          fetchProfile();
          window.history.replaceState({}, '', '/dashboard');
        } else if (attempts < 4) {
          setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), 2000);
        }
      }
    } catch (err) {
      console.error('Payment status check failed:', err);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_URL}/api/dashboard/stats`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        setStats(await res.json());
      }
    } catch (err) {
      console.error('Stats fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="dashboard-page" data-testid="dashboard-page">
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon profit"><DollarSign /></div>
          <div className="stat-content">
            <span className="stat-label">Total Profit</span>
            <span className="stat-value">${stats?.total_profit || '0.00'}</span>
            <span className={`stat-change ${stats?.profit_percent >= 0 ? 'positive' : 'negative'}`}>
              {stats?.profit_percent >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
              {stats?.profit_percent || 0}%
            </span>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon investment"><Wallet /></div>
          <div className="stat-content">
            <span className="stat-label">Total Investment</span>
            <span className="stat-value">${stats?.total_investment || '0.00'}</span>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon bots"><Bot /></div>
          <div className="stat-content">
            <span className="stat-label">Active Bots</span>
            <span className="stat-value">{stats?.active_bots || 0} / {stats?.total_bots || 0}</span>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon trades"><Activity /></div>
          <div className="stat-content">
            <span className="stat-label">Total Trades</span>
            <span className="stat-value">{stats?.total_trades || 0}</span>
          </div>
        </div>
      </div>

      <div className="dashboard-actions">
        <Link to="/bots" className="action-card">
          <Bot size={24} />
          <span>Manage Bots</span>
          <ChevronRight size={20} />
        </Link>
        <Link to="/exchange" className="action-card">
          <Link2 size={24} />
          <span>Connect Exchange</span>
          <ChevronRight size={20} />
        </Link>
      </div>
    </div>
  );
};

// Bots Page
const BotsPage = () => {
  const [bots, setBots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const { token } = useAuth();

  useEffect(() => {
    fetchBots();
  }, []);

  const fetchBots = async () => {
    try {
      const res = await fetch(`${API_URL}/api/bots/list`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setBots(data.bots || []);
      }
    } catch (err) {
      console.error('Bots fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const toggleBot = async (botId) => {
    try {
      const res = await fetch(`${API_URL}/api/bots/${botId}/toggle`, {
        method: 'PUT',
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        fetchBots();
      }
    } catch (err) {
      console.error('Toggle error:', err);
    }
  };

  const deleteBot = async (botId) => {
    if (!window.confirm('Are you sure you want to delete this bot?')) return;
    try {
      await fetch(`${API_URL}/api/bots/${botId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchBots();
    } catch (err) {
      console.error('Delete error:', err);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="bots-page" data-testid="bots-page">
      <div className="page-header">
        <h2>Trading Bots</h2>
        <button className="btn-primary" onClick={() => setShowCreate(true)} data-testid="create-bot-btn">
          <Plus size={20} /> Create Bot
        </button>
      </div>

      {bots.length === 0 ? (
        <div className="empty-state">
          <Bot size={48} />
          <h3>No bots yet</h3>
          <p>Create your first trading bot to start automating your trades.</p>
          <button className="btn-primary" onClick={() => setShowCreate(true)}>
            <Plus size={20} /> Create Bot
          </button>
        </div>
      ) : (
        <div className="bots-grid">
          {bots.map((bot) => (
            <div key={bot.id} className="bot-card" data-testid={`bot-card-${bot.id}`}>
              <div className="bot-header">
                <div className="bot-info">
                  <h3>{bot.name}</h3>
                  <span className="bot-strategy">{bot.strategy.toUpperCase()}</span>
                </div>
                <span className={`bot-status ${bot.status}`}>{bot.status}</span>
              </div>
              
              <div className="bot-details">
                <div className="detail">
                  <span className="label">Symbol</span>
                  <span className="value">{bot.symbol}</span>
                </div>
                <div className="detail">
                  <span className="label">Investment</span>
                  <span className="value">${bot.investment}</span>
                </div>
                <div className="detail">
                  <span className="label">Profit</span>
                  <span className={`value ${bot.total_profit >= 0 ? 'positive' : 'negative'}`}>
                    ${bot.total_profit?.toFixed(2) || '0.00'}
                  </span>
                </div>
                <div className="detail">
                  <span className="label">Trades</span>
                  <span className="value">{bot.trades_count || 0}</span>
                </div>
              </div>

              <div className="bot-actions">
                <button 
                  className={`btn-icon ${bot.status === 'active' ? 'pause' : 'play'}`}
                  onClick={() => toggleBot(bot.id)}
                  data-testid={`toggle-bot-${bot.id}`}
                >
                  {bot.status === 'active' ? <Pause size={18} /> : <Play size={18} />}
                </button>
                <button 
                  className="btn-icon delete"
                  onClick={() => deleteBot(bot.id)}
                  data-testid={`delete-bot-${bot.id}`}
                >
                  <Trash2 size={18} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {showCreate && (
        <CreateBotModal onClose={() => setShowCreate(false)} onCreated={fetchBots} />
      )}
    </div>
  );
};

// Create Bot Modal
const CreateBotModal = ({ onClose, onCreated }) => {
  const [name, setName] = useState('');
  const [strategy, setStrategy] = useState('grid');
  const [symbol, setSymbol] = useState('BTC/USDT');
  const [investment, setInvestment] = useState('100');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { token } = useAuth();

  const strategies = [
    { id: 'grid', name: 'Grid Trading', desc: 'Buy low, sell high in a price range' },
    { id: 'dca', name: 'DCA', desc: 'Regular purchases at fixed intervals' },
    { id: 'trend', name: 'Trend Following', desc: 'Follow market trends using MA crossovers' }
  ];

  const symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT', 'ADA/USDT'];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    
    try {
      await apiRequest(`${API_URL}/api/bots/create`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          name,
          strategy,
          symbol,
          investment: parseFloat(investment),
          config: {}
        })
      });
      
      onCreated();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()} data-testid="create-bot-modal">
        <div className="modal-header">
          <h2>Create Trading Bot</h2>
          <button className="close-btn" onClick={onClose}><X size={24} /></button>
        </div>
        
        {error && <div className="error-message"><AlertCircle size={16} /> {error}</div>}
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Bot Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="My Trading Bot"
              required
              data-testid="bot-name-input"
            />
          </div>

          <div className="form-group">
            <label>Strategy</label>
            <div className="strategy-options">
              {strategies.map((s) => (
                <label key={s.id} className={`strategy-option ${strategy === s.id ? 'selected' : ''}`}>
                  <input
                    type="radio"
                    name="strategy"
                    value={s.id}
                    checked={strategy === s.id}
                    onChange={(e) => setStrategy(e.target.value)}
                  />
                  <div className="strategy-content">
                    <span className="strategy-name">{s.name}</span>
                    <span className="strategy-desc">{s.desc}</span>
                  </div>
                </label>
              ))}
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Trading Pair</label>
              <select value={symbol} onChange={(e) => setSymbol(e.target.value)} data-testid="bot-symbol-select">
                {symbols.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Investment (USDT)</label>
              <input
                type="number"
                value={investment}
                onChange={(e) => setInvestment(e.target.value)}
                min="10"
                step="10"
                required
                data-testid="bot-investment-input"
              />
            </div>
          </div>

          <button type="submit" className="btn-primary btn-block" disabled={loading} data-testid="submit-bot-btn">
            {loading ? <Loader2 className="animate-spin" size={20} /> : 'Create Bot'}
          </button>
        </form>
      </div>
    </div>
  );
};

// Exchange Page
const ExchangePage = () => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [apiSecret, setApiSecret] = useState('');
  const [exchange, setExchange] = useState('cryptocom');
  const [error, setError] = useState('');
  const { token } = useAuth();

  useEffect(() => {
    fetchStatus();
  }, []);

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_URL}/api/exchange/status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        setStatus(await res.json());
      }
    } catch (err) {
      console.error('Status fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async (e) => {
    e.preventDefault();
    setError('');
    setConnecting(true);
    
    try {
      await apiRequest(`${API_URL}/api/exchange/connect`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          exchange,
          api_key: apiKey,
          api_secret: apiSecret
        })
      });
      
      setApiKey('');
      setApiSecret('');
      fetchStatus();
    } catch (err) {
      setError(err.message);
    } finally {
      setConnecting(false);
    }
  };

  const handleDisconnect = async () => {
    if (!window.confirm('Are you sure you want to disconnect?')) return;
    try {
      await fetch(`${API_URL}/api/exchange/disconnect`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchStatus();
    } catch (err) {
      console.error('Disconnect error:', err);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="exchange-page" data-testid="exchange-page">
      <div className="page-header">
        <h2>Exchange Connection</h2>
      </div>

      {status?.connected ? (
        <div className="connected-card">
          <div className="connected-icon"><Check size={32} /></div>
          <h3>Connected to {status.exchange}</h3>
          <p>Your exchange is connected and ready for trading.</p>
          <button className="btn-danger" onClick={handleDisconnect} data-testid="disconnect-btn">
            <Unlink size={18} /> Disconnect
          </button>
        </div>
      ) : (
        <div className="connect-form-card">
          <h3>Connect Your Exchange</h3>
          <p>Enter your API credentials to start trading. We recommend using read-only API keys for security.</p>
          
          {error && <div className="error-message"><AlertCircle size={16} /> {error}</div>}
          
          <form onSubmit={handleConnect}>
            <div className="form-group">
              <label>Exchange</label>
              <select value={exchange} onChange={(e) => setExchange(e.target.value)} data-testid="exchange-select">
                <option value="cryptocom">Crypto.com</option>
                <option value="binance">Binance</option>
                <option value="coinbase">Coinbase</option>
              </select>
            </div>
            <div className="form-group">
              <label>API Key</label>
              <input
                type="text"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Enter your API key"
                required
                data-testid="api-key-input"
              />
            </div>
            <div className="form-group">
              <label>API Secret</label>
              <input
                type="password"
                value={apiSecret}
                onChange={(e) => setApiSecret(e.target.value)}
                placeholder="Enter your API secret"
                required
                data-testid="api-secret-input"
              />
            </div>
            <button type="submit" className="btn-primary btn-block" disabled={connecting} data-testid="connect-btn">
              {connecting ? <Loader2 className="animate-spin" size={20} /> : <><Link2 size={18} /> Connect Exchange</>}
            </button>
          </form>
        </div>
      )}
    </div>
  );
};

// Pricing Page
const PricingPage = () => {
  const [loading, setLoading] = useState(null);
  const { token, user } = useAuth();
  const navigate = useNavigate();

  const plans = [
    {
      id: 'basic',
      name: 'Basic',
      price: 29,
      features: ['1 Trading Bot', 'Grid Strategy', 'Email Support', 'Basic Analytics']
    },
    {
      id: 'pro',
      name: 'Pro',
      price: 59,
      popular: true,
      features: ['3 Trading Bots', 'All Strategies', 'Priority Support', 'Advanced Analytics', 'Custom Alerts']
    },
    {
      id: 'elite',
      name: 'Elite',
      price: 99,
      features: ['Unlimited Bots', 'All Strategies', '24/7 Support', 'API Access', 'Custom Strategies', 'Dedicated Manager']
    }
  ];

  const handleSubscribe = async (planId) => {
    if (!token) {
      navigate('/register');
      return;
    }
    
    setLoading(planId);
    try {
      const data = await apiRequest(`${API_URL}/api/subscription/checkout`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          plan: planId,
          origin_url: window.location.origin
        })
      });
      
      window.location.href = data.url;
    } catch (err) {
      alert(err.message);
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="pricing-page" data-testid="pricing-page">
      {!token && (
        <nav className="landing-nav">
          <Link to="/" className="logo">
            <Bot size={32} />
            <span>CryptoBot Pro</span>
          </Link>
          <div className="nav-links">
            <Link to="/login" className="btn-secondary">Login</Link>
            <Link to="/register" className="btn-primary">Start Free Trial</Link>
          </div>
        </nav>
      )}
      
      <div className="pricing-content">
        <div className="pricing-header">
          <h1>Simple, Transparent Pricing</h1>
          <p>Start with a 7-day free trial. No credit card required.</p>
        </div>

        <div className="pricing-grid">
          {plans.map((plan) => (
            <div key={plan.id} className={`pricing-card ${plan.popular ? 'popular' : ''}`} data-testid={`plan-${plan.id}`}>
              {plan.popular && <div className="popular-badge">Most Popular</div>}
              <h3>{plan.name}</h3>
              <div className="price">
                <span className="amount">${plan.price}</span>
                <span className="period">/month</span>
              </div>
              <ul className="features-list">
                {plan.features.map((feature, i) => (
                  <li key={i}><Check size={16} /> {feature}</li>
                ))}
              </ul>
              <button
                className={`btn-block ${plan.popular ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => handleSubscribe(plan.id)}
                disabled={loading === plan.id || user?.subscription_plan === plan.id}
                data-testid={`subscribe-${plan.id}`}
              >
                {loading === plan.id ? (
                  <Loader2 className="animate-spin" size={20} />
                ) : user?.subscription_plan === plan.id ? (
                  'Current Plan'
                ) : (
                  'Subscribe'
                )}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// App Component
function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/pricing" element={<PricingPage />} />
          <Route path="/dashboard" element={
            <ProtectedRoute>
              <DashboardLayout><DashboardPage /></DashboardLayout>
            </ProtectedRoute>
          } />
          <Route path="/bots" element={
            <ProtectedRoute>
              <DashboardLayout><BotsPage /></DashboardLayout>
            </ProtectedRoute>
          } />
          <Route path="/exchange" element={
            <ProtectedRoute>
              <DashboardLayout><ExchangePage /></DashboardLayout>
            </ProtectedRoute>
          } />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
