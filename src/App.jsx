
import { useState } from 'react'
import {
  LayoutDashboard,
  Zap,
  ChartNoAxesCombined,
  Lightbulb,
  Settings,
  Bell,
  Search,
  TrendingUp,
  TrendingDown,
  Leaf,
  BatteryCharging,
  Home,
  CalendarDays,
  ArrowUpRight,
  Menu,
  User,
  Monitor,
  Save,
  X
} from 'lucide-react'

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts'

import './App.css'

const energyData = [
  { day: 'Mon', usage: 32 },
  { day: 'Tue', usage: 45 },
  { day: 'Wed', usage: 38 },
  { day: 'Thu', usage: 55 },
  { day: 'Fri', usage: 42 },
  { day: 'Sat', usage: 65 },
  { day: 'Sun', usage: 48 }
]

function EnergyAnalytics() {
  const [period, setPeriod] = useState('Weekly')

  const analyticsData = {
    Daily: [
      { day: '6 AM', usage: 4 },
      { day: '9 AM', usage: 8 },
      { day: '12 PM', usage: 15 },
      { day: '3 PM', usage: 12 },
      { day: '6 PM', usage: 18 },
      { day: '9 PM', usage: 10 }
    ],
    Weekly: [
      { day: 'Mon', usage: 32 },
      { day: 'Tue', usage: 45 },
      { day: 'Wed', usage: 38 },
      { day: 'Thu', usage: 55 },
      { day: 'Fri', usage: 42 },
      { day: 'Sat', usage: 65 },
      { day: 'Sun', usage: 48 }
    ],
    Monthly: [
      { day: 'Week 1', usage: 180 },
      { day: 'Week 2', usage: 220 },
      { day: 'Week 3', usage: 195 },
      { day: 'Week 4', usage: 250 }
    ]
  }

  const appliances = [
    { name: 'Air Conditioner', usage: 95, percent: 35 },
    { name: 'Refrigerator', usage: 65, percent: 24 },
    { name: 'Washing Machine', usage: 45, percent: 17 },
    { name: 'Lighting', usage: 35, percent: 13 },
    { name: 'Others', usage: 30, percent: 11 }
  ]

  return (
    <div className="dashboard analytics-page">

      <section className="welcome-section">
        <div>
          <p className="welcome-tag">ENERGY INSIGHTS</p>
          <h1>Energy Analytics 📊</h1>
          <p>Understand your electricity consumption patterns.</p>
        </div>
      </section>

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon purple"><Zap /></div>
          <p>Total Consumption</p>
          <h2>325 <small>kWh</small></h2>
          <span className="stat-description">Selected period</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange"><BatteryCharging /></div>
          <p>Electricity Cost</p>
          <h2>₹2,450</h2>
          <span className="stat-description">Estimated cost</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green"><Leaf /></div>
          <p>Energy Saved</p>
          <h2>48 <small>kWh</small></h2>
          <span className="stat-description">Energy reduction</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue"><TrendingUp /></div>
          <p>Average Usage</p>
          <h2>46 <small>kWh</small></h2>
          <span className="stat-description">Average daily usage</span>
        </div>
      </section>

      <section className="panel chart-panel">
        <div className="panel-header">
          <div>
            <h3>Consumption Trends</h3>
            <p>Track your electricity usage over time</p>
          </div>

          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            className="analytics-select"
          >
            <option>Daily</option>
            <option>Weekly</option>
            <option>Monthly</option>
          </select>
        </div>

        <div className="chart-total">
          <h2>{period === 'Daily' ? '67' : period === 'Weekly' ? '325' : '845'} kWh</h2>
          <span>{period} consumption</span>
        </div>

        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={analyticsData[period]}>
              <defs>
                <linearGradient id="analyticsGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#159b61" stopOpacity={0.3} />
                  <stop offset="100%" stopColor="#159b61" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="4 4" vertical={false} />
              <XAxis dataKey="day" axisLine={false} tickLine={false} />
              <YAxis axisLine={false} tickLine={false} />
              <Tooltip />
              <Area
                type="monotone"
                dataKey="usage"
                stroke="#159b61"
                strokeWidth={3}
                fill="url(#analyticsGradient)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="panel appliance-panel">
        <div className="panel-header">
          <div>
            <h3>Appliance-wise Consumption</h3>
            <p>Estimated electricity usage by appliance</p>
          </div>
        </div>

        {appliances.map((item) => (
          <div className="appliance-item" key={item.name}>
            <div className="appliance-info">
              <strong>{item.name}</strong>
              <span>{item.usage} kWh ({item.percent}%)</span>
            </div>
            <div className="progress-bar">
              <div style={{ width: `${item.percent}%` }} />
            </div>
          </div>
        ))}
      </section>

    </div>
  )
}

