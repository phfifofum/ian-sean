import React, { useState, useEffect, useRef } from 'react';
import HomePage from './views/HomePage';
import NewsAgentChat from './components/news/NewsAgentChat';
import ComplianceQueryChat from './components/kyc/ComplianceQueryChat';
import CustomerOnboardingChat from './components/kyc/CustomerOnboardingChat';
import OperationsChat from './components/operations/OperationsChat';
import bullionLogo from './assets/bullionagentslogoreplace.png';
import {
  NewspaperIcon,
  ScaleIcon,
  BuildingOffice2Icon,
  BanknotesIcon,
  WrenchScrewdriverIcon
} from '@heroicons/react/24/outline';
// Category representative profile pictures
import rachelImage from './assets/female_3.png'; // News & Content representative
import monicaImage from './assets/female_1.png'; // KYC & Compliance representative
import davidImage from './assets/male_2.png'; // Operations & Logistics representative
import danielImage from './assets/male_4.png'; // Finance & Reporting representative
import emmaImage from './assets/female_2.png'; // Creative Director

// Agent personas for tooltips
const agentPersonas = {
  news: {
    name: "Rachel",
    role: "Communications Manager",
    description: "Delivers real-time precious metals market intelligence, creates engaging LinkedIn content, and generates comprehensive reports tailored to your business needs. Transforms raw market data into actionable insights.",
    features: ['Market news', 'LinkedIn posts', 'Client and user specific reports']
  },
  kyc: {
    name: "Monica", 
    role: "Compliance Manager",
    description: "Streamlines customer onboarding with automated KYC screening, provides expert compliance guidance, and ensures regulatory adherence. Your dedicated compliance co-pilot for complex financial regulations.",
    features: ['Customer onboarding', 'Compliance screening', 'Compliance co-pilot']
  },
  operations: {
    name: "David",
    role: "Operations Manager", 
    description: "Orchestrates day-to-day operations with intelligent automation for customer service, inventory management, and dispatch coordination. Optimizes workflows and enhances operational efficiency.",
    features: ['Customer service agents', 'Inventory and despatch management', 'Marketing and purchasing']
  },
  finance: {
    name: "Daniel",
    role: "Trading Manager",
    description: "Provides comprehensive financial oversight with automated trade verification, real-time market reporting with contextual analysis, and intelligent alerts for executive decision-making.",
    features: ['Background trade and hedge verification', 'Real-time reports with market context', 'Automated alerts for teams and executives']
  }
};
import './index.css';

