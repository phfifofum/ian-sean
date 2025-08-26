import React, { useState } from 'react';
import ComplianceQueryChat from '../components/kyc/ComplianceQueryChat';
import CustomerOnboardingChat from '../components/kyc/CustomerOnboardingChat';

const KYCAgentsDashboard = () => {
  const [activeAgent, setActiveAgent] = useState(null);
  
  console.log('🏠 KYCAgentsDashboard: Current activeAgent state:', activeAgent);

  const kycAgents = [
    {
      id: 'compliance_query',
      title: '💬 Compliance Assistant',
      description: 'Get expert answers to compliance questions',
      features: ['Policy guidance', 'Regulatory requirements', 'Best practices', 'Knowledge base search'],
      component: ComplianceQueryChat,
      status: 'active'
    },
    {
      id: 'customer_onboarding',
      title: '👤 Customer Onboarding',
      description: 'Guide customers through KYC requirements',
      features: ['Document verification', 'Risk assessment', 'Compliance screening', 'Workflow automation'],
      component: CustomerOnboardingChat,
      status: 'active'
    },
    {
      id: 'transaction_monitoring',
      title: '📊 Transaction Monitoring',
      description: 'AI-powered suspicious activity detection',
      features: ['Real-time monitoring', 'Pattern recognition', 'Alert generation', 'Case management'],
      component: null,
      status: 'coming_soon'
    },
    {
      id: 'investigations',
      title: '🕵️ Investigation Assistant',
      description: 'Enhanced investigation support and SAR preparation',
      features: ['Case analysis', 'Evidence gathering', 'Report generation', 'Regulatory filing'],
      component: null,
      status: 'coming_soon'
    },
    {
      id: 'risk_assessment',
      title: '⚖️ Risk Assessment Engine',
      description: 'Automated customer risk profiling',
      features: ['ML-based scoring', 'Dynamic risk factors', 'Continuous monitoring', 'Regulatory compliance'],
      component: null,
      status: 'coming_soon'
    },
    {
      id: 'regulatory_reporting',
      title: '📋 Regulatory Reporting',
      description: 'Automated compliance reporting and filings',
      features: ['Report generation', 'Deadline tracking', 'Submission management', 'Audit trails'],
      component: null,
      status: 'coming_soon'
    }
  ];

  if (activeAgent) {
    const agent = kycAgents.find(a => a.id === activeAgent);
    
    if (agent.status === 'coming_soon') {
      return (
        <div className="dashboard-container">
          <div className="dashboard-header">
            <button 
              className="back-button"
              onClick={() => {
                console.log('🔙 KYCAgentsDashboard: Back button clicked, resetting activeAgent to null');
                setActiveAgent(null);
              }}
            >
              ← Back to KYC Agents
            </button>
            <h1>{agent.title}</h1>
          </div>
          
          <div className="coming-soon-container">
            <div className="coming-soon-content">
              <h2>🚧 Coming Soon</h2>
              <p>{agent.description}</p>
              
              <div className="planned-features">
                <h3>Planned Features:</h3>
                <ul>
                  {agent.features.map((feature, index) => (
                    <li key={index}>🔄 {feature}</li>
                  ))}
                </ul>
              </div>
              
              <div className="development-status">
                <p><strong>Development Status:</strong> In Planning Phase</p>
                <p><strong>Expected Release:</strong> Q2 2024</p>
              </div>
              
              <button 
                className="notify-button"
                onClick={() => alert('We\'ll notify you when this feature is available!')}
              >
                📧 Notify Me When Ready
              </button>
            </div>
          </div>
        </div>
      );
    }
    
    const AgentComponent = agent.component;
    
    return (
      <div className="dashboard-container">
        <div className="dashboard-header">
          <button 
            className="back-button"
            onClick={() => {
              console.log('🔙 KYCAgentsDashboard: Back button clicked (main view), resetting activeAgent to null');
              setActiveAgent(null);
            }}
          >
            ← Back to KYC Agents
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
        <h1>⚖️ KYC & Compliance Agents</h1>
        <p>Choose your compliance assistant to get started</p>
      </div>
      
      <div className="agents-grid">
        {kycAgents.map((agent) => (
          <div key={agent.id} className={`agent-card ${agent.status}`}>
            <div className="agent-header">
              <h3>{agent.title}</h3>
              <p className="agent-description">{agent.description}</p>
              {agent.status === 'coming_soon' && (
                <span className="status-badge">Coming Soon</span>
              )}
            </div>
            
            <div className="agent-features">
              <h4>Key Features:</h4>
              <ul>
                {agent.features.map((feature, index) => (
                  <li key={index}>
                    {agent.status === 'active' ? '✓' : '🔄'} {feature}
                  </li>
                ))}
              </ul>
            </div>
            
            <button 
              className={`launch-agent-btn ${agent.status === 'coming_soon' ? 'coming-soon' : ''}`}
              onClick={() => {
                console.log('🚀 KYCAgentsDashboard: Launch button clicked for agent:', agent.id);
                setActiveAgent(agent.id);
              }}
              disabled={agent.status === 'coming_soon'}
            >
              {agent.status === 'active' 
                ? `Launch ${agent.title.split(' ')[1]} Agent`
                : 'Preview Features'
              }
            </button>
          </div>
        ))}
      </div>

      <div className="dashboard-footer">
        <div className="usage-stats">
          <h4>🛡️ Compliance Overview</h4>
          <p>Comprehensive KYC and compliance automation for financial services</p>
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-number">2</span>
              <span className="stat-label">Active Agents</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">4</span>
              <span className="stat-label">Coming Soon</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">100%</span>
              <span className="stat-label">Regulatory Compliant</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default KYCAgentsDashboard;