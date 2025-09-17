import React, { useState } from 'react';
import OperationsChat from '../components/operations/OperationsChat';
import bullionLogo from '../assets/bullionagentslogo.png';

const OperationsAgentsDashboard = ({ onNavigate }) => {
  const [activeAgent, setActiveAgent] = useState(null);

  const operationsAgents = [
    {
      id: 'operations',
      title: '🔧 Operations Manager',
      description: 'Comprehensive customer service and operational workflows',
      features: ['Customer order processing', 'Payment verification', 'Shipping coordination', 'SOP compliance validation', 'Customer inquiries'],
      component: OperationsChat
    }
  ];

  if (activeAgent) {
    const agent = operationsAgents.find(a => a.id === activeAgent);
    const AgentComponent = agent.component;
    
    return (
      <div className="dashboard-container">
        <div className="dashboard-header">
          <button 
            className="back-button"
            onClick={() => setActiveAgent(null)}
          >
            ← Back to Operations Agents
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
        <h1>🔧 Operations & Customer Service Agents</h1>
        <p>Choose your operations agent to get started</p>
      </div>
      
      <div className="agents-grid">
        {operationsAgents.map((agent) => (
          <div key={agent.id} className={`agent-card ${agent.demoOnly ? 'demo-card' : ''}`}>
            <div className="agent-header">
              <h3>{agent.title}</h3>
              <p className="agent-description">{agent.description}</p>
              {agent.demoOnly && (
                <div className="demo-badge">
                  <span>🎯 Demo Showcase</span>
                </div>
              )}
            </div>

            <div className="agent-features">
              <h4>Key Features:</h4>
              <ul>
                {agent.features.map((feature, index) => (
                  <li key={index}>✓ {feature}</li>
                ))}
              </ul>
            </div>

            {agent.integrationOptions && (
              <div className="integration-options">
                <h4>🔌 Integration Options:</h4>
                <div className="integration-tags">
                  {agent.integrationOptions.map((option, index) => (
                    <span key={index} className="integration-tag">{option}</span>
                  ))}
                </div>
              </div>
            )}

            {agent.architecture && (
              <div className="architecture-info">
                <h4>🏗️ Architecture:</h4>
                <p className="architecture-text">{agent.architecture}</p>
              </div>
            )}

            <button
              className={`launch-agent-btn ${agent.demoOnly ? 'demo-btn' : ''}`}
              onClick={() => setActiveAgent(agent.id)}
            >
              {agent.demoOnly ? 'View Demo Scenario' : 'Launch Operations Agent'}
            </button>
          </div>
        ))}
      </div>

      <div className="dashboard-footer">
        <div className="usage-stats">
          <h4>📈 Operations Overview</h4>
          <p>Operations agents handle customer service, order processing, and workflow management with SOP compliance</p>
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-number">24/7</span>
              <span className="stat-label">Customer Support</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">SOP</span>
              <span className="stat-label">Compliance Validated</span>
            </div>
            <div className="stat-item">
              <span className="stat-number">AI</span>
              <span className="stat-label">Powered Workflows</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default OperationsAgentsDashboard;