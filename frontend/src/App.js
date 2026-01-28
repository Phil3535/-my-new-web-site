import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation, Link } from 'react-router-dom';
import { 
  Bot, TrendingUp, Settings, LogOut, Menu, X, ChevronRight, 
  Zap, Shield, BarChart3, Play, Pause, Trash2, Plus, 
  DollarSign, Activity, Clock, Check, AlertCircle, Loader2,
  ArrowUpRight, ArrowDownRight, Wallet, Link2, Unlink,
  Globe, Image, Gamepad2, Building2, Coins, Trophy, ExternalLink,
  PieChart, TrendingDown, Layers, Anchor, Newspaper, Gauge,
  Calculator, Users, Bell, GraduationCap, Gift, Sun, Moon,
  Copy, Eye, Star, Flame, Target, BookOpen, Award,
  LayoutDashboard, CreditCard, UserCheck, Server, TrendingUp as Growth
} from 'lucide-react';
import './App.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Theme Context
const ThemeContext = createContext();

const useTheme = () => useContext(ThemeContext);

const ThemeProvider = ({ children }) => {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark');
  
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }, [theme]);
  
  const toggleTheme = () => setTheme(prev => prev === 'dark' ? 'light' : 'dark');
  
  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
};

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
    { path: '/portfolio', icon: PieChart, label: 'Portfolio' },
    { path: '/bots', icon: Bot, label: 'Trading Bots' },
    { path: '/whale-tracker', icon: Anchor, label: 'Whale Tracker' },
    { path: '/news', icon: Newspaper, label: 'News Feed' },
    { path: '/fear-greed', icon: Gauge, label: 'Fear & Greed' },
    { path: '/social', icon: Users, label: 'Copy Trading' },
    { path: '/tax', icon: Calculator, label: 'Tax Calculator' },
    { path: '/alerts', icon: Bell, label: 'Alerts' },
    { path: '/web3', icon: Globe, label: 'Web3 Hub' },
    { path: '/nft', icon: Image, label: 'NFT Gallery' },
    { path: '/gamefi', icon: Gamepad2, label: 'GameFi' },
    { path: '/rwa', icon: Building2, label: 'RWA Assets' },
    { path: '/learn', icon: GraduationCap, label: 'Learn' },
    { path: '/referral', icon: Gift, label: 'Referrals' },
    { path: '/admin', icon: LayoutDashboard, label: 'Admin' },
    { path: '/settings', icon: Settings, label: 'Settings' },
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
          <div className="header-actions">
            <ThemeToggle />
          </div>
        </header>
        <div className="content-area">
          {children}
        </div>
      </main>
    </div>
  );
};