function AIPredictions() {
  const [forecastPeriod, setForecastPeriod] = useState('7 Days')

  const forecastData = {
    '7 Days': [
      { day: 'Mon', actual: 32, predicted: 35 },
      { day: 'Tue', actual: 45, predicted: 42 },
      { day: 'Wed', actual: 38, predicted: 44 },
      { day: 'Thu', actual: 55, predicted: 51 },
      { day: 'Fri', actual: 42, predicted: 46 },
      { day: 'Sat', actual: 65, predicted: 60 },
      { day: 'Sun', actual: null, predicted: 52 }
    ],
    '14 Days': [
      { day: 'Day 1', actual: 32, predicted: 35 },
      { day: 'Day 2', actual: 45, predicted: 42 },
      { day: 'Day 3', actual: 38, predicted: 44 },
      { day: 'Day 4', actual: 55, predicted: 51 },
      { day: 'Day 5', actual: 42, predicted: 46 },
      { day: 'Day 6', actual: 65, predicted: 60 },
      { day: 'Day 7', actual: null, predicted: 52 },
      { day: 'Day 8', actual: null, predicted: 49 },
      { day: 'Day 9', actual: null, predicted: 55 },
      { day: 'Day 10', actual: null, predicted: 47 },
      { day: 'Day 11', actual: null, predicted: 58 },
      { day: 'Day 12', actual: null, predicted: 53 },
      { day: 'Day 13', actual: null, predicted: 50 },
      { day: 'Day 14', actual: null, predicted: 45 }
    ]
  }

  return (
    <div className="dashboard ai-page">

      <section className="welcome-section">
        <div>
          <p className="welcome-tag">ARTIFICIAL INTELLIGENCE</p>
          <h1>AI Energy Predictions 🤖</h1>
          <p>Explore predicted electricity usage and future energy costs.</p>
        </div>
        <div className="date-display">
          <Zap size={18} />
          ML Forecast
        </div>
      </section>

      <section className="prediction-banner">
        <div className="prediction-banner-icon">
          <TrendingUp size={28} />
        </div>
        <div>
          <h3>Smart Energy Forecast</h3>
          <p>
            View estimated energy consumption and plan your electricity usage
            efficiently.
          </p>
          <span>Demonstration predictions – ML model integration pending</span>
        </div>
      </section>

      <section className="stats-grid">

        <div className="stat-card">
          <div className="stat-icon purple"><Zap /></div>
          <p>Predicted Consumption</p>
          <h2>345 <small>kWh</small></h2>
          <span className="stat-description">Next 7 days (sample)</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange"><BatteryCharging /></div>
          <p>Estimated Electricity Bill</p>
          <h2>₹2,680</h2>
          <span className="stat-description">Forecast estimate</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green"><Leaf /></div>
          <p>Potential Energy Savings</p>
          <h2>52 <small>kWh</small></h2>
          <span className="stat-description">Illustrative estimate</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue"><ChartNoAxesCombined /></div>
          <p>Prediction Confidence</p>
          <h2>-- <small>%</small></h2>
          <span className="stat-description">Awaiting ML model</span>
        </div>

      </section>

      <section className="panel prediction-chart-panel">

        <div className="panel-header">
          <div>
            <h3>Actual vs Predicted Consumption</h3>
            <p>Compare historical usage with sample forecasts</p>
          </div>

          <select
            className="analytics-select"
            value={forecastPeriod}
            onChange={(e) => setForecastPeriod(e.target.value)}
          >
            <option>7 Days</option>
            <option>14 Days</option>
          </select>
        </div>

        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={forecastData[forecastPeriod]}>
              <CartesianGrid strokeDasharray="4 4" vertical={false} />
              <XAxis dataKey="day" axisLine={false} tickLine={false} />
              <YAxis axisLine={false} tickLine={false} />
              <Tooltip />
              <Area
                type="monotone"
                dataKey="actual"
                stroke="#159b61"
                strokeWidth={3}
                fill="#159b61"
                fillOpacity={0.12}
                connectNulls={false}
              />
              <Area
                type="monotone"
                dataKey="predicted"
                stroke="#8257d5"
                strokeWidth={3}
                strokeDasharray="6 4"
                fill="#8257d5"
                fillOpacity={0.08}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="prediction-legend">
          <span><i className="actual-dot" /> Actual Consumption</span>
          <span><i className="predicted-dot" /> Predicted Consumption</span>
        </div>

      </section>

      <section className="panel forecast-insights">

        <div className="panel-header">
          <div>
            <h3>AI Energy Insights</h3>
            <p>Sample suggestions for better energy management</p>
          </div>
          <Lightbulb color="#e9a23b" size={24} />
        </div>

        <div className="prediction-insight-item">
          <div className="insight-icon"><Zap /></div>
          <div>
            <h4>Monitor peak-hour usage</h4>
            <p>Review your evening electricity consumption to identify possible savings.</p>
          </div>
        </div>

        <div className="prediction-insight-item">
          <div className="insight-icon"><BatteryCharging /></div>
          <div>
            <h4>Optimize appliance schedules</h4>
            <p>Try running energy-intensive appliances during suitable off-peak periods.</p>
          </div>
        </div>

        <div className="prediction-insight-item">
          <div className="insight-icon"><Leaf /></div>
          <div>
            <h4>Build energy-saving habits</h4>
            <p>Switch off unused appliances and monitor your weekly progress.</p>
          </div>
        </div>

      </section>

    </div>
  )
}


