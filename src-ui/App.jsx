import React, { useState } from 'react';
import HomePage from './views/HomePage';
import DailyCrawlChat from './components/news/DailyCrawlChat';
import ComprehensiveNewsChat from './components/news/ComprehensiveNewsChat';
import LinkedInShortChat from './components/news/LinkedInShortChat';
import LinkedInLongChat from './components/news/LinkedInLongChat';
import ComplianceQueryChat from './components/kyc/ComplianceQueryChat';
import CustomerOnboardingChat from './components/kyc/CustomerOnboardingChat';
import bullionLogo from './assets/bullionagentslogo.png';
import './index.css';

const App = () => {
  const [currentTab, setCurrentTab] = useState('home');
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [agentFilter, setAgentFilter] = useState('news');

  // All available agents in a flat list
  const agents = [
    {
      id: 'daily_crawl',
      name: '🚀 Run Daily Crawl',
      category: 'News & Content',
      description: 'Execute daily news data acquisition job',
      component: DailyCrawlChat
    },
    {
      id: 'comprehensive_news',
      name: '📊 Comprehensive News Analysis',
      category: 'News & Content',
      description: 'Professional market intelligence reports',
      component: ComprehensiveNewsChat
    },
    {
      id: 'linkedin_short',
      name: '📱 LinkedIn Short Posts',
      category: 'News & Content',
      description: 'Engaging posts under 300 characters',
      component: LinkedInShortChat
    },
    {
      id: 'linkedin_long',
      name: '📄 LinkedIn Long Articles',
      category: 'News & Content',
      description: 'Comprehensive thought leadership articles',
      component: LinkedInLongChat
    },
    {
      id: 'compliance_query',
      name: '⚖️ Compliance Assistant',
      category: 'KYC & Compliance',
      description: 'Expert answers to compliance questions',
      component: ComplianceQueryChat
    },
    {
      id: 'customer_onboarding',
      name: '👤 Customer Onboarding',
      category: 'KYC & Compliance',
      description: 'Guide customers through KYC requirements',
      component: CustomerOnboardingChat
    }
  ];

  const handleTabChange = (tab) => {
    setCurrentTab(tab);
    if (tab === 'home') {
      setSelectedAgent(null);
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

  const renderContent = () => {
    if (currentTab === 'home') {
      return <HomePage onNavigate={handleNavigate} />;
    }

    if (currentTab === 'agents') {
      return (
        <div className="agent-selector">
          <h2>Choose an Agent</h2>
          
          <div className="agent-toggle">
            <button 
              className={`toggle-btn ${agentFilter === 'news' ? 'active' : ''}`}
              onClick={() => {
                setAgentFilter('news');
                setSelectedAgent(null); // Show news agent list
              }}
            >
              📰 News & Content
            </button>
            <button 
              className={`toggle-btn ${agentFilter === 'kyc' ? 'active' : ''}`}
              onClick={() => {
                setAgentFilter('kyc');
                setSelectedAgent('compliance_query'); // Go directly to KYC agent
              }}
            >
              ⚖️ KYC & Compliance
            </button>
          </div>
          
          {selectedAgent ? (
            // Show selected agent chat
            (() => {
              const agent = agents.find(a => a.id === selectedAgent);
              const AgentComponent = agent.component;
              return <AgentComponent />;
            })()
          ) : (
            // Show agent list for news, direct chat for KYC
            <div className="agent-list">
              {agents.filter(agent => 
                agentFilter === 'news' 
                  ? agent.category === 'News & Content'
                  : agent.category === 'KYC & Compliance'
              ).map(agent => (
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
              ))}
            </div>
          )}
        </div>
      );
    }
  };

  return (
    <div className="app">
      {/* Global header across entire app - same as homepage */}
      <header className="main-header">
        <div className="header-content">
          <div className="header-logo">
            <img src={bullionLogo} alt="Bullion Agents" style={{ height: '50px', width: 'auto' }} />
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