const App = () => {
  const [currentTab, setCurrentTab] = useState('home');
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [agentFilter, setAgentFilter] = useState('news');
  const [showAgentRow, setShowAgentRow] = useState(false);
  const [sidebarVisible, setSidebarVisible] = useState(false);
  const sidebarRef = useRef(null);

  // Click outside to close sidebar
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (sidebarVisible && 
          sidebarRef.current && 
          !sidebarRef.current.contains(event.target) &&
          !event.target.closest('.sidebar-toggle-btn')) {
        setSidebarVisible(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [sidebarVisible]);

  // All available agents in a flat list
  const agents = [
    {
      id: 'news_agent',
      name: 'News Intelligence Agent',
      category: 'News & Content',
      description: 'Unified news analysis with multiple specialist agents',
      component: NewsAgentChat
    },
    {
      id: 'compliance_query',
      name: 'Compliance Assistant',
      category: 'KYC & Compliance',
      description: 'Expert answers to compliance questions',
      component: ComplianceQueryChat
    },
    {
      id: 'customer_onboarding',
      name: 'Customer Onboarding',
      category: 'KYC & Compliance',
      description: 'Guide customers through KYC requirements',
      component: CustomerOnboardingChat
    },
    {
      id: 'operations_agent',
      name: 'Operations Manager',
      category: 'Operations & Logistics',
      description: 'Customer service, order processing, and operational workflows',
      component: OperationsChat
    }
  ];

  const handleTabChange = (tab) => {
    setCurrentTab(tab);
    if (tab === 'home') {
      setSelectedAgent(null);
    } else if (tab === 'agents' && !selectedAgent) {
      // Default to KYC compliance chat when agents tab is clicked
      setSelectedAgent('compliance_query');
      setAgentFilter('kyc');
    }
  };

  const handleAgentSelect = (agentId) => {
    setSelectedAgent(agentId);
    setCurrentTab('agents');
  };

  const handleNavigate = (destination) => {
    if (destination === 'news') {
      // Go directly to news agent - skip sub-menu
      setAgentFilter('news');
      setSelectedAgent('news_agent');
      setCurrentTab('agents');
    } else if (destination === 'kyc') {
      // Go directly to compliance chat - skip sub-menu
      setSelectedAgent('compliance_query');
      setCurrentTab('agents');
    }
  };

  const handleNewRowAgentSelect = (category) => {
    if (category === 'news') {
      // Go directly to news intelligence agent
      setAgentFilter('news');
      setSelectedAgent('news_agent');
      setCurrentTab('agents');
    } else if (category === 'kyc') {
      // Go directly to compliance assistant
      setAgentFilter('kyc');
      setSelectedAgent('compliance_query');
      setCurrentTab('agents');
    } else if (category === 'operations') {
      // Go directly to operations manager
      setAgentFilter('operations');
      setSelectedAgent('operations_agent');
      setCurrentTab('agents');
    } else if (category === 'finance') {
      // Show building in progress
      setAgentFilter(category);
      setSelectedAgent(null);
      setCurrentTab('agents');
    }
    // Hide sidebar after selection
    setSidebarVisible(false);
  };

  const renderContent = () => {
    if (currentTab === 'home') {
      return <HomePage onNavigate={handleNavigate} />;
    }

    if (currentTab === 'agents') {
      return (
        <div className="agent-layout">
          {/* Sidebar Toggle Button */}
          {!sidebarVisible && (
            <button 
              className="sidebar-toggle-btn"
              onMouseEnter={() => setSidebarVisible(true)}
              title="Show Agents"
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M3 12H21M3 6H21M3 18H21" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </button>
          )}
          
          {/* Left Sidebar - Agent Selector */}
          {sidebarVisible && (
            <div className="agent-sidebar" ref={sidebarRef}>
            <div className="collapsed-agent-view">
              <div className="agent-capsule-container">
                <div className={`agent-capsule ${agentFilter === 'kyc' ? 'selected' : ''}`} onClick={() => handleNewRowAgentSelect('kyc')}>
                  <img src={monicaImage} alt="Monica" className="capsule-photo" />
                  <div className="capsule-text">KYC & Compliance</div>
                </div>
                <div className="agent-detail-tooltip">
                  <div className="detail-card" onClick={() => handleNewRowAgentSelect('kyc')}>
                    <div className="card-avatar">
                      <img src={monicaImage} alt="Monica" />
                    </div>
                    <h4>{agentPersonas.kyc.name}</h4>
                    <p>{agentPersonas.kyc.role}</p>
                    <div className="features-list">
                      {agentPersonas.kyc.features.map((feature, idx) => (
                        <div key={idx} className="feature-tag">{feature}</div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
              
              <div className="agent-capsule-container">
                <div className={`agent-capsule ${agentFilter === 'news' ? 'selected' : ''}`} onClick={() => handleNewRowAgentSelect('news')}>
                  <img src={rachelImage} alt="Rachel" className="capsule-photo" />
                  <div className="capsule-text">News & Content</div>
                </div>
                <div className="agent-detail-tooltip">
                  <div className="detail-card" onClick={() => handleNewRowAgentSelect('news')}>
                    <div className="card-avatar">
                      <img src={rachelImage} alt="Rachel" />
                    </div>
                    <h4>{agentPersonas.news.name}</h4>
                    <p>{agentPersonas.news.role}</p>
                    <div className="features-list">
                      {agentPersonas.news.features.map((feature, idx) => (
                        <div key={idx} className="feature-tag">{feature}</div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
              
              <div className="agent-capsule-container">
                <div className={`agent-capsule ${agentFilter === 'operations' ? 'selected' : ''}`} onClick={() => handleNewRowAgentSelect('operations')}>
                  <img src={davidImage} alt="David" className="capsule-photo" />
                  <div className="capsule-text">Operations</div>
                </div>
                <div className="agent-detail-tooltip">
                  <div className="detail-card" onClick={() => handleNewRowAgentSelect('operations')}>
                    <div className="card-avatar">
                      <img src={davidImage} alt="David" />
                    </div>
                    <h4>{agentPersonas.operations.name}</h4>
                    <p>{agentPersonas.operations.role}</p>
                    <div className="features-list">
                      {agentPersonas.operations.features.map((feature, idx) => (
                        <div key={idx} className="feature-tag">{feature}</div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
              
              <div className="agent-capsule-container">
                <div className={`agent-capsule ${agentFilter === 'finance' ? 'selected' : ''}`} onClick={() => handleNewRowAgentSelect('finance')}>
                  <img src={danielImage} alt="Daniel" className="capsule-photo" />
                  <div className="capsule-text">Finance</div>
                </div>
                <div className="agent-detail-tooltip">
                  <div className="detail-card" onClick={() => handleNewRowAgentSelect('finance')}>
                    <div className="card-avatar">
                      <img src={danielImage} alt="Daniel" />
                    </div>
                    <h4>{agentPersonas.finance.name}</h4>
                    <p>{agentPersonas.finance.role}</p>
                    <div className="features-list">
                      {agentPersonas.finance.features.map((feature, idx) => (
                        <div key={idx} className="feature-tag">{feature}</div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
            </div>
          )}

          {/* Main Content Area */}
          <div className={`main-content-area ${sidebarVisible ? 'sidebar-visible' : ''}`}>
            {selectedAgent ? (
            // Show selected agent chat
            (() => {
              const agent = agents.find(a => a.id === selectedAgent);
              const AgentComponent = agent.component;
              return <AgentComponent />;
            })()
          ) : (
            // Show agent list for available categories, coming soon for others
            <div className="agent-list">
              {(() => {
                const filteredAgents = agents.filter(agent => {
                  if (agentFilter === 'news') return agent.category === 'News & Content';
                  if (agentFilter === 'kyc') return agent.category === 'KYC & Compliance';
                  if (agentFilter === 'operations') return agent.category === 'Operations & Logistics';
                  if (agentFilter === 'finance') return agent.category === 'Finance & Reporting';
                  return false;
                });

                if (filteredAgents.length === 0) {
                  return (
                    <div className="coming-soon-message">
                      <WrenchScrewdriverIcon className="coming-soon-icon" />
                      <h3>Coming Soon</h3>
                      <p>
                        {agentFilter === 'finance' && 'Finance & Reporting agents are currently in development. These will include trade verification, real-time reporting, and automated alerts for teams and executives.'}
                      </p>
                    </div>
                  );
                }

                return filteredAgents.map(agent => (
                  <div 
                    key={agent.id} 
                    className="agent-option"
                    onClick={() => setSelectedAgent(agent.id)}
                  >
                    <div className="agent-info">
                      <h3>{agent.name}</h3>
                      <p className="agent-description">{agent.description}</p>
                    </div>
                    <div className="agent-arrow">→</div>
                  </div>
                ));
              })()}
            </div>
          )}
          </div>
        </div>
      );
    }
  };

  return (
    <div className="app">
      {/* Background Logo - same as homepage */}
      <div className="background-logo">
        <img src={bullionLogo} alt="" />
      </div>

      {/* Particle Background - same as homepage */}
      <div className="particle-background">
        {[...Array(20)].map((_, i) => (
          <div key={i} className="particle" style={{
            left: `${Math.random() * 100}%`,
            animationDelay: `${Math.random() * 5}s`,
            animationDuration: `${3 + Math.random() * 4}s`
          }} />
        ))}
      </div>

      {/* Global header across entire app - same as homepage */}
      <header className="main-header">
        <div className="header-content">
          <div className="header-logo">
            <img src={bullionLogo} alt="Bullion Agents" style={{ height: '65px', width: 'auto' }} />
          </div>
          <div className="header-buttons">
            <button 
              className={`header-btn ${currentTab === 'home' ? 'active' : ''}`}
              onClick={() => handleTabChange('home')}
            >
              Home
            </button>
            <button 
              className={`header-btn ${currentTab === 'agents' ? 'active' : ''}`}
              onClick={() => handleTabChange('agents')}
            >
              Agents
            </button>
          </div>
        </div>
      </header>
      
      <main className="main-content" style={{ paddingTop: '120px' }}>
        {renderContent()}
      </main>
    </div>
  );
};

export default App;