function Recommendations() {
  const [completed, setCompleted] = useState([])

  const recommendations = [
    {
      id: 1,
      title: 'Optimize Air Conditioner Usage',
      category: 'High Priority',
      description: 'Set your AC temperature between 24°C and 26°C to reduce unnecessary electricity consumption.',
      saving: 450,
      icon: <Zap size={22} />,
      impact: 'High'
    },
    {
      id: 2,
      title: 'Use Energy Efficient Lighting',
      category: 'Medium Priority',
      description: 'Replace traditional bulbs with LED lighting to reduce electricity usage.',
      saving: 180,
      icon: <Lightbulb size={22} />,
      impact: 'Medium'
    },
    {
      id: 3,
      title: 'Reduce Standby Power',
      category: 'High Priority',
      description: 'Switch off electronic devices completely when they are not in use.',
      saving: 220,
      icon: <BatteryCharging size={22} />,
      impact: 'High'
    },
    {
      id: 4,
      title: 'Optimize Washing Machine Usage',
      category: 'Medium Priority',
      description: 'Run full laundry loads and use energy-saving wash settings.',
      saving: 150,
      icon: <Leaf size={22} />,
      impact: 'Medium'
    },
    {
      id: 5,
      title: 'Monitor Daily Energy Consumption',
      category: 'Low Priority',
      description: 'Review your daily electricity usage to identify unusual consumption patterns.',
      saving: 100,
      icon: <TrendingUp size={22} />,
      impact: 'Low'
    }
  ]

  const toggleComplete = (id) => {
    setCompleted((previous) =>
      previous.includes(id)
        ? previous.filter((item) => item !== id)
        : [...previous, id]
    )
  }

  const totalSavings = recommendations.reduce(
    (total, item) => total + item.saving,
    0
  )

  const achievedSavings = recommendations
    .filter((item) => completed.includes(item.id))
    .reduce((total, item) => total + item.saving, 0)

  return (
    <div className="dashboard recommendations-page">

      <section className="welcome-section">
        <div>
          <p className="welcome-tag">SMART ENERGY MANAGEMENT</p>
          <h1>Recommendations 🌱</h1>
          <p>Simple actions to reduce your electricity consumption and bills.</p>
        </div>
      </section>

      <section className="stats-grid">

        <div className="stat-card">
          <div className="stat-icon green"><Leaf /></div>
          <p>Potential Monthly Savings</p>
          <h2>₹{totalSavings.toLocaleString('en-IN')}</h2>
          <span className="stat-description">Estimated demonstration value</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon purple"><Zap /></div>
          <p>Completed Actions</p>
          <h2>{completed.length}/{recommendations.length}</h2>
          <span className="stat-description">Your progress</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange"><TrendingUp /></div>
          <p>Estimated Savings Achieved</p>
          <h2>₹{achievedSavings.toLocaleString('en-IN')}</h2>
          <span className="stat-description">Based on completed actions</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue"><ChartNoAxesCombined /></div>
          <p>Completion Progress</p>
          <h2>{Math.round((completed.length / recommendations.length) * 100)}%</h2>
          <span className="stat-description">Recommendation progress</span>
        </div>

      </section>

      <section className="panel recommendation-progress">
        <div className="panel-header">
          <div>
            <h3>Your Energy Saving Journey</h3>
            <p>Complete suggested actions to track your progress.</p>
          </div>
          <Leaf color="#159b61" size={25} />
        </div>

        <div className="progress-bar">
          <div
            style={{
              width: `${(completed.length / recommendations.length) * 100}%`
            }}
          />
        </div>

        <p className="progress-text">
          {completed.length} out of {recommendations.length} actions completed
        </p>
      </section>

      <section className="recommendation-list">
        <div className="panel-header">
          <div>
            <h3>Personalized Energy Tips</h3>
            <p>Recommended actions for better energy efficiency.</p>
          </div>
        </div>

        {recommendations.map((item) => (
          <div
            className={`panel recommendation-card ${
              completed.includes(item.id) ? 'recommendation-done' : ''
            }`}
            key={item.id}
          >
            <div className="recommendation-icon">
              {item.icon}
            </div>

            <div className="recommendation-content">
              <div className="recommendation-title">
                <h3>{item.title}</h3>
                <span className={`priority ${item.impact.toLowerCase()}`}>
                  {item.category}
                </span>
              </div>

              <p>{item.description}</p>

              <div className="recommendation-footer">
                <strong>Potential savings: ₹{item.saving}/month</strong>

                <button
                  className="complete-button"
                  onClick={() => toggleComplete(item.id)}
                >
                  {completed.includes(item.id)
                    ? 'Completed ✓'
                    : 'Mark as Done'}
                </button>
              </div>
            </div>
          </div>
        ))}
      </section>

    </div>
  )
}


