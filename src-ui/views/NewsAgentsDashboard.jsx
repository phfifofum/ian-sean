import React, { useState } from 'react';
import ComprehensiveNewsChat from '../components/news/ComprehensiveNewsChat';
import LinkedInShortChat from '../components/news/LinkedInShortChat';
import LinkedInLongChat from '../components/news/LinkedInLongChat';
import bullionLogo from '../assets/bullionagentslogo.png';

const NewsAgentsDashboard = ({ onNavigate }) => {
  const [activeAgent, setActiveAgent] = useState(null);

  const newsAgents = [
    {
      id: 'comprehensive',
      title: '📊 Comprehensive Analysis',
      description: 'Professional market intelligence reports',
      features: ['Multi-source analysis', 'Expert insights', 'Market trends', 'Professional formatting'],
      component: ComprehensiveNewsChat
    },
    {
      id: 'linkedin_short',
      title: '📱 LinkedIn Short Posts',
      description: 'Engaging social media content under 300 characters',
      features: ['Character optimization', 'Hashtag suggestions', 'Engagement scoring', 'Best posting times'],
      component: LinkedInShortChat
    },
    {
      id: 'linkedin_long',
      title: '📄 LinkedIn Long Articles',
      description: 'Comprehensive thought leadership articles',
      features: ['1000-3000 words', 'SEO optimization', 'Professional structure', 'Source citations'],
      component: LinkedInLongChat
    }
  ];

  if (activeAgent) {
    const agent = newsAgents.find(a => a.id === activeAgent);
    const AgentComponent = agent.component;
    
    return (
      <div className="dashboard-container">
        <div className="dashboard-header">
          <button 
            className="back-button"
            onClick={() => setActiveAgent(null)}
          >
            ← Back to News Agents
          </button>
          <h1>{agent.title}</h1>
        </div>
        <AgentComponent />
      </div>
    );
  }

  return (
    <div className="dashboard-container">
      <div className="dashboard-header">
        <h1>📰 News & Content Agents</h1>
        <p>Choose your news intelligence agent to get started</p>
      </div>
      
      <div className="agents-grid">
        {newsAgents.map((agent) => (
          <div key={agent.id} className="agent-card">
            <div className="agent-header">
              <h3>{agent.title}</h3>
              <p className="agent-description">{agent.description}</p>
            </div>
            
            <div className="agent-features">
              <h4>Key Features:</h4>
              <ul>
                {agent.features.map((feature, index) => (
                  <li key={index}>✓ {feature}</li>
                ))}
              </ul>
            </div>
            
            <button 
              className="launch-agent-btn"
              onClick={() => setActiveAgent(agent.id)}
            >
              Launch {agent.title.split(' ')[1]} Agent
            </button>
          </div>
        ))}
      </div>

      <div className="dashboard-footer">
        <div className="usage-stats">
          <h4>📈 Quick Stats</h4>
          <p>News agents help you create professional content from the latest market intelligence</p>
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-number">100+</span>
              <span className="stat-label">Sources Monitored</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">24/7</span>
              <span className="stat-label">Market Coverage</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">AI</span>
              <span className="stat-label">Powered Analysis</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NewsAgentsDashboard;