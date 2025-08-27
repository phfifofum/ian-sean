import React, { useState } from 'react';
import HomePage from './views/HomePage';
import DailyCrawlChat from './components/news/DailyCrawlChat';
import ComprehensiveNewsChat from './components/news/ComprehensiveNewsChat';
import LinkedInShortChat from './components/news/LinkedInShortChat';
import LinkedInLongChat from './components/news/LinkedInLongChat';
import ComplianceQueryChat from './components/kyc/ComplianceQueryChat';
import CustomerOnboardingChat from './components/kyc/CustomerOnboardingChat';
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

  // All available agents in a flat list
  const agents = [
    {
      id: 'daily_crawl',
      name: 'Run Daily Crawl',
      category: 'News & Content',
      description: 'Execute daily news data acquisition job',
      component: DailyCrawlChat
    },
    {
      id: 'comprehensive_news',
      name: 'Comprehensive News Analysis',
      category: 'News & Content',
      description: 'Professional market intelligence reports',
      component: ComprehensiveNewsChat
    },
    {
      id: 'linkedin_short',
      name: 'LinkedIn Short Posts',
      category: 'News & Content',
      description: 'Engaging posts under 300 characters',
      component: LinkedInShortChat
    },
    {
      id: 'linkedin_long',
      name: 'LinkedIn Long Form Posts',
      category: 'News & Content',
      description: 'Comprehensive thought leadership posts',
      component: LinkedInLongChat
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
      setAgentFilter('news');
      setCurrentTab('agents');
    } else if (destination === 'kyc') {
      // Go directly to compliance chat - skip sub-menu
      setSelectedAgent('compliance_query');
      setCurrentTab('agents');
    }
  };

  const handleNewRowAgentSelect = (category) => {
    if (category === 'news') {
      // Show news agents submenu
      setAgentFilter('news');
      setSelectedAgent(null);
      setCurrentTab('agents');
    } else if (category === 'kyc') {
      // Go directly to compliance assistant
      setAgentFilter('kyc');
      setSelectedAgent('compliance_query');
      setCurrentTab('agents');
    } else if (category === 'operations' || category === 'finance') {
      // Show building in progress
      setAgentFilter(category);
      setSelectedAgent(null);
      setCurrentTab('agents');
    }
  };

  const renderContent = () => {
    if (currentTab === 'home') {
      return <HomePage onNavigate={handleNavigate} />;
    }

    if (currentTab === 'agents') {
      return (
        <div className="agent-selector">
          <h2>Available Agents</h2>
          

          {/* New Agent Test Row - Collapsed shows mini toggle buttons, Expanded shows large cards */}
          <div 
            className="agent-test-area"
            onMouseEnter={() => setShowAgentRow(true)}
            onMouseLeave={() => setShowAgentRow(false)}
          >
            {/* Collapsed: Just toggle buttons */}
            {!showAgentRow && (
              <div className="agent-toggle">
                <div className="toggle-btn-container">
                  <button className={`toggle-btn ${agentFilter === 'kyc' ? 'active' : ''}`}>
                    <img src={monicaImage} alt="Monica - Compliance Team" className="toggle-pfp" />
                    <div className="toggle-text">
                      <ScaleIcon className="toggle-icon" />
                      <span>KYC & Compliance</span>
                    </div>
                  </button>
                </div>
                <div className="toggle-btn-container">
                  <button className={`toggle-btn ${agentFilter === 'news' ? 'active' : ''}`}>
                    <img src={rachelImage} alt="Rachel - Content Team" className="toggle-pfp" />
                    <div className="toggle-text">
                      <NewspaperIcon className="toggle-icon" />
                      <span>News & Content</span>
                    </div>
                  </button>
                </div>
                <div className="toggle-btn-container">
                  <button className={`toggle-btn ${agentFilter === 'operations' ? 'active' : ''}`}>
                    <img src={davidImage} alt="David - Operations Team" className="toggle-pfp" />
                    <div className="toggle-text">
                      <BuildingOffice2Icon className="toggle-icon" />
                      <span>Operations & Logistics</span>
                    </div>
                  </button>
                </div>
                <div className="toggle-btn-container">
                  <button className={`toggle-btn ${agentFilter === 'finance' ? 'active' : ''}`}>
                    <img src={danielImage} alt="Daniel - Finance Team" className="toggle-pfp" />
                    <div className="toggle-text">
                      <BanknotesIcon className="toggle-icon" />
                      <span>Finance & Reporting</span>
                    </div>
                  </button>
                </div>
              </div>
            )}

            {/* Expanded: Large agent cards */}
            {showAgentRow && (
              <div className="large-agent-cards">
                <div className="large-agent-card" onClick={() => handleNewRowAgentSelect('kyc')}>
                  <div className="large-pfp">
                    <img src={monicaImage} alt="Monica" className="large-pfp-img" />
                  </div>
                  <h3>Monica</h3>
                  <p className="large-role">Compliance Manager</p>
                  <div className="large-task">
                    <div className="task-tag">Compliance Co-pilot</div>
                    <div className="task-tag">KYC & Sales Monitoring</div>
                    <div className="task-tag">Regulatory Filing</div>
                  </div>
                </div>

                <div className="large-agent-card" onClick={() => handleNewRowAgentSelect('news')}>
                  <div className="large-pfp">
                    <img src={rachelImage} alt="Rachel" className="large-pfp-img" />
                  </div>
                  <h3>Rachel</h3>
                  <p className="large-role">Communications Manager</p>
                  <div className="large-task">
                    <div className="task-tag">News Curation</div>
                    <div className="task-tag">Custom Reports</div>
                    <div className="task-tag">LinkedIn Content</div>
                  </div>
                </div>

                <div className="large-agent-card" onClick={() => handleNewRowAgentSelect('operations')}>
                  <div className="large-pfp">
                    <img src={davidImage} alt="David" className="large-pfp-img" />
                  </div>
                  <h3>David</h3>
                  <p className="large-role">Operations Manager</p>
                  <div className="large-task">
                    <div className="task-tag">Inventory Management</div>
                    <div className="task-tag">Customer Service</div>
                    <div className="task-tag">Dispatch Planning</div>
                  </div>
                </div>

                <div className="large-agent-card" onClick={() => handleNewRowAgentSelect('finance')}>
                  <div className="large-pfp">
                    <img src={danielImage} alt="Daniel" className="large-pfp-img" />
                  </div>
                  <h3>Daniel</h3>
                  <p className="large-role">Trading Manager</p>
                  <div className="large-task">
                    <div className="task-tag">Trade Verification</div>
                    <div className="task-tag">Position Management</div>
                    <div className="task-tag">Financial Reporting</div>
                  </div>
                </div>
              </div>
            )}
          </div>
          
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
                        {agentFilter === 'operations' && 'Operations & Logistics agents are currently in development. These will include customer service automation, inventory management, and marketing assistance.'}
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