// Theme Toggle Component
const ThemeToggle = () => {
  const { theme, toggleTheme } = useTheme();
  
  return (
    <button className="theme-toggle" onClick={toggleTheme} data-testid="theme-toggle">
      {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
    </button>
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

// ============== PORTFOLIO AGGREGATOR PAGE ==============
const PortfolioPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => {
    fetchPortfolio();
  }, []);

  const fetchPortfolio = async () => {
    try {
      const res = await fetch(`${API_URL}/api/portfolio/aggregate`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        setData(await res.json());
      }
    } catch (err) {
      console.error('Portfolio fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  const maxValue = data ? Math.max(...data.breakdown.map(b => b.value)) : 0;

  return (
    <div className="portfolio-page" data-testid="portfolio-page">
      <div className="page-header">
        <h2>Portfolio Overview</h2>
        <span className="subtitle">Your complete crypto wealth at a glance</span>
      </div>

      {/* Total Value Card */}
      <div className="total-value-card">
        <div className="total-value-main">
          <span className="label">Total Portfolio Value</span>
          <span className="value">${data?.total_value?.toLocaleString()}</span>
          <div className={`change ${data?.profit_percent >= 0 ? 'positive' : 'negative'}`}>
            {data?.profit_percent >= 0 ? <ArrowUpRight size={18} /> : <ArrowDownRight size={18} />}
            <span>${data?.total_profit?.toLocaleString()}</span>
            <span>({data?.profit_percent}%)</span>
          </div>
        </div>
        <div className="total-value-chart">
          {data?.performance_history?.map((point, i) => (
            <div 
              key={i} 
              className="chart-bar" 
              style={{ height: `${(point.value / data.total_value) * 100}%` }}
              title={`${point.date}: $${point.value.toLocaleString()}`}
            />
          ))}
        </div>
      </div>

      {/* Quick Stats */}
      <div className="quick-stats">
        <div className="quick-stat">
          <Bot size={20} />
          <span className="stat-value">{data?.summary?.active_bots || 0}</span>
          <span className="stat-label">Active Bots</span>
        </div>
        <div className="quick-stat">
          <Globe size={20} />
          <span className="stat-value">{data?.summary?.defi_positions || 0}</span>
          <span className="stat-label">DeFi Positions</span>
        </div>
        <div className="quick-stat">
          <Image size={20} />
          <span className="stat-value">{data?.summary?.nft_owned || 0}</span>
          <span className="stat-label">NFTs Owned</span>
        </div>
        <div className="quick-stat">
          <Gamepad2 size={20} />
          <span className="stat-value">{data?.summary?.games_played || 0}</span>
          <span className="stat-label">Games Active</span>
        </div>
        <div className="quick-stat">
          <Building2 size={20} />
          <span className="stat-value">{data?.summary?.rwa_holdings || 0}</span>
          <span className="stat-label">RWA Holdings</span>
        </div>
      </div>

      {/* Portfolio Breakdown */}
      <div className="section">
        <h3><Layers size={20} /> Portfolio Breakdown</h3>
        <div className="breakdown-grid">
          {data?.breakdown?.map((item, i) => (
            <div key={i} className="breakdown-card" style={{ borderLeftColor: item.color }}>
              <div className="breakdown-header">
                <span className="icon">{item.icon}</span>
                <div className="info">
                  <span className="category">{item.category}</span>
                  <span className="items">{item.items} {item.items === 1 ? 'item' : 'items'}</span>
                </div>
              </div>
              <div className="breakdown-value">
                <span className="value">${item.value.toLocaleString()}</span>
                {item.profit > 0 && (
                  <span className="profit">+${item.profit.toLocaleString()}</span>
                )}
              </div>
              <div className="breakdown-bar">
                <div 
                  className="bar-fill" 
                  style={{ 
                    width: `${(item.value / maxValue) * 100}%`,
                    backgroundColor: item.color 
                  }} 
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Allocation Pie */}
      <div className="allocation-section">
        <h3><PieChart size={20} /> Asset Allocation</h3>
        <div className="allocation-visual">
          <div className="pie-chart">
            {data?.breakdown?.map((item, i) => {
              const percentage = (item.value / data.total_value) * 100;
              const rotation = data.breakdown.slice(0, i).reduce((acc, b) => acc + (b.value / data.total_value) * 360, 0);
              return (
                <div 
                  key={i}
                  className="pie-segment"
                  style={{
                    '--percentage': percentage,
                    '--rotation': rotation,
                    '--color': item.color
                  }}
                />
              );
            })}
            <div className="pie-center">
              <span className="pie-total">${(data?.total_value / 1000).toFixed(1)}K</span>
              <span className="pie-label">Total</span>
            </div>
          </div>
          <div className="allocation-legend">
            {data?.breakdown?.map((item, i) => (
              <div key={i} className="legend-item">
                <span className="legend-color" style={{ backgroundColor: item.color }} />
                <span className="legend-name">{item.category}</span>
                <span className="legend-percent">{((item.value / data.total_value) * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="section">
        <h3><Activity size={20} /> Recent Activity</h3>
        <div className="activity-list">
          {data?.recent_activity?.map((activity, i) => (
            <div key={i} className="activity-item">
              <div className={`activity-icon ${activity.type}`}>
                {activity.type === 'defi_yield' && <Globe size={16} />}
                {activity.type === 'bot_trade' && <Bot size={16} />}
                {activity.type === 'nft_sale' && <Image size={16} />}
                {activity.type === 'gamefi' && <Gamepad2 size={16} />}
                {activity.type === 'rwa_dividend' && <Building2 size={16} />}
              </div>
              <div className="activity-info">
                <span className="activity-desc">{activity.description}</span>
                <span className="activity-time">{activity.time}</span>
              </div>
              <span className="activity-value">+${activity.value.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== WEB3 HUB PAGE ==============
const Web3Page = () => {
  const [protocols, setProtocols] = useState([]);
  const [portfolio, setPortfolio] = useState(null);
  const [wallets, setWallets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [walletAddress, setWalletAddress] = useState('');
  const [connecting, setConnecting] = useState(false);
  const { token } = useAuth();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [protocolsRes, portfolioRes, walletsRes] = await Promise.all([
        fetch(`${API_URL}/api/web3/protocols`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/web3/portfolio`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/web3/wallet/status`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      
      if (protocolsRes.ok) setProtocols((await protocolsRes.json()).protocols);
      if (portfolioRes.ok) setPortfolio(await portfolioRes.json());
      if (walletsRes.ok) setWallets((await walletsRes.json()).wallets);
    } catch (err) {
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const connectWallet = async () => {
    if (!walletAddress) return;
    setConnecting(true);
    try {
      await apiRequest(`${API_URL}/api/web3/wallet/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ address: walletAddress, chain: 'ethereum' })
      });
      setWalletAddress('');
      fetchData();
    } catch (err) {
      alert(err.message);
    } finally {
      setConnecting(false);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="web3-page" data-testid="web3-page">
      <div className="page-header">
        <h2>Web3 Hub</h2>
        <div className="wallet-connect-inline">
          <input
            type="text"
            placeholder="Enter wallet address (0x...)"
            value={walletAddress}
            onChange={(e) => setWalletAddress(e.target.value)}
            data-testid="wallet-address-input"
          />
          <button className="btn-primary" onClick={connectWallet} disabled={connecting}>
            {connecting ? <Loader2 className="animate-spin" size={18} /> : <><Link2 size={18} /> Connect</>}
          </button>
        </div>
      </div>

      {wallets.length > 0 && (
        <div className="connected-wallets">
          {wallets.map((w, i) => (
            <div key={i} className="wallet-badge">
              <Wallet size={14} />
              <span>{w.address.slice(0, 6)}...{w.address.slice(-4)}</span>
              <span className="chain-badge">{w.chain}</span>
            </div>
          ))}
        </div>
      )}

      {portfolio && (
        <div className="portfolio-summary">
          <div className="summary-card highlight">
            <span className="label">Total DeFi Value</span>
            <span className="value">${portfolio.total_value?.toLocaleString()}</span>
          </div>
          <div className="summary-card">
            <span className="label">Total Earned</span>
            <span className="value positive">+${portfolio.total_earned?.toLocaleString()}</span>
          </div>
        </div>
      )}

      {portfolio?.positions && (
        <div className="section">
          <h3>Your DeFi Positions</h3>
          <div className="positions-grid">
            {portfolio.positions.map((pos, i) => (
              <div key={i} className="position-card">
                <div className="position-header">
                  <span className="protocol">{pos.protocol}</span>
                  <span className="apy">{pos.apy}% APY</span>
                </div>
                <div className="position-details">
                  <div className="detail"><span>Asset</span><span>{pos.asset}</span></div>
                  <div className="detail"><span>Deposited</span><span>${pos.deposited.toLocaleString()}</span></div>
                  <div className="detail"><span>Earned</span><span className="positive">+${pos.earned.toFixed(2)}</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="section">
        <h3>Top DeFi Protocols</h3>
        <div className="protocols-grid">
          {protocols.map((protocol) => (
            <div key={protocol.id} className="protocol-card" data-testid={`protocol-${protocol.id}`}>
              <div className="protocol-icon">{protocol.logo}</div>
              <div className="protocol-info">
                <h4>{protocol.name}</h4>
                <span className="chain-tag">{protocol.chain}</span>
              </div>
              <div className="protocol-stats">
                <div className="stat"><span>TVL</span><span>${(protocol.tvl / 1e9).toFixed(2)}B</span></div>
                <div className="stat"><span>APY</span><span className="highlight">{protocol.apy}%</span></div>
              </div>
              <span className="category-badge">{protocol.category}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== NFT GALLERY PAGE ==============
const NFTPage = () => {
  const [collections, setCollections] = useState([]);
  const [portfolio, setPortfolio] = useState(null);
  const [marketStats, setMarketStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [collectionsRes, portfolioRes, statsRes] = await Promise.all([
        fetch(`${API_URL}/api/nft/trending`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/nft/portfolio`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/nft/market-stats`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      
      if (collectionsRes.ok) setCollections((await collectionsRes.json()).collections);
      if (portfolioRes.ok) setPortfolio(await portfolioRes.json());
      if (statsRes.ok) setMarketStats(await statsRes.json());
    } catch (err) {
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="nft-page" data-testid="nft-page">
      <div className="page-header">
        <h2>NFT Gallery</h2>
      </div>

      {marketStats && (
        <div className="market-stats-bar">
          <div className="market-stat">
            <span className="label">24h Volume</span>
            <span className="value">{marketStats.total_volume_24h.toLocaleString()} ETH</span>
          </div>
          <div className="market-stat">
            <span className="label">24h Sales</span>
            <span className="value">{marketStats.total_sales_24h.toLocaleString()}</span>
          </div>
          <div className="market-stat">
            <span className="label">Avg Price</span>
            <span className="value">{marketStats.avg_sale_price} ETH</span>
          </div>
          <div className="market-stat">
            <span className="label">Market</span>
            <span className={`value trend ${marketStats.market_trend}`}>{marketStats.market_trend}</span>
          </div>
        </div>
      )}

      {portfolio && (
        <div className="section">
          <h3>Your NFTs ({portfolio.total_nfts})</h3>
          <div className="nft-portfolio-value">
            <span>Portfolio Value:</span>
            <span className="value">{portfolio.total_value} ETH</span>
          </div>
          <div className="nfts-grid">
            {portfolio.nfts?.map((nft, i) => (
              <div key={i} className="nft-card owned">
                <div className="nft-image">{nft.image}</div>
                <div className="nft-info">
                  <h4>{nft.collection}</h4>
                  <span className="token-id">{nft.token_id}</span>
                </div>
                <div className="nft-stats">
                  <div className="stat"><span>Floor</span><span>{nft.floor} ETH</span></div>
                  <div className="stat"><span>Rarity</span><span>#{nft.rarity_rank}</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="section">
        <h3>Trending Collections</h3>
        <div className="collections-table">
          <div className="table-header">
            <span>Collection</span>
            <span>Floor</span>
            <span>24h Volume</span>
            <span>Items</span>
            <span>Owners</span>
          </div>
          {collections.map((col, i) => (
            <div key={col.id} className="table-row" data-testid={`collection-${col.id}`}>
              <div className="collection-info">
                <span className="rank">#{i + 1}</span>
                <span className="icon">{col.image}</span>
                <span className="name">{col.name}</span>
                <span className="chain-badge small">{col.chain}</span>
              </div>
              <span className="floor">{col.floor} ETH</span>
              <span className="volume">{col.volume_24h} ETH</span>
              <span>{col.items.toLocaleString()}</span>
              <span>{col.owners.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== GAMEFI PAGE ==============
const GameFiPage = () => {
  const [projects, setProjects] = useState([]);
  const [earnings, setEarnings] = useState(null);
  const [leaderboard, setLeaderboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [projectsRes, earningsRes, leaderboardRes] = await Promise.all([
        fetch(`${API_URL}/api/gamefi/projects`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/gamefi/earnings`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/gamefi/leaderboard`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      
      if (projectsRes.ok) setProjects((await projectsRes.json()).projects);
      if (earningsRes.ok) setEarnings(await earningsRes.json());
      if (leaderboardRes.ok) setLeaderboard(await leaderboardRes.json());
    } catch (err) {
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="gamefi-page" data-testid="gamefi-page">
      <div className="page-header">
        <h2>GameFi Center</h2>
      </div>

      {earnings && (
        <div className="earnings-summary">
          <div className="summary-card highlight">
            <Coins size={24} />
            <div>
              <span className="label">Total Earnings</span>
              <span className="value">${earnings.total_earnings_usd?.toLocaleString()}</span>
            </div>
          </div>
          <div className="summary-card">
            <Clock size={24} />
            <div>
              <span className="label">Time Played</span>
              <span className="value">{earnings.total_hours}h</span>
            </div>
          </div>
          {leaderboard && (
            <div className="summary-card">
              <Trophy size={24} />
              <div>
                <span className="label">Your Rank</span>
                <span className="value">#{leaderboard.user_rank}</span>
              </div>
            </div>
          )}
        </div>
      )}

      {earnings?.games && (
        <div className="section">
          <h3>Your Gaming Earnings</h3>
          <div className="earnings-grid">
            {earnings.games.map((game, i) => (
              <div key={i} className="earnings-card">
                <div className="game-header">
                  <span className="game-name">{game.game}</span>
                  <span className="token-badge">{game.token}</span>
                </div>
                <div className="game-stats">
                  <div className="stat"><span>Earned</span><span>{game.earned.toLocaleString()} {game.token}</span></div>
                  <div className="stat"><span>Value</span><span className="positive">${game.value_usd.toFixed(2)}</span></div>
                  <div className="stat"><span>Hours</span><span>{game.hours_played}h</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="section">
        <h3>Top GameFi Projects</h3>
        <div className="gamefi-grid">
          {projects.map((project) => (
            <div key={project.id} className="gamefi-card" data-testid={`gamefi-${project.id}`}>
              <div className="project-header">
                <span className="logo">{project.logo}</span>
                <div className="project-info">
                  <h4>{project.name}</h4>
                  <span className="category-badge">{project.category}</span>
                </div>
              </div>
              <div className="project-token">
                <span className="token">{project.token}</span>
                <span className="price">${project.price}</span>
              </div>
              <div className="project-stats">
                <div className="stat"><span>Market Cap</span><span>${(project.market_cap / 1e6).toFixed(0)}M</span></div>
                <div className="stat"><span>24h Players</span><span>{(project.players_24h / 1000).toFixed(0)}K</span></div>
                <div className="stat"><span>Avg Earnings</span><span className="positive">${project.earnings_avg}/day</span></div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {leaderboard && (
        <div className="section">
          <h3>Top Earners Leaderboard</h3>
          <div className="leaderboard">
            {leaderboard.leaderboard.map((entry) => (
              <div key={entry.rank} className={`leaderboard-row ${entry.rank <= 3 ? 'top-3' : ''}`}>
                <span className={`rank rank-${entry.rank}`}>#{entry.rank}</span>
                <span className="player">{entry.player}</span>
                <span className="top-game">{entry.top_game}</span>
                <span className="earnings">${entry.earnings_usd.toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

// ============== RWA PAGE ==============
const RWAPage = () => {
  const [assets, setAssets] = useState([]);
  const [portfolio, setPortfolio] = useState(null);
  const [marketOverview, setMarketOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const { token } = useAuth();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [assetsRes, portfolioRes, overviewRes] = await Promise.all([
        fetch(`${API_URL}/api/rwa/assets`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/rwa/portfolio`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_URL}/api/rwa/market-overview`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      
      if (assetsRes.ok) setAssets((await assetsRes.json()).assets);
      if (portfolioRes.ok) setPortfolio(await portfolioRes.json());
      if (overviewRes.ok) setMarketOverview(await overviewRes.json());
    } catch (err) {
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const filteredAssets = selectedCategory === 'all' 
    ? assets 
    : assets.filter(a => a.type === selectedCategory);

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="rwa-page" data-testid="rwa-page">
      <div className="page-header">
        <h2>Real World Assets</h2>
      </div>

      {marketOverview && (
        <div className="market-overview">
          <div className="overview-stat">
            <span className="label">Total Market Cap</span>
            <span className="value">${(marketOverview.total_market_cap / 1e9).toFixed(2)}B</span>
          </div>
          <div className="overview-stat">
            <span className="label">Total Assets</span>
            <span className="value">{marketOverview.total_assets}</span>
          </div>
          <div className="overview-stat">
            <span className="label">Avg Yield</span>
            <span className="value highlight">{marketOverview.avg_yield}%</span>
          </div>
        </div>
      )}

      {portfolio && (
        <div className="portfolio-section">
          <h3>Your RWA Portfolio</h3>
          <div className="portfolio-stats">
            <div className="stat-card">
              <span className="label">Total Value</span>
              <span className="value">${portfolio.total_value?.toLocaleString()}</span>
            </div>
            <div className="stat-card">
              <span className="label">Yield Earned</span>
              <span className="value positive">+${portfolio.total_yield?.toLocaleString()}</span>
            </div>
          </div>
          <div className="holdings-grid">
            {portfolio.holdings?.map((holding, i) => (
              <div key={i} className="holding-card">
                <span className="icon">{holding.icon}</span>
                <div className="holding-info">
                  <h4>{holding.asset}</h4>
                  <span className="tokens">{holding.tokens} tokens</span>
                </div>
                <div className="holding-value">
                  <span className="value">${holding.value.toLocaleString()}</span>
                  <span className="yield">+${holding.yield_earned.toFixed(2)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="section">
        <div className="section-header">
          <h3>Available Assets</h3>
          <div className="category-filters">
            <button 
              className={selectedCategory === 'all' ? 'active' : ''} 
              onClick={() => setSelectedCategory('all')}
            >All</button>
            {marketOverview?.categories?.map(cat => (
              <button 
                key={cat.name}
                className={selectedCategory === cat.name ? 'active' : ''} 
                onClick={() => setSelectedCategory(cat.name)}
              >{cat.name}</button>
            ))}
          </div>
        </div>
        <div className="assets-grid">
          {filteredAssets.map((asset) => (
            <div key={asset.id} className="asset-card" data-testid={`rwa-${asset.id}`}>
              <div className="asset-header">
                <span className="icon">{asset.icon}</span>
                <div className="asset-info">
                  <h4>{asset.name}</h4>
                  <span className="type-badge">{asset.type}</span>
                </div>
              </div>
              <div className="asset-token">
                <span className="token">${asset.token}</span>
                <span className="price">${asset.price}</span>
              </div>
              <div className="asset-stats">
                <div className="stat"><span>Yield</span><span className="highlight">{asset.yield}%</span></div>
                <div className="stat"><span>Min Investment</span><span>${asset.min_investment}</span></div>
                <div className="stat"><span>Total Value</span><span>${(asset.total_value / 1e6).toFixed(0)}M</span></div>
              </div>
              <button className="btn-primary btn-sm">Invest <ExternalLink size={14} /></button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== WHALE TRACKER PAGE ==============
const WhaleTrackerPage = () => {
  const [movements, setMovements] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/whale/movements`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setMovements(data.movements);
        setStats(data.stats);
      }
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="whale-page" data-testid="whale-page">
      <div className="page-header"><h2>🐋 Whale Tracker</h2></div>
      
      {stats && (
        <div className="whale-stats">
          <div className="whale-stat"><span className="label">24h Volume</span><span className="value">${(stats.total_volume_24h / 1e6).toFixed(0)}M</span></div>
          <div className="whale-stat buy"><span className="label">Buy Volume</span><span className="value">${(stats.buy_volume / 1e6).toFixed(0)}M</span></div>
          <div className="whale-stat sell"><span className="label">Sell Volume</span><span className="value">${(stats.sell_volume / 1e6).toFixed(0)}M</span></div>
          <div className="whale-stat"><span className="label">Most Active</span><span className="value">{stats.most_active_token}</span></div>
        </div>
      )}

      <div className="movements-list">
        {movements.map((m) => (
          <div key={m.id} className={`movement-card ${m.action}`}>
            <div className="movement-icon">{m.action === 'buy' ? '🟢' : m.action === 'sell' ? '🔴' : '🔵'}</div>
            <div className="movement-info">
              <div className="movement-header">
                <span className="wallet">{m.wallet}</span>
                <span className="label-tag">{m.label}</span>
              </div>
              <div className="movement-details">
                <span className={`action ${m.action}`}>{m.action.toUpperCase()}</span>
                <span className="amount">{m.amount.toLocaleString()} {m.token}</span>
                <span className="exchange">on {m.exchange}</span>
              </div>
            </div>
            <div className="movement-value">
              <span className="usd">${(m.value_usd / 1e6).toFixed(1)}M</span>
              <span className="time">{m.time}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ============== NEWS FEED PAGE ==============
const NewsFeedPage = () => {
  const [news, setNews] = useState([]);
  const [sentiment, setSentiment] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/news/feed`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setNews(data.news);
        setSentiment(data.overall_sentiment);
      }
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="news-page" data-testid="news-page">
      <div className="page-header"><h2>📰 AI News Feed</h2></div>
      
      {sentiment && (
        <div className="sentiment-bar">
          <div className="sentiment-label">
            <Flame size={20} />
            <span>Market Sentiment:</span>
            <span className={`sentiment-value ${sentiment.score > 0 ? 'bullish' : 'bearish'}`}>{sentiment.label}</span>
          </div>
          <div className="sentiment-counts">
            <span className="bullish">🟢 {sentiment.bullish_count} Bullish</span>
            <span className="bearish">🔴 {sentiment.bearish_count} Bearish</span>
            <span className="neutral">⚪ {sentiment.neutral_count} Neutral</span>
          </div>
        </div>
      )}

      <div className="news-grid">
        {news.map((article) => (
          <div key={article.id} className="news-card">
            <div className="news-header">
              <span className="category-tag">{article.category}</span>
              <span className={`sentiment-badge ${article.sentiment}`}>
                {article.sentiment === 'bullish' ? '🟢' : article.sentiment === 'bearish' ? '🔴' : '⚪'}
                {(article.score * 100).toFixed(0)}%
              </span>
            </div>
            <h3>{article.title}</h3>
            <div className="news-footer">
              <span className="source">{article.source}</span>
              <span className="time">{article.time}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ============== FEAR & GREED PAGE ==============
const FearGreedPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/market/fear-greed`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) setData(await res.json());
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  const getGaugeColor = (value) => {
    if (value < 20) return '#ef4444';
    if (value < 40) return '#f97316';
    if (value < 60) return '#eab308';
    if (value < 80) return '#84cc16';
    return '#22c55e';
  };

  return (
    <div className="fear-greed-page" data-testid="fear-greed-page">
      <div className="page-header"><h2>📊 Fear & Greed Index</h2></div>
      
      <div className="gauge-section">
        <div className="gauge-container">
          <div className="gauge" style={{ '--value': data?.current?.value, '--color': getGaugeColor(data?.current?.value) }}>
            <div className="gauge-fill"></div>
            <div className="gauge-center">
              <span className="gauge-value">{data?.current?.value}</span>
              <span className="gauge-label">{data?.current?.label}</span>
            </div>
          </div>
          <div className="gauge-labels">
            <span>Extreme Fear</span>
            <span>Fear</span>
            <span>Neutral</span>
            <span>Greed</span>
            <span>Extreme Greed</span>
          </div>
        </div>
        <p className="gauge-description">{data?.current?.description}</p>
      </div>

      <div className="section">
        <h3>Contributing Factors</h3>
        <div className="factors-grid">
          {data?.factors?.map((factor, i) => (
            <div key={i} className="factor-card">
              <span className="factor-name">{factor.name}</span>
              <div className="factor-bar">
                <div className="factor-fill" style={{ width: `${factor.value}%`, background: getGaugeColor(factor.value) }}></div>
              </div>
              <span className="factor-value">{factor.value}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="section">
        <h3>30-Day History</h3>
        <div className="history-chart">
          {data?.history?.map((point, i) => (
            <div key={i} className="history-bar" style={{ height: `${point.value}%`, background: getGaugeColor(point.value) }} title={`${point.date}: ${point.value}`}></div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== SOCIAL/COPY TRADING PAGE ==============
const SocialTradingPage = () => {
  const [traders, setTraders] = useState([]);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/social/top-traders`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) setTraders((await res.json()).traders);
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="social-page" data-testid="social-page">
      <div className="page-header"><h2>👥 Copy Trading</h2></div>
      
      <div className="traders-grid">
        {traders.map((trader) => (
          <div key={trader.id} className="trader-card">
            <div className="trader-header">
              <span className="trader-avatar">{trader.avatar}</span>
              <div className="trader-info">
                <span className="trader-name">{trader.username} {trader.verified && <Star size={14} className="verified" />}</span>
                <span className="trader-strategy">{trader.strategy}</span>
              </div>
            </div>
            <div className="trader-stats">
              <div className="stat"><span className="label">30d ROI</span><span className="value positive">+{trader.roi_30d}%</span></div>
              <div className="stat"><span className="label">All-time</span><span className="value positive">+{trader.roi_all}%</span></div>
              <div className="stat"><span className="label">Win Rate</span><span className="value">{trader.win_rate}%</span></div>
              <div className="stat"><span className="label">Followers</span><span className="value">{(trader.followers / 1000).toFixed(1)}K</span></div>
            </div>
            <button className="btn-primary btn-block"><Copy size={16} /> Copy Trader</button>
          </div>
        ))}
      </div>
    </div>
  );
};

// ============== TAX CALCULATOR PAGE ==============
const TaxCalculatorPage = () => {
  const [taxData, setTaxData] = useState(null);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/tax/summary`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) setTaxData(await res.json());
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="tax-page" data-testid="tax-page">
      <div className="page-header">
        <h2>💰 Tax Calculator</h2>
        <button className="btn-primary"><ExternalLink size={16} /> Export Report</button>
      </div>
      
      <div className="tax-summary">
        <div className="tax-card highlight">
          <span className="label">Net Capital Gain</span>
          <span className="value">${taxData?.net_gain?.toLocaleString()}</span>
        </div>
        <div className="tax-card">
          <span className="label">Estimated Tax</span>
          <span className="value negative">${taxData?.estimated_tax?.toLocaleString()}</span>
        </div>
        <div className="tax-card">
          <span className="label">Short-term Gains</span>
          <span className="value">${taxData?.short_term_gains?.toLocaleString()}</span>
        </div>
        <div className="tax-card">
          <span className="label">Long-term Gains</span>
          <span className="value">${taxData?.long_term_gains?.toLocaleString()}</span>
        </div>
      </div>

      <div className="section">
        <h3>Transaction History</h3>
        <div className="transactions-table">
          <div className="table-header">
            <span>Date</span><span>Asset</span><span>Amount</span><span>Proceeds</span><span>Cost Basis</span><span>Gain/Loss</span><span>Term</span>
          </div>
          {taxData?.transactions?.map((tx, i) => (
            <div key={i} className="table-row">
              <span>{tx.date}</span>
              <span>{tx.asset}</span>
              <span>{tx.amount}</span>
              <span>${tx.proceeds.toLocaleString()}</span>
              <span>${tx.cost_basis.toLocaleString()}</span>
              <span className={tx.gain >= 0 ? 'positive' : 'negative'}>${tx.gain.toLocaleString()}</span>
              <span className="term-badge">{tx.term}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== ALERTS PAGE ==============
const AlertsPage = () => {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/alerts/list`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) setAlerts((await res.json()).alerts);
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="alerts-page" data-testid="alerts-page">
      <div className="page-header">
        <h2>🔔 Smart Alerts</h2>
        <button className="btn-primary" onClick={() => setShowCreate(true)}><Plus size={18} /> New Alert</button>
      </div>

      <div className="alerts-grid">
        {alerts.map((alert) => (
          <div key={alert.id} className={`alert-card ${alert.triggered ? 'triggered' : ''}`}>
            <div className="alert-icon">
              {alert.type === 'price' ? <Target size={20} /> : alert.type === 'whale' ? <Anchor size={20} /> : <Bell size={20} />}
            </div>
            <div className="alert-info">
              <span className="alert-type">{alert.type.toUpperCase()} Alert</span>
              <span className="alert-condition">{alert.asset} {alert.condition} ${alert.value.toLocaleString()}</span>
            </div>
            <div className={`alert-status ${alert.active ? 'active' : 'inactive'}`}>
              {alert.triggered ? '✓ Triggered' : alert.active ? 'Active' : 'Inactive'}
            </div>
          </div>
        ))}
      </div>

      {showCreate && (
        <div className="modal-overlay" onClick={() => setShowCreate(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header"><h2>Create Alert</h2><button className="close-btn" onClick={() => setShowCreate(false)}><X size={24} /></button></div>
            <div className="modal-body">
              <p>Alert creation form would go here...</p>
              <button className="btn-primary btn-block" onClick={() => setShowCreate(false)}>Create Alert</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ============== LEARNING CENTER PAGE ==============
const LearnPage = () => {
  const [content, setContent] = useState([]);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/learn/content`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setContent(data.content);
        setProgress(data.progress);
      }
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  const filteredContent = filter === 'all' ? content : content.filter(c => c.category === filter);

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="learn-page" data-testid="learn-page">
      <div className="page-header"><h2>🎓 Learning Center</h2></div>

      {progress && (
        <div className="progress-card">
          <div className="progress-info">
            <span className="progress-text">{progress.completed} of {progress.total} completed</span>
            <span className="progress-percent">{progress.percentage}%</span>
          </div>
          <div className="progress-bar"><div className="progress-fill" style={{ width: `${progress.percentage}%` }}></div></div>
        </div>
      )}

      <div className="filter-tabs">
        <button className={filter === 'all' ? 'active' : ''} onClick={() => setFilter('all')}>All</button>
        <button className={filter === 'Beginner' ? 'active' : ''} onClick={() => setFilter('Beginner')}>Beginner</button>
        <button className={filter === 'Intermediate' ? 'active' : ''} onClick={() => setFilter('Intermediate')}>Intermediate</button>
        <button className={filter === 'Advanced' ? 'active' : ''} onClick={() => setFilter('Advanced')}>Advanced</button>
      </div>

      <div className="content-grid">
        {filteredContent.map((item) => (
          <div key={item.id} className={`content-card ${item.completed ? 'completed' : ''}`}>
            <span className="content-icon">{item.icon}</span>
            <div className="content-info">
              <h4>{item.title}</h4>
              <div className="content-meta">
                <span className="category">{item.category}</span>
                <span className="duration">{item.duration}</span>
                <span className="type">{item.type}</span>
              </div>
            </div>
            {item.completed ? <Check size={20} className="completed-icon" /> : <ChevronRight size={20} />}
          </div>
        ))}
      </div>
    </div>
  );
};

// ============== REFERRAL PAGE ==============
const ReferralPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const { token } = useAuth();

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const res = await fetch(`${API_URL}/api/referral/stats`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) setData(await res.json());
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  const copyLink = () => {
    navigator.clipboard.writeText(data?.referral_link);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) return <div className="loading"><Loader2 className="animate-spin" size={32} /></div>;

  return (
    <div className="referral-page" data-testid="referral-page">
      <div className="page-header"><h2>🎁 Referral Program</h2></div>

      <div className="referral-hero">
        <h3>Invite Friends, Earn Rewards!</h3>
        <p>Earn up to 25% commission on every referral's subscription.</p>
        <div className="referral-link-box">
          <input type="text" readOnly value={data?.referral_link} />
          <button className="btn-primary" onClick={copyLink}>{copied ? <Check size={18} /> : <Copy size={18} />} {copied ? 'Copied!' : 'Copy'}</button>
        </div>
        <span className="referral-code">Your Code: <strong>{data?.referral_code}</strong></span>
      </div>

      <div className="referral-stats">
        <div className="ref-stat"><Gift size={24} /><div><span className="value">{data?.total_referrals}</span><span className="label">Total Referrals</span></div></div>
        <div className="ref-stat"><Users size={24} /><div><span className="value">{data?.active_referrals}</span><span className="label">Active</span></div></div>
        <div className="ref-stat"><DollarSign size={24} /><div><span className="value">${data?.total_earned}</span><span className="label">Earned</span></div></div>
        <div className="ref-stat"><Award size={24} /><div><span className="value">{data?.tier}</span><span className="label">Current Tier</span></div></div>
      </div>

      <div className="section">
        <h3>Reward Tiers</h3>
        <div className="tiers-grid">
          {data?.rewards_structure?.map((tier, i) => (
            <div key={i} className={`tier-card ${data?.tier === tier.tier ? 'current' : ''}`}>
              <span className="tier-name">{tier.tier}</span>
              <span className="tier-referrals">{tier.referrals} referrals</span>
              <span className="tier-commission">{tier.commission}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="section">
        <h3>Recent Referrals</h3>
        <div className="referrals-list">
          {data?.recent_referrals?.map((ref, i) => (
            <div key={i} className="referral-item">
              <span className="ref-user">{ref.username}</span>
              <span className="ref-date">{ref.date}</span>
              <span className={`ref-status ${ref.status}`}>{ref.status}</span>
              <span className="ref-earned">${ref.earned}</span>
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
          <Route path="/dashboard" element={<ProtectedRoute><DashboardLayout><DashboardPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/portfolio" element={<ProtectedRoute><DashboardLayout><PortfolioPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/bots" element={<ProtectedRoute><DashboardLayout><BotsPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/exchange" element={<ProtectedRoute><DashboardLayout><ExchangePage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/whale-tracker" element={<ProtectedRoute><DashboardLayout><WhaleTrackerPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/news" element={<ProtectedRoute><DashboardLayout><NewsFeedPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/fear-greed" element={<ProtectedRoute><DashboardLayout><FearGreedPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/social" element={<ProtectedRoute><DashboardLayout><SocialTradingPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/tax" element={<ProtectedRoute><DashboardLayout><TaxCalculatorPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/alerts" element={<ProtectedRoute><DashboardLayout><AlertsPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/web3" element={<ProtectedRoute><DashboardLayout><Web3Page /></DashboardLayout></ProtectedRoute>} />
          <Route path="/nft" element={<ProtectedRoute><DashboardLayout><NFTPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/gamefi" element={<ProtectedRoute><DashboardLayout><GameFiPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/rwa" element={<ProtectedRoute><DashboardLayout><RWAPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/learn" element={<ProtectedRoute><DashboardLayout><LearnPage /></DashboardLayout></ProtectedRoute>} />
          <Route path="/referral" element={<ProtectedRoute><DashboardLayout><ReferralPage /></DashboardLayout></ProtectedRoute>} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
