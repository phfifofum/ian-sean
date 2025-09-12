import React, { useState, useEffect } from 'react';
import {
  GlobeAltIcon,
  MagnifyingGlassIcon,
  ChartBarIcon,
  PencilIcon,
  CheckBadgeIcon,
  ShareIcon,
  DocumentTextIcon,
  FlagIcon,
  BoltIcon
} from '@heroicons/react/24/outline';

const NewsWorkflowDemo = ({ isOpen, onClose }) => {
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [activeTab, setActiveTab] = useState('input');

  const scenarios = {
    market_report: {
      name: 'Daily Market Report',
      description: 'Comprehensive analysis of precious metals market trends and key developments',
      color: '#3b82f6',
      project: {
        topic: 'Gold Market Analysis',
        sources: '15+ Financial News Sources',
        report_type: 'Daily Market Intelligence',
        target_audience: 'Investment Clients',
        content_length: '2,500 words',
        delivery_format: 'PDF Report + Email'
      },
      outcome: {
        action: 'Report Published',
        status: 'DELIVERED',
        engagement_score: '94.8%',
        reach: '1,250 subscribers',
        files_created: 'market_report.pdf, summary_email.html, social_posts.json'
      }
    },
    linkedin_content: {
      name: 'LinkedIn Thought Leadership',
      description: 'Professional content creation for executive thought leadership on precious metals',
      color: '#0077b5',
      project: {
        topic: 'Central Bank Gold Purchases',
        sources: '8 Industry Publications',
        report_type: 'LinkedIn Article + Posts',
        target_audience: 'Industry Professionals',
        content_length: '1,200 words + 5 posts',
        delivery_format: 'LinkedIn Native + Cross-posts'
      },
      outcome: {
        action: 'Content Published',
        status: 'LIVE',
        engagement_score: '87.3%',
        reach: '3,400 connections',
        files_created: 'linkedin_article.md, social_calendar.json, engagement_metrics.json'
      }
    },
    breaking_news: {
      name: 'Breaking News Alert',
      description: 'Rapid response to significant market events with immediate analysis',
      color: '#ef4444',
      project: {
        topic: 'Federal Reserve Policy Change',
        sources: '12 Real-time Sources',
        report_type: 'Breaking News Brief',
        target_audience: 'Active Traders',
        content_length: '800 words',
        delivery_format: 'Email Alert + SMS'
      },
      outcome: {
        action: 'Alert Distributed',
        status: 'URGENT_SENT',
        engagement_score: '98.1%',
        reach: '2,750 subscribers',
        files_created: 'breaking_alert.html, sms_summary.txt, follow_up_schedule.json'
      }
    },
    weekly_digest: {
      name: 'Weekly Market Digest',
      description: 'Curated weekly summary of key developments in precious metals markets',
      color: '#10b981',
      project: {
        topic: 'Precious Metals Weekly',
        sources: '25+ Global Sources',
        report_type: 'Weekly Digest',
        target_audience: 'General Subscribers',
        content_length: '3,200 words',
        delivery_format: 'Newsletter + Website'
      },
      outcome: {
        action: 'Digest Published',
        status: 'SCHEDULED',
        engagement_score: '91.6%',
        reach: '4,100 subscribers',
        files_created: 'weekly_digest.html, web_article.md, newsletter_stats.json'
      }
    },
    client_briefing: {
      name: 'Client Briefing Materials',
      description: 'Custom research and presentation materials for high-value client meetings',
      color: '#8b5cf6',
      project: {
        topic: 'Silver Investment Outlook',
        sources: '10 Premium Sources',
        report_type: 'Executive Briefing',
        target_audience: 'VIP Clients',
        content_length: '1,800 words + Charts',
        delivery_format: 'PowerPoint + Executive Summary'
      },
      outcome: {
        action: 'Briefing Delivered',
        status: 'CLIENT_READY',
        engagement_score: '96.7%',
        reach: '25 VIP clients',
        files_created: 'client_briefing.pptx, exec_summary.pdf, talking_points.docx'
      }
    }
  };

  const workflowSteps = [
    {
      id: 1,
      title: 'News Master Supervisor',
      description: 'Master supervisor analyzes request and routes to appropriate specialized agent',
      type: 'supervisor',
      duration: 2500
    },
    {
      id: 2,
      title: 'Agent Routing',
      description: 'Routing decision made based on content type and requirements',
      type: 'routing',
      duration: 2000
    },
    {
      id: 3,
      title: 'Content Agent Processing',
      description: 'Specialized agent (Comprehensive/LinkedIn/Short Form) processes the request',
      type: 'processing',
      duration: 4500
    },
    {
      id: 4,
      title: 'Search & Source Analysis',
      description: 'Multi-source research and content discovery from news databases',
      type: 'search',
      duration: 4000
    },
    {
      id: 5,
      title: 'Article Analysis',
      description: 'Deep analysis of relevant articles and market intelligence',
      type: 'analysis',
      duration: 4000
    },
    {
      id: 6,
      title: 'Content Generation',
      description: 'AI-powered content creation based on analysis results',
      type: 'generation',
      duration: 3500
    },
    {
      id: 7,
      title: 'Final Synthesis',
      description: 'Quality review and final formatting of generated content',
      type: 'synthesis',
      duration: 3000
    },
    {
      id: 8,
      title: 'Workflow Complete',
      description: 'Content delivered with source citations and performance metrics',
      type: 'completion',
      duration: 2000
    }
  ];

  const getStepIcon = (type, isActive, isCompleted) => {
    const baseStyle = {
      width: '40px',
      height: '40px',
      borderRadius: '50%',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'all 0.3s ease'
    };

    let bgColor, iconColor, IconComponent;
    
    if (isCompleted) {
      bgColor = '#22c55e';
      iconColor = 'white';
      IconComponent = CheckBadgeIcon;
    } else if (isActive) {
      bgColor = selectedScenario?.color || '#3b82f6';
      iconColor = 'white';
      IconComponent = BoltIcon;
    } else {
      bgColor = '#f1f5f9';
      iconColor = '#64748b';
      
      switch (type) {
        case 'supervisor': IconComponent = DocumentTextIcon; break;  // News Master Supervisor
        case 'routing': IconComponent = ShareIcon; break;            // Agent Routing
        case 'processing': IconComponent = BoltIcon; break;          // Content Agent Processing
        case 'search': IconComponent = MagnifyingGlassIcon; break;   // Search & Source Analysis
        case 'analysis': IconComponent = ChartBarIcon; break;        // Article Analysis
        case 'generation': IconComponent = PencilIcon; break;        // Content Generation
        case 'synthesis': IconComponent = CheckBadgeIcon; break;     // Final Synthesis
        case 'completion': IconComponent = FlagIcon; break;          // Workflow Complete
        default: IconComponent = GlobeAltIcon; break;
      }
    }

    return (
      <div style={{...baseStyle, backgroundColor: bgColor}}>
        <IconComponent style={{width: '20px', height: '20px', color: iconColor}} />
      </div>
    );
  };

  const startDemo = () => {
    if (!selectedScenario) return;
    
    setIsRunning(true);
    setCurrentStep(1);
    
    const runStep = (stepIndex) => {
      if (stepIndex > workflowSteps.length) {
        setIsRunning(false);
        setActiveTab('results'); // Auto-navigate to results tab when complete
        return;
      }
      
      setCurrentStep(stepIndex);
      
      const step = workflowSteps[stepIndex - 1];
      setTimeout(() => {
        runStep(stepIndex + 1);
      }, step.duration);
    };
    
    runStep(1);
  };

  const resetDemo = () => {
    setIsRunning(false);
    setCurrentStep(0);
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    if (tab === 'input') {
      resetDemo();
      setSelectedScenario(null);
    } else if (tab === 'flow' && !selectedScenario) {
      // If no scenario selected, pick the first one for flow view
      setSelectedScenario({...Object.values(scenarios)[0], key: Object.keys(scenarios)[0]});
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: '0',
      left: '0',
      right: '0',
      bottom: '0',
      backgroundColor: 'rgba(0, 0, 0, 0.5)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 10000,
      padding: '20px'
    }}>
      <div style={{
        backgroundColor: 'white',
        borderRadius: '12px',
        width: '80%',
        height: '80%',
        display: 'flex',
        flexDirection: 'column',
        padding: '24px',
        boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)'
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '0px',
          paddingBottom: '16px',
          borderBottom: '1px solid #e2e8f0'
        }}>
          <h2 style={{
            margin: '0',
            fontSize: '24px',
            fontWeight: '600',
            color: '#1e293b'
          }}>
            News & Communication Workflow Demo
          </h2>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              border: 'none',
              fontSize: '24px',
              cursor: 'pointer',
              color: '#64748b',
              padding: '4px'
            }}
          >
            ×
          </button>
        </div>

        {/* Tab Navigation */}
        <div style={{
          display: 'flex',
          borderBottom: '2px solid #f1f5f9',
          marginBottom: '24px'
        }}>
          {['input', 'flow', 'results'].map(tab => (
            <button
              key={tab}
              onClick={() => handleTabChange(tab)}
              style={{
                flex: '1',
                padding: '12px 16px',
                border: 'none',
                backgroundColor: 'transparent',
                fontSize: '16px',
                fontWeight: '600',
                color: activeTab === tab ? '#3b82f6' : '#64748b',
                borderBottom: activeTab === tab ? '2px solid #3b82f6' : '2px solid transparent',
                cursor: 'pointer',
                transition: 'all 0.3s ease',
                textTransform: 'capitalize'
              }}
              onMouseOver={(e) => {
                if (activeTab !== tab) {
                  e.target.style.color = '#1e293b';
                }
              }}
              onMouseOut={(e) => {
                if (activeTab !== tab) {
                  e.target.style.color = '#64748b';
                }
              }}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          {activeTab === 'input' && (
            // Input Tab - Scenario Selection
            <div style={{ flex: 1, overflow: 'auto', padding: '0 4px' }}>
            <h3 style={{
              fontSize: '18px',
              fontWeight: '600',
              marginBottom: '16px',
              color: '#374151'
            }}>
              Select Demo Scenario
            </h3>
            
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
              gap: '16px',
              marginBottom: '24px'
            }}>
              {Object.entries(scenarios).map(([key, scenario]) => (
                <div
                  key={key}
                  onClick={() => {
                    setSelectedScenario({...scenario, key});
                    setActiveTab('flow');
                  }}
                  style={{
                    border: '2px solid #e2e8f0',
                    borderRadius: '8px',
                    padding: '16px',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    backgroundColor: 'white'
                  }}
                  onMouseOver={(e) => {
                    e.target.style.borderColor = scenario.color;
                    e.target.style.backgroundColor = scenario.color + '05';
                  }}
                  onMouseOut={(e) => {
                    e.target.style.borderColor = '#e2e8f0';
                    e.target.style.backgroundColor = 'white';
                  }}
                >
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    marginBottom: '8px'
                  }}>
                    <div style={{
                      width: '12px',
                      height: '12px',
                      borderRadius: '50%',
                      backgroundColor: scenario.color,
                      marginRight: '8px'
                    }}></div>
                    <h4 style={{
                      margin: '0',
                      fontSize: '16px',
                      fontWeight: '600',
                      color: '#1e293b'
                    }}>
                      {scenario.name}
                    </h4>
                  </div>
                  <p style={{
                    margin: '0',
                    fontSize: '14px',
                    color: '#64748b',
                    lineHeight: '1.4'
                  }}>
                    {scenario.description}
                  </p>
                  <div style={{
                    marginTop: '12px',
                    fontSize: '12px',
                    color: '#64748b'
                  }}>
                    Topic: {scenario.project.topic}<br/>
                    Format: {scenario.project.report_type}
                  </div>
                </div>
              ))}
            </div>
            <div style={{
              display: 'flex',
              justifyContent: 'center',
              gap: '12px',
              marginTop: '24px'
            }}>
              <button
                onClick={() => {
                  if (!selectedScenario) {
                    setSelectedScenario({...Object.values(scenarios)[0], key: Object.keys(scenarios)[0]});
                  }
                  setActiveTab('flow');
                }}
                style={{
                  backgroundColor: '#3b82f6',
                  color: 'white',
                  border: 'none',
                  padding: '12px 24px',
                  borderRadius: '8px',
                  fontSize: '16px',
                  fontWeight: '600',
                  cursor: 'pointer',
                  transition: 'background-color 0.3s ease'
                }}
              >
                {selectedScenario ? 'View Current Workflow' : 'Start Demo with Sample Scenario'}
              </button>
            </div>
            </div>
          )}

          {activeTab === 'flow' && (
            // Flow Tab - Workflow Demo
            <div style={{ flex: 1, overflow: 'auto', padding: '0 4px' }}>
            {/* Scenario Info */}
            <div style={{
              backgroundColor: selectedScenario.color + '10',
              border: `1px solid ${selectedScenario.color}30`,
              borderRadius: '8px',
              padding: '16px',
              marginBottom: '24px'
            }}>
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start',
                marginBottom: '8px'
              }}>
                <h3 style={{
                  margin: '0',
                  fontSize: '18px',
                  fontWeight: '600',
                  color: '#1e293b'
                }}>
                  {selectedScenario.name}
                </h3>
                <button
                  onClick={() => {
                    setSelectedScenario(null);
                    resetDemo();
                  }}
                  style={{
                    backgroundColor: 'transparent',
                    border: `1px solid ${selectedScenario.color}`,
                    color: selectedScenario.color,
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '12px',
                    cursor: 'pointer'
                  }}
                >
                  Change Scenario
                </button>
              </div>
              <div style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '16px',
                fontSize: '14px'
              }}>
                <div>
                  <strong>Topic:</strong> {selectedScenario.project.topic}<br/>
                  <strong>Sources:</strong> {selectedScenario.project.sources}<br/>
                  <strong>Type:</strong> {selectedScenario.project.report_type}
                </div>
                <div>
                  <strong>Audience:</strong> {selectedScenario.project.target_audience}<br/>
                  <strong>Length:</strong> {selectedScenario.project.content_length}<br/>
                  <strong>Format:</strong> {selectedScenario.project.delivery_format}
                </div>
              </div>
            </div>

            {/* Workflow Steps */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
              gap: '12px',
              marginBottom: '24px'
            }}>
              {workflowSteps.map((step, index) => {
                const isActive = isRunning && currentStep === step.id;
                const isCompleted = currentStep > step.id;
                
                return (
                  <div
                    key={step.id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      padding: '12px',
                      backgroundColor: isActive ? selectedScenario.color + '10' : (isCompleted ? '#f0fdf4' : '#f8fafc'),
                      border: isActive ? `2px solid ${selectedScenario.color}` : (isCompleted ? '2px solid #22c55e' : '2px solid #e2e8f0'),
                      borderRadius: '8px',
                      transition: 'all 0.3s ease'
                    }}
                  >
                    {getStepIcon(step.type, isActive, isCompleted)}
                    <div style={{ marginLeft: '12px', flex: 1 }}>
                      <div style={{
                        fontWeight: '600',
                        fontSize: '14px',
                        color: isActive || isCompleted ? '#1e293b' : '#64748b',
                        marginBottom: '2px',
                        wordWrap: 'break-word',
                        overflowWrap: 'break-word',
                        hyphens: 'auto'
                      }}>
                        {step.title}
                      </div>
                      <div style={{
                        fontSize: '12px',
                        color: '#64748b',
                        lineHeight: '1.3',
                        wordWrap: 'break-word',
                        overflowWrap: 'break-word',
                        hyphens: 'auto'
                      }}>
                        {step.description}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>


            {/* Controls */}
            <div style={{
              display: 'flex',
              justifyContent: 'center',
              gap: '12px'
            }}>
              <button
                onClick={startDemo}
                disabled={isRunning}
                style={{
                  backgroundColor: isRunning ? '#94a3b8' : selectedScenario.color,
                  color: 'white',
                  border: 'none',
                  padding: '12px 24px',
                  borderRadius: '8px',
                  fontSize: '16px',
                  fontWeight: '600',
                  cursor: isRunning ? 'not-allowed' : 'pointer',
                  transition: 'background-color 0.3s ease'
                }}
              >
                {isRunning ? 'Running Demo...' : 'Start Demo'}
              </button>
              
              {(currentStep > 0) && (
                <button
                  onClick={resetDemo}
                  disabled={isRunning}
                  style={{
                    backgroundColor: 'white',
                    color: selectedScenario.color,
                    border: `2px solid ${selectedScenario.color}`,
                    padding: '10px 24px',
                    borderRadius: '8px',
                    fontSize: '16px',
                    fontWeight: '600',
                    cursor: isRunning ? 'not-allowed' : 'pointer',
                    opacity: isRunning ? '0.6' : '1'
                  }}
                >
                  Reset
                </button>
              )}
              
            </div>
            </div>
          )}

          {activeTab === 'results' && selectedScenario && (
            // Results Tab - Scenario-Specific Results
            <div style={{ flex: 1, overflow: 'auto', padding: '0 4px' }}>
              {currentStep >= workflowSteps.length ? (
                <div>
                  {/* Success Header */}
                  <div style={{
                    backgroundColor: '#f0fdf4',
                    border: '2px solid #22c55e',
                    borderRadius: '8px',
                    padding: '24px',
                    marginBottom: '24px',
                    textAlign: 'center'
                  }}>
                    <h4 style={{
                      margin: '0 0 16px 0',
                      fontSize: '28px',
                      fontWeight: '600',
                      color: '#15803d'
                    }}>
                      📰 {selectedScenario.name} Complete
                    </h4>
                    <p style={{
                      margin: '0',
                      fontSize: '16px',
                      color: '#059669'
                    }}>
                      Content successfully created and delivered in {(workflowSteps.reduce((acc, step) => acc + step.duration, 0) / 1000).toFixed(1)} seconds
                    </p>
                  </div>

                  {/* Scenario-Specific Sample Content */}
                  <div style={{
                    backgroundColor: 'white',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                    padding: '20px',
                    marginBottom: '24px'
                  }}>
                    <h5 style={{
                      margin: '0 0 16px 0',
                      fontSize: '18px',
                      fontWeight: '600',
                      color: '#1e293b'
                    }}>
                      📝 Generated Content Preview
                    </h5>
                    <div style={{
                      backgroundColor: '#f8fafc',
                      border: '1px solid #e2e8f0',
                      borderRadius: '6px',
                      padding: '16px',
                      fontSize: '14px',
                      lineHeight: '1.6'
                    }}>
                      {selectedScenario.key === 'market_report' && (
                        <div>
                          <strong>DAILY GOLD MARKET INTELLIGENCE - {new Date().toLocaleDateString()}</strong><br/><br/>
                          <strong>Executive Summary:</strong><br/>
                          Gold prices consolidated near $2,145/oz as markets digest Fed policy signals and assess global economic conditions. Central bank purchases remain robust, providing fundamental support for precious metals.<br/><br/>
                          
                          <strong>Key Market Developments:</strong><br/>
                          • Federal Reserve maintains hawkish stance on inflation<br/>
                          • Central bank gold purchases up 15% quarter-over-quarter<br/>
                          • Technical resistance at $2,150 remains intact<br/>
                          • Silver/gold ratio suggests potential silver outperformance<br/><br/>
                          
                          <strong>Investment Recommendation:</strong><br/>
                          Maintain overweight allocation to precious metals with focus on gold and selective silver exposure. Target allocation: 8-12% of portfolio.
                        </div>
                      )}
                      
                      {selectedScenario.key === 'linkedin_content' && (
                        <div>
                          <strong>LINKEDIN ARTICLE: "Central Banks Double Down on Gold"</strong><br/><br/>
                          The world's central banks have accelerated their gold purchasing programs, adding over 800 tonnes in Q4 alone. This unprecedented buying surge reflects growing concerns about currency stability and the need for monetary diversification.<br/><br/>
                          
                          <strong>Key insights:</strong><br/>
                          💰 China leads with 180 tonnes purchased<br/>
                          🌍 Emerging markets drive 70% of demand<br/>
                          📈 Gold reserves now 15% of total CB holdings<br/><br/>
                          
                          What this means for your portfolio: Central bank behavior often precedes retail investor trends by 6-12 months. Consider positioning now.<br/><br/>
                          
                          <em>#Gold #CentralBanks #InvestmentStrategy #PreciousMetals</em>
                        </div>
                      )}
                      
                      {selectedScenario.key === 'breaking_news' && (
                        <div>
                          <strong>🚨 BREAKING: Fed Signals Policy Shift</strong><br/><br/>
                          <strong>URGENT MARKET ALERT</strong><br/>
                          Federal Reserve Chairman just indicated potential pause in rate hikes, sending gold prices surging $25 in after-hours trading.<br/><br/>
                          
                          <strong>Immediate Impact:</strong><br/>
                          • Gold: +1.2% to $2,170/oz<br/>
                          • Silver: +2.1% to $26.40/oz<br/>
                          • Mining stocks: +3.5% average<br/><br/>
                          
                          <strong>Action Items:</strong><br/>
                          ✓ Review stop-loss orders<br/>
                          ✓ Consider profit-taking levels<br/>
                          ✓ Monitor breakout above $2,150 resistance<br/><br/>
                          
                          <em>This alert was generated and distributed within 3 minutes of the announcement.</em>
                        </div>
                      )}
                      
                      {selectedScenario.key === 'weekly_digest' && (
                        <div>
                          <strong>WEEKLY PRECIOUS METALS DIGEST - Week of {new Date().toLocaleDateString()}</strong><br/><br/>
                          
                          <strong>This Week's Highlights:</strong><br/>
                          📊 Market Performance: Gold +1.8%, Silver +3.2%, Platinum -0.5%<br/>
                          📰 Top Stories: Fed policy uncertainty, Chinese demand surge, mining supply concerns<br/>
                          💼 Fund Flows: ETFs see $340M inflows, largest since March<br/><br/>
                          
                          <strong>Week Ahead:</strong><br/>
                          • Tuesday: Fed minutes release (2:00 PM ET)<br/>
                          • Thursday: ECB policy decision<br/>
                          • Friday: Non-farm payrolls report<br/><br/>
                          
                          <strong>Technical Outlook:</strong><br/>
                          Gold testing key resistance at $2,150. Break above targets $2,200. Support at $2,100.
                        </div>
                      )}
                      
                      {selectedScenario.key === 'client_briefing' && (
                        <div>
                          <strong>EXECUTIVE BRIEFING: Silver Investment Outlook 2024</strong><br/><br/>
                          
                          <strong>Investment Thesis:</strong><br/>
                          Silver presents compelling risk-adjusted returns driven by industrial demand growth and monetary debasement concerns.<br/><br/>
                          
                          <strong>Key Investment Points:</strong><br/>
                          1. Industrial demand projected +12% (solar, electronics)<br/>
                          2. Supply constraints from major producers<br/>
                          3. Gold/silver ratio at historic premium (75:1)<br/>
                          4. Central bank diversification supporting precious metals<br/><br/>
                          
                          <strong>Recommended Allocation:</strong><br/>
                          • Core position: 3-5% portfolio weight<br/>
                          • Implementation: 60% physical, 40% mining equity<br/>
                          • Timeline: 12-24 month investment horizon<br/><br/>
                          
                          <strong>Risk Factors:</strong> Economic recession, dollar strength, regulatory changes
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Performance Metrics */}
                  <div style={{
                    backgroundColor: 'white',
                    border: '2px solid #22c55e',
                    borderRadius: '8px',
                    padding: '20px',
                    marginBottom: '24px'
                  }}>
                    <h5 style={{
                      margin: '0 0 16px 0',
                      fontSize: '18px',
                      fontWeight: '600',
                      color: '#15803d'
                    }}>
                      📊 Delivery Metrics
                    </h5>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                      gap: '16px',
                      marginBottom: '16px'
                    }}>
                      <div style={{
                        padding: '16px',
                        backgroundColor: '#f0fdf4',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: '1px solid #dcfce7'
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#15803d', marginBottom: '4px' }}>
                          {selectedScenario.outcome.status}
                        </div>
                        <div style={{ fontSize: '12px', color: '#059669', fontWeight: '600' }}>Status</div>
                      </div>
                      <div style={{
                        padding: '16px',
                        backgroundColor: '#eff6ff',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: '1px solid #dbeafe'
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#1d4ed8', marginBottom: '4px' }}>
                          {selectedScenario.outcome.engagement_score}
                        </div>
                        <div style={{ fontSize: '12px', color: '#2563eb', fontWeight: '600' }}>Engagement</div>
                      </div>
                      <div style={{
                        padding: '16px',
                        backgroundColor: '#fef3c7',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: '1px solid #fed7aa'
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#d97706', marginBottom: '4px' }}>
                          {selectedScenario.outcome.reach}
                        </div>
                        <div style={{ fontSize: '12px', color: '#ea580c', fontWeight: '600' }}>Reach</div>
                      </div>
                    </div>
                    
                    <div style={{ 
                      padding: '16px',
                      backgroundColor: '#f8fafc',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0'
                    }}>
                      <strong>Files Generated:</strong><br/>
                      <span style={{ color: '#64748b', fontSize: '14px' }}>{selectedScenario.outcome.files_created}</span>
                    </div>
                  </div>

                  {/* Actions */}
                  <div style={{
                    display: 'flex',
                    justifyContent: 'center',
                    gap: '12px'
                  }}>
                    <button
                      onClick={() => {
                        setActiveTab('input');
                        setSelectedScenario(null);
                        resetDemo();
                      }}
                      style={{
                        backgroundColor: '#3b82f6',
                        color: 'white',
                        border: 'none',
                        padding: '12px 24px',
                        borderRadius: '8px',
                        fontSize: '16px',
                        fontWeight: '600',
                        cursor: 'pointer'
                      }}
                    >
                      Try Another Scenario
                    </button>
                    <button
                      onClick={() => {
                        setActiveTab('flow');
                        resetDemo();
                      }}
                      style={{
                        backgroundColor: 'white',
                        color: selectedScenario.color,
                        border: `2px solid ${selectedScenario.color}`,
                        padding: '10px 24px',
                        borderRadius: '8px',
                        fontSize: '16px',
                        fontWeight: '600',
                        cursor: 'pointer'
                      }}
                    >
                      Run Again
                    </button>
                  </div>
                </div>
              ) : (
                <div style={{
                  textAlign: 'center',
                  color: '#64748b',
                  fontSize: '18px',
                  marginTop: '100px'
                }}>
                  <div style={{ marginBottom: '24px', fontSize: '48px' }}>📰</div>
                  <p>Complete the content workflow to see detailed results</p>
                  <button
                    onClick={() => setActiveTab('flow')}
                    style={{
                      backgroundColor: '#3b82f6',
                      color: 'white',
                      border: 'none',
                      padding: '12px 24px',
                      borderRadius: '8px',
                      fontSize: '16px',
                      fontWeight: '600',
                      cursor: 'pointer'
                    }}
                  >
                    Go to Flow Tab
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default NewsWorkflowDemo;