function SettingsPage() {
  const [name, setName] = useState('WattWise User')
  const [email, setEmail] = useState('user@example.com')
  const [tariff, setTariff] = useState('7')
  const [target, setTarget] = useState('350')
  const [notifications, setNotifications] = useState(true)
  const [alerts, setAlerts] = useState(true)
  const [theme, setTheme] = useState('Light')
  const [saved, setSaved] = useState(false)

  const saveSettings = () => {
    localStorage.setItem('wattwiseSettings', JSON.stringify({
      name, email, tariff, target, notifications, alerts, theme
    }))
    setSaved(true)
  }

  return (
    <div className="dashboard settings-page">

      <section className="welcome-section">
        <div>
          <p className="welcome-tag">ACCOUNT CONFIGURATION</p>
          <h1>Settings ⚙️</h1>
          <p>Manage your profile and energy preferences.</p>
        </div>
      </section>

      <section className="panel settings-section">
        <div className="settings-heading">
          <div className="settings-icon"><User /></div>
          <div>
            <h3>Personal Information</h3>
            <p>Manage your account details.</p>
          </div>
        </div>

        <div className="settings-field">
          <label>Full Name</label>
          <input value={name} onChange={e => {
            setName(e.target.value)
            setSaved(false)
          }} />
        </div>

        <div className="settings-field">
          <label>Email Address</label>
          <input type="email" value={email} onChange={e => {
            setEmail(e.target.value)
            setSaved(false)
          }} />
        </div>
      </section>

      <section className="panel settings-section">
        <div className="settings-heading">
          <div className="settings-icon"><Zap /></div>
          <div>
            <h3>Energy Preferences</h3>
            <p>Configure your electricity usage targets.</p>
          </div>
        </div>

        <div className="settings-field">
          <label>Electricity Tariff (₹ per kWh)</label>
          <input type="number" min="0" value={tariff}
            onChange={e => {
              setTariff(e.target.value)
              setSaved(false)
            }} />
        </div>

        <div className="settings-field">
          <label>Monthly Consumption Target (kWh)</label>
          <input type="number" min="0" value={target}
            onChange={e => {
              setTarget(e.target.value)
              setSaved(false)
            }} />
        </div>
      </section>

      <section className="panel settings-section">
        <div className="settings-heading">
          <div className="settings-icon"><Bell /></div>
          <div>
            <h3>Notifications</h3>
            <p>Choose which alerts you want to receive.</p>
          </div>
        </div>

        <div className="setting-toggle">
          <div>
            <strong>Energy Reports</strong>
            <p>Receive regular energy usage reports.</p>
          </div>
          <input type="checkbox" checked={notifications}
            onChange={e => {
              setNotifications(e.target.checked)
              setSaved(false)
            }} />
        </div>

        <div className="setting-toggle">
          <div>
            <strong>Consumption Alerts</strong>
            <p>Get notified when usage exceeds your target.</p>
          </div>
          <input type="checkbox" checked={alerts}
            onChange={e => {
              setAlerts(e.target.checked)
              setSaved(false)
            }} />
        </div>
      </section>

      <section className="panel settings-section">
        <div className="settings-heading">
          <div className="settings-icon"><Monitor /></div>
          <div>
            <h3>Appearance</h3>
            <p>Choose your preferred display theme.</p>
          </div>
        </div>

        <div className="settings-field">
          <label>Display Theme</label>
          <select value={theme} onChange={e => {
            setTheme(e.target.value)
            setSaved(false)
          }}>
            <option>Light</option>
            <option>Dark</option>
          </select>
        </div>
      </section>

      <div className="settings-save">
        <button onClick={saveSettings}>
          <Save size={17} /> Save Settings
        </button>
        {saved && <span>✓ Settings saved successfully!</span>}
      </div>

    </div>
  )
}


