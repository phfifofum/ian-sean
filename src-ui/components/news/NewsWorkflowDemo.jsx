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
      title: 'Source Monitoring',
      description: 'Monitor RSS feeds, news APIs, and industry sources for relevant content',
      type: 'monitoring',
      duration: 3000
    },
    {
      id: 2,
      title: 'Content Discovery',
      description: 'Search and filter content based on relevance, credibility, and timeliness',
      type: 'discovery',
      duration: 3500
    },
    {
      id: 3,
      title: 'Market Analysis',
      description: 'Analyze trends, patterns, and implications of gathered information',
      type: 'analysis',
      duration: 4000
    },
    {
      id: 4,
      title: 'Content Creation',
      description: 'Generate professional content tailored to audience and format requirements',
      type: 'creation',
      duration: 4500
    },
    {
      id: 5,
      title: 'Quality Review',
      description: 'Review content for accuracy, compliance, and brand alignment',
      type: 'review',
      duration: 3500
    },
    {
      id: 6,
      title: 'Distribution',
      description: 'Publish content across appropriate channels and platforms',
      type: 'distribution',
      duration: 3000
    },
    {
      id: 7,
      title: 'Performance Tracking',
      description: 'Monitor engagement metrics and audience response',
      type: 'tracking',
      duration: 2500
    },
    {
      id: 8,
      title: 'Content Complete',
      description: 'Content successfully delivered with full analytics reporting',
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
        case 'monitoring': IconComponent = GlobeAltIcon; break;
        case 'discovery': IconComponent = MagnifyingGlassIcon; break;
        case 'analysis': IconComponent = ChartBarIcon; break;
        case 'creation': IconComponent = PencilIcon; break;
        case 'review': IconComponent = CheckBadgeIcon; break;
        case 'distribution': IconComponent = ShareIcon; break;
        case 'tracking': IconComponent = DocumentTextIcon; break;
        case 'completion': IconComponent = FlagIcon; break;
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
      alignItems: 'flex-start',
      justifyContent: 'center',
      zIndex: 10000,
      padding: '120px 20px 80px 20px'
    }}>
      <div style={{
        backgroundColor: 'white',
        borderRadius: '12px',
        width: '100%',
        maxWidth: '900px',
        maxHeight: '80vh',
        overflow: 'auto',
        padding: '24px',
        boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)'
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '24px',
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

        {!selectedScenario ? (
          // Scenario Selection
          <div>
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
                  onClick={() => setSelectedScenario({...scenario, key})}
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
          </div>
        ) : (
          // Workflow Demo
          <div>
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
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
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
                        marginBottom: '2px'
                      }}>
                        {step.title}
                      </div>
                      <div style={{
                        fontSize: '12px',
                        color: '#64748b',
                        lineHeight: '1.3'
                      }}>
                        {step.description}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Expected Outcome */}
            {currentStep >= workflowSteps.length && (
              <div style={{
                backgroundColor: '#f0fdf4',
                border: '2px solid #22c55e',
                borderRadius: '8px',
                padding: '16px',
                marginBottom: '24px'
              }}>
                <h4 style={{
                  margin: '0 0 12px 0',
                  fontSize: '16px',
                  fontWeight: '600',
                  color: '#15803d'
                }}>
                  Expected Outcome
                </h4>
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
                  gap: '12px',
                  fontSize: '14px'
                }}>
                  <div><strong>Action:</strong> {selectedScenario.outcome.action}</div>
                  <div><strong>Status:</strong> {selectedScenario.outcome.status}</div>
                  <div><strong>Engagement:</strong> {selectedScenario.outcome.engagement_score}</div>
                  <div><strong>Reach:</strong> {selectedScenario.outcome.reach}</div>
                  <div style={{ gridColumn: 'span 2' }}><strong>Files Created:</strong> {selectedScenario.outcome.files_created}</div>
                </div>
              </div>
            )}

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
      </div>
    </div>
  );
};

export default NewsWorkflowDemo;