import React, { useState } from 'react';
import HomePage from './views/HomePage';
import DailyCrawlChat from './components/news/DailyCrawlChat';
import ComprehensiveNewsChat from './components/news/ComprehensiveNewsChat';
import LinkedInShortChat from './components/news/LinkedInShortChat';
import LinkedInLongChat from './components/news/LinkedInLongChat';
import ComplianceQueryChat from './components/kyc/ComplianceQueryChat';
import CustomerOnboardingChat from './components/kyc/CustomerOnboardingChat';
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
      setAgentFilter('kyc'); 
      setCurrentTab('agents');
    }
  };

  const renderContent = () => {
    if (currentTab === 'home') {
      return <HomePage onNavigate={handleNavigate} />;
    }

    if (currentTab === 'agents') {
      if (!selectedAgent) {
        // Show agent selector with toggle
        const filteredAgents = agents.filter(agent => 
          agentFilter === 'news' 
            ? agent.category === 'News & Content'
            : agent.category === 'KYC & Compliance'
        );
        
        return (
          <div className="agent-selector">
            <h2>Choose an Agent</h2>
            
            <div className="agent-toggle">
              <button 
                className={`toggle-btn ${agentFilter === 'news' ? 'active' : ''}`}
                onClick={() => setAgentFilter('news')}
              >
                📰 News & Content
              </button>
              <button 
                className={`toggle-btn ${agentFilter === 'kyc' ? 'active' : ''}`}
                onClick={() => setAgentFilter('kyc')}
              >
                ⚖️ KYC & Compliance
              </button>
            </div>
            
            <div className="agent-list">
              {filteredAgents.map(agent => (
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
          </div>
        );
      } else {
        // Show selected agent
        const agent = agents.find(a => a.id === selectedAgent);
        const AgentComponent = agent.component;
        
        return (
          <div className="agent-chat-view">
            <div className="agent-header">
              <button 
                className="back-btn"
                onClick={() => setSelectedAgent(null)}
              >
                ← Back
              </button>
              <h2>{agent.name}</h2>
            </div>
            <AgentComponent />
          </div>
        );
      }
    }
  };

  return (
    <div className="app">
      <nav className="top-nav">
        <div className="nav-brand">
          <h1>Bullion Agents</h1>
        </div>
        <div className="nav-tabs">
          <button 
            className={`nav-tab ${currentTab === 'home' ? 'active' : ''}`}
            onClick={() => handleTabChange('home')}
          >
            Home
          </button>
          <button 
            className={`nav-tab ${currentTab === 'agents' ? 'active' : ''}`}
            onClick={() => handleTabChange('agents')}
          >
            Agents
          </button>
        </div>
      </nav>
      
      <main className="main-content">
        {renderContent()}
      </main>
    </div>
  );
};

export default App;