function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [menuOpen, setMenuOpen] = useState(false)

  const navigation = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'Energy Analytics', icon: ChartNoAxesCombined },
    { name: 'AI Predictions', icon: Zap },
    { name: 'Recommendations', icon: Lightbulb },
    { name: 'Settings', icon: Settings }
  ]

  return (
    <div className="app-container">

      {/* SIDEBAR */}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>

        <div className="brand">
          <div className="brand-icon">
            <Zap size={25} fill="white" />
          </div>
          <h2>Watt<span>Wise</span></h2>
          <button className="close-menu" onClick={() => setMenuOpen(false)}>
            <X />
          </button>
        </div>

        <div className="sidebar-label">MAIN MENU</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? 'active' : ''
                }`}
                onClick={() => {
                  setActivePage(item.name)
                  setMenuOpen(false)
                }}
              >
                <Icon size={20} />
                <span>{item.name}</span>
              </button>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="eco-card">
            <Leaf size={25} />
            <h4>Go Green!</h4>
            <p>Save energy today for a better tomorrow.</p>
          </div>

          <div className="profile">
            <div className="avatar">U</div>
            <div>
              <h4>WattWise User</h4>
              <p>Energy Consumer</p>
            </div>
          </div>
        </div>

      </aside>

      {/* MAIN CONTENT */}
      <main className="main-content">

        {/* HEADER */}
        <header className="topbar">

          <div className="header-left">
            <button
              className="menu-button"
              onClick={() => setMenuOpen(!menuOpen)}
            >
              <Menu />
            </button>

            <div>
              <p className="breadcrumb">Pages / {activePage}</p>
              <h2>{activePage}</h2>
            </div>
          </div>

          <div className="header-actions">
            <div className="search-box">
              <Search size={18} />
              <input placeholder="Search..." />
            </div>

            <button className="notification">
              <Bell size={21} />
              <span></span>
            </button>

            <div className="header-avatar">U</div>
          </div>

        </header>

        {activePage === 'Dashboard' ? (

          <div className="dashboard">

            {/* WELCOME SECTION */}
            <section className="welcome-section">
              <div>
                <p className="welcome-tag">ENERGY MANAGEMENT PLATFORM</p>
                <h1>Welcome to WattWise <span>⚡</span></h1>
                <p>Monitor your energy, understand your usage and save more.</p>
              </div>

              <div className="date-display">
                <CalendarDays size={18} />
                <span>Weekly Overview</span>
              </div>
            </section>

            {/* STATISTICS CARDS */}
            <section className="stats-grid">

              <div className="stat-card">
                <div className="stat-top">
                  <div className="stat-icon purple">
                    <Zap size={23} />
                  </div>
                  <span className="trend positive">
                    <TrendingDown size={15} /> 8.2%
                  </span>
                </div>

                <p>Total Energy Usage</p>
                <h2>325 <small>kWh</small></h2>
                <span className="stat-description">
                  Compared to previous week
                </span>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <div className="stat-icon orange">
                    <BatteryCharging size={23} />
                  </div>
                  <span className="trend negative">
                    <TrendingUp size={15} /> 4.5%
                  </span>
                </div>

                <p>Electricity Cost</p>
                <h2>₹2,450</h2>
                <span className="stat-description">
                  Estimated weekly bill
                </span>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <div className="stat-icon green">
                    <Leaf size={23} />
                  </div>
                  <span className="trend positive">
                    <TrendingUp size={15} /> 12%
                  </span>
                </div>

                <p>Energy Saved</p>
                <h2>48 <small>kWh</small></h2>
                <span className="stat-description">
                  Compared to previous week
                </span>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <div className="stat-icon blue">
                    <Home size={23} />
                  </div>
                  <span className="trend positive">
                    <TrendingDown size={15} /> 6%
                  </span>
                </div>

                <p>Carbon Footprint</p>
                <h2>125 <small>kg CO₂</small></h2>
                <span className="stat-description">
                  Estimated weekly emissions
                </span>
              </div>

            </section>

            {/* CHART AND ENERGY SCORE */}
            <section className="analytics-grid">

              <div className="panel chart-panel">

                <div className="panel-header">
                  <div>
                    <h3>Energy Consumption</h3>
                    <p>Your weekly electricity usage</p>
                  </div>

                  <span className="chart-badge">Last 7 Days</span>
                </div>

                <div className="chart-total">
                  <h2>325 kWh</h2>
                  <span>Weekly consumption</span>
                </div>

                <div className="chart-container">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={energyData}>
                      <defs>
                        <linearGradient
                          id="energyGradient"
                          x1="0"
                          y1="0"
                          x2="0"
                          y2="1"
                        >
                          <stop
                            offset="0%"
                            stopColor="#16a36a"
                            stopOpacity={0.3}
                          />
                          <stop
                            offset="100%"
                            stopColor="#16a36a"
                            stopOpacity={0.02}
                          />
                        </linearGradient>
                      </defs>

                      <CartesianGrid
                        strokeDasharray="4 4"
                        vertical={false}
                        stroke="#e9edf0"
                      />

                      <XAxis
                        dataKey="day"
                        axisLine={false}
                        tickLine={false}
                      />

                      <YAxis
                        axisLine={false}
                        tickLine={false}
                        width={35}
                      />

                      <Tooltip />

                      <Area
                        type="monotone"
                        dataKey="usage"
                        stroke="#16a36a"
                        strokeWidth={3}
                        fill="url(#energyGradient)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>

              </div>

              {/* ENERGY SCORE */}
              <div className="panel score-panel">

                <div className="panel-header">
                  <div>
                    <h3>Energy Efficiency</h3>
                    <p>Your sustainability score</p>
                  </div>
                </div>

                <div className="score-circle">
                  <div>
                    <h1>82</h1>
                    <span>/100</span>
                  </div>
                </div>

                <h3 className="score-title">Excellent!</h3>

                <p className="score-description">
                  Your energy efficiency is looking great.
                  Keep following your energy-saving habits.
                </p>

                <div className="score-footer">
                  <Leaf size={18} />
                  <span>You're making a difference!</span>
                </div>

              </div>

            </section>

            {/* BOTTOM SECTION */}
            <section className="bottom-grid">

              <div className="panel recommendation-panel">

                <div className="panel-header">
                  <div>
                    <h3>Smart Recommendations</h3>
                    <p>Suggestions to reduce your energy bills</p>
                  </div>
                  <Lightbulb size={23} color="#e9a23b" />
                </div>

                <div className="recommendation-item">
                  <div className="recommendation-icon">
                    <Lightbulb />
                  </div>
                  <div>
                    <h4>Switch to LED lighting</h4>
                    <p>Reduce lighting energy consumption.</p>
                  </div>
                  <ArrowUpRight size={19} />
                </div>

                <div className="recommendation-item">
                  <div className="recommendation-icon">
                    <BatteryCharging />
                  </div>
                  <div>
                    <h4>Optimize appliance usage</h4>
                    <p>Use energy-intensive appliances efficiently.</p>
                  </div>
                  <ArrowUpRight size={19} />
                </div>

                <div className="recommendation-item">
                  <div className="recommendation-icon">
                    <Leaf />
                  </div>
                  <div>
                    <h4>Reduce standby power</h4>
                    <p>Switch off unused electrical devices.</p>
                  </div>
                  <ArrowUpRight size={19} />
                </div>

              </div>

              <div className="panel savings-panel">
                <div className="panel-header">
                  <div>
                    <h3>Monthly Savings Goal</h3>
                    <p>Your energy-saving target</p>
                  </div>
                </div>

                <h1>₹1,500</h1>
                <p className="savings-subtitle">Target monthly savings</p>

                <div className="progress-bar">
                  <div></div>
                </div>

                <div className="progress-labels">
                  <span>₹900 saved</span>
                  <span>60%</span>
                </div>

                <div className="savings-message">
                  <Leaf size={20} />
                  <p>Great progress! Keep saving energy.</p>
                </div>
              </div>

            </section>

            <footer className="footer">
              <p>© 2026 WattWise. Smart Energy Management Platform.</p>
              <p>Powering a sustainable future ⚡</p>
            </footer>

          </div>

               ) : activePage === 'Energy Analytics' ? (

          <EnergyAnalytics />

        ) : activePage === 'AI Predictions' ? (

  <AIPredictions />

) : activePage === 'Recommendations' ? (

  <Recommendations />

) : activePage === 'Settings' ? (

  <SettingsPage />

) : (

          <div className="coming-soon">
            <div className="stat-icon green">
              <Zap size={30} />
            </div>
            <h2>{activePage}</h2>
            <p>This section is ready for the next development stage.</p>
            <button onClick={() => setActivePage('Dashboard')}>
              Back to Dashboard
            </button>
          </div>

        )}

      </main>
    </div>
  )
}

export default App
