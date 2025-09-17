import React, { useState, useEffect } from 'react';
import {
  TruckIcon,
  ClockIcon,
  ExclamationTriangleIcon,
  CheckBadgeIcon,
  BoltIcon,
  DocumentTextIcon,
  ShieldCheckIcon,
  FlagIcon,
  ScaleIcon,
  UserGroupIcon,
  CurrencyDollarIcon,
  BuildingOfficeIcon,
  ArchiveBoxIcon,
  CalendarDaysIcon,
  ClipboardDocumentListIcon,
  ChartBarIcon,
  BanknotesIcon,
  CalendarIcon,
  EnvelopeIcon
} from '@heroicons/react/24/outline';

const AIPrioritizationDemo = ({ isOpen, onClose }) => {
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [activeTab, setActiveTab] = useState('input');

  const scenarios = {
    new_customer_handling: {
      name: 'New Customer Handling',
      description: 'Agent detects new customer emails, auto-prioritizes, and sends acknowledgments',
      color: '#3B82F6',
      communications: [
        {
          id: 'EMAIL-001',
          sender: 'sarah.chen@northstarwealth.com',
          type: 'New Customer Inquiry',
          subject: 'Investment-grade gold purchase inquiry',
          value: '$1.2M potential',
          status: 'New Customer Detected',
          priority_score: 85,
          action: 'Auto-acknowledgment sent, priority queue'
        },
        {
          id: 'EMAIL-002',
          sender: 'mike.torres@pinnaclegroup.net',
          type: 'New Customer Inquiry',
          subject: 'Bulk silver purchase for retirement portfolio',
          value: '$850K potential',
          status: 'New Customer Detected',
          priority_score: 80,
          action: 'Welcome packet triggered, sales team notified'
        }
      ],
      outcome: {
        action: 'New Customers Onboarded & Prioritized',
        status: 'ACKNOWLEDGED',
        compliance: 'AUTO_RESPONSE_SENT',
        files_created: 'new_customer_queue.json, acknowledgments_sent.json, sales_notifications.json'
      }
    },
    high_value_detection: {
      name: 'High Value Detection',
      description: 'Agent flags high-value requests, escalates priority, and notifies key staff',
      color: '#EF4444',
      communications: [
        {
          id: 'TEAMS-015',
          sender: 'David Kim - Heritage Bank',
          type: 'Teams Message',
          subject: 'Urgent: $5.2M gold reserve acquisition needed by Friday',
          value: '$5.2M confirmed',
          status: 'HIGH VALUE ALERT',
          priority_score: 100,
          action: 'Executive team notified, dedicated account manager assigned'
        }
      ],
      outcome: {
        action: 'High Value Request Escalated',
        status: 'ESCALATED',
        compliance: 'EXECUTIVE_NOTIFIED',
        files_created: 'high_value_alert.json, executive_notification.json, account_assignment.json'
      }
    },
    high_risk_monitoring: {
      name: 'High Risk Monitoring',
      description: 'Agent identifies risk keywords, triggers alerts, and sends proactive updates',
      color: '#F59E0B',
      communications: [
        {
          id: 'EMAIL-047',
          sender: 'legal@mountainviewcorp.com',
          type: 'Customer Email',
          subject: 'Dispute regarding recent platinum delivery timing',
          value: '$680K order affected',
          status: 'RISK KEYWORDS DETECTED',
          priority_score: 95,
          action: 'Legal team alerted, customer service escalated'
        },
        {
          id: 'TEAMS-023',
          sender: 'Operations Team',
          type: 'Internal Update',
          subject: 'Shipping delays due to customs inspection',
          value: 'Multiple orders affected',
          status: 'OPERATIONAL RISK',
          priority_score: 88,
          action: 'Customers proactively notified, alternatives offered'
        }
      ],
      outcome: {
        action: 'Risk Alerts Processed & Actions Taken',
        status: 'MITIGATED',
        compliance: 'PROACTIVE_RESPONSE',
        files_created: 'risk_alerts.json, legal_notifications.json, customer_updates.json'
      }
    },
    delayed_order_management: {
      name: 'Delayed Order Management',
      description: 'Agent catches delay mentions, assesses impact, and auto-sends customer updates',
      color: '#10B981',
      communications: [
        {
          id: 'INTERNAL-088',
          sender: 'Warehouse System',
          type: 'System Alert',
          subject: 'ORD-78901 shipment delayed 48 hours - security audit',
          value: '$2.1M order',
          status: 'DELAY DETECTED',
          priority_score: 82,
          action: 'Customer auto-notified, compensation package prepared'
        }
      ],
      outcome: {
        action: 'Delay Management & Customer Communication',
        status: 'MANAGED',
        compliance: 'CUSTOMER_INFORMED',
        files_created: 'delay_notifications.json, compensation_offers.json, impact_assessment.json'
      }
    },
    smart_prioritization: {
      name: 'Smart Prioritization',
      description: 'Agent reads all messages, applies business rules, and routes accordingly',
      color: '#8B5CF6',
      communications: [
        {
          id: 'BATCH-047',
          sender: 'Various Sources',
          type: 'Batch Processing',
          subject: '47 incoming messages processed in real-time',
          value: 'Mixed priority levels',
          status: 'INTELLIGENT ROUTING',
          priority_score: 'Variable',
          action: '12 urgent, 23 standard, 12 low priority - all routed'
        }
      ],
      outcome: {
        action: 'Intelligent Message Routing Completed',
        status: 'ROUTED',
        compliance: 'BUSINESS_RULES_APPLIED',
        files_created: 'routing_decisions.json, priority_assignments.json, workflow_distribution.json'
      }
    },
    operations_summaries: {
      name: 'Operations Summaries',
      description: 'Agent generates daily/hourly briefings in Teams channels about orders',
      color: '#06B6D4',
      communications: [
        {
          id: 'SUMMARY-DAILY',
          sender: 'Operations AI Agent',
          type: 'Automated Report',
          subject: 'Daily Operations Briefing - March 15th',
          value: '$12.3M total volume',
          status: 'REPORT GENERATED',
          priority_score: 70,
          action: 'Posted to #operations-updates channel'
        }
      ],
      outcome: {
        action: 'Operations Summary Generated & Distributed',
        status: 'DELIVERED',
        compliance: 'TEAMS_UPDATED',
        files_created: 'daily_summary.json, performance_metrics.json, team_notifications.json'
      }
    }
  };

  const workflowSteps = [
    {
      id: 1,
      title: 'Message Intake',
      description: 'AI receives incoming communications and extracts key information',
      type: 'reception',
      duration: 2500
    },
    {
      id: 2,
      title: 'Content Analysis',
      description: 'Analyze message content, sender, and communication type',
      type: 'analysis',
      duration: 3500
    },
    {
      id: 3,
      title: 'Intent Recognition',
      description: 'Identify customer intent, urgency level, and required actions',
      type: 'risk',
      duration: 3000
    },
    {
      id: 4,
      title: 'Priority Scoring',
      description: 'Calculate priority scores based on value, urgency, and business rules',
      type: 'scoring',
      duration: 4000
    },
    {
      id: 5,
      title: 'Rule Application',
      description: 'Apply business rules and compliance requirements',
      type: 'validation',
      duration: 3500
    },
    {
      id: 6,
      title: 'Routing Decision',
      description: 'Determine optimal routing and assignment of communications',
      type: 'optimization',
      duration: 4500
    },
    {
      id: 7,
      title: 'Auto-Response',
      description: 'Generate and send automated responses and notifications',
      type: 'communication',
      duration: 3000
    },
    {
      id: 8,
      title: 'Escalation Check',
      description: 'Final review for any items requiring supervisor attention',
      type: 'escalation',
      duration: 2500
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
      bgColor = selectedScenario?.color || '#FF6B35';
      iconColor = 'white';
      IconComponent = BoltIcon;
    } else {
      bgColor = '#f1f5f9';
      iconColor = '#64748b';

      switch (type) {
        case 'reception': IconComponent = TruckIcon; break;
        case 'analysis': IconComponent = UserGroupIcon; break;
        case 'risk': IconComponent = ExclamationTriangleIcon; break;
        case 'scoring': IconComponent = ScaleIcon; break;
        case 'validation': IconComponent = CheckBadgeIcon; break;
        case 'optimization': IconComponent = ClockIcon; break;
        case 'communication': IconComponent = DocumentTextIcon; break;
        case 'escalation': IconComponent = FlagIcon; break;
        default: IconComponent = TruckIcon; break;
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
        setActiveTab('results');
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
        width: '85%',
        height: '85%',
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
          marginBottom: '24px',
          paddingBottom: '16px',
          borderBottom: '1px solid #e2e8f0'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '8px',
              backgroundColor: '#FF6B35',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <ScaleIcon style={{ width: '24px', height: '24px', color: 'white' }} />
            </div>
            <div>
              <h2 style={{
                margin: '0',
                fontSize: '24px',
                fontWeight: '600',
                color: '#1e293b'
              }}>
                Operations Agent Demo
              </h2>
              <p style={{
                margin: '4px 0 0 0',
                fontSize: '14px',
                color: '#64748b'
              }}>
                Customer Service Intelligence
              </p>
            </div>
          </div>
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
          borderBottom: '1px solid #e2e8f0',
          marginBottom: '24px'
        }}>
          {['input', 'flow', 'results', 'architecture'].map((tab) => (
            <button
              key={tab}
              onClick={() => handleTabChange(tab)}
              style={{
                padding: '12px 24px',
                border: 'none',
                backgroundColor: 'transparent',
                cursor: 'pointer',
                fontSize: '16px',
                fontWeight: activeTab === tab ? '600' : '400',
                color: activeTab === tab ? '#FF6B35' : '#64748b',
                borderBottom: activeTab === tab ? '2px solid #FF6B35' : '2px solid transparent',
                textTransform: 'capitalize',
                transition: 'all 0.2s ease'
              }}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden'
        }}>
          {/* Input Tab */}
          {activeTab === 'input' && (
            <div style={{
              flex: 1,
              overflowY: 'auto'
            }}>
              <h3 style={{
                fontSize: '18px',
                fontWeight: '600',
                marginBottom: '16px',
                color: '#374151'
              }}>
                Select Operations Agent Scenario
              </h3>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))',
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
                      e.currentTarget.style.borderColor = scenario.color;
                      e.currentTarget.style.backgroundColor = scenario.color + '05';
                    }}
                    onMouseOut={(e) => {
                      e.currentTarget.style.borderColor = '#e2e8f0';
                      e.currentTarget.style.backgroundColor = 'white';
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
                      margin: '0 0 12px 0',
                      fontSize: '14px',
                      color: '#64748b',
                      lineHeight: '1.4'
                    }}>
                      {scenario.description}
                    </p>
                    <div style={{
                      fontSize: '12px',
                      color: '#64748b'
                    }}>
                      <div>Communications: {scenario.communications.length}</div>
                      <div>Type: {scenario.communications[0]?.type || 'Various'}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Flow Tab */}
          {activeTab === 'flow' && selectedScenario && (
            <div style={{
              flex: 1,
              overflowY: 'auto'
            }}>
              {/* Scenario Info */}
              <div style={{
                backgroundColor: selectedScenario.color + '10',
                border: `1px solid ${selectedScenario.color}30`,
                borderRadius: '8px',
                padding: '16px',
                marginBottom: '20px'
              }}>
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  marginBottom: '12px'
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
                      resetDemo();
                      setActiveTab('input');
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

                {/* Orders Grid */}
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                  gap: '12px',
                  fontSize: '13px'
                }}>
                  {selectedScenario.communications.map((comm, index) => (
                    <div key={index} style={{
                      backgroundColor: 'white',
                      padding: '12px',
                      borderRadius: '6px',
                      border: `1px solid ${selectedScenario.color}20`
                    }}>
                      <div style={{fontWeight: '600', marginBottom: '4px'}}>
                        {comm.id} - {comm.sender}
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px' }}>
                        <span>{comm.type}</span> • <span>{comm.value}</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px' }}>
                        <EnvelopeIcon style={{ width: '12px', height: '12px' }} />
                        <span>{comm.subject}</span>
                      </div>
                      <div style={{fontSize: '12px', color: '#64748b', marginTop: '4px'}}>
                        Status: {comm.status} • Priority: {comm.priority_score}
                      </div>
                      <div style={{fontSize: '11px', color: '#6b7280', marginTop: '2px', fontStyle: 'italic'}}>
                        Action: {comm.action}
                      </div>
                    </div>
                  ))}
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
                  {isRunning ? 'Processing Communications...' : 'Start Operations Agent'}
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

          {/* Results Tab */}
          {activeTab === 'results' && selectedScenario && (
            <div style={{
              flex: 1,
              overflowY: 'auto',
              padding: '0 4px'
            }}>
              {currentStep >= workflowSteps.length ? (
                <div>
                  {/* Results Header */}
                  <div style={{
                    backgroundColor: '#f0fdf4',
                    border: '2px solid #22c55e',
                    borderRadius: '8px',
                    padding: '16px',
                    marginBottom: '16px',
                    textAlign: 'center'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <CheckBadgeIcon style={{ width: '20px', height: '20px', color: '#15803d' }} />
                      <h4 style={{
                        margin: '0',
                        fontSize: '20px',
                        fontWeight: '600',
                        color: '#15803d'
                      }}>
                        {selectedScenario.name} Complete
                      </h4>
                    </div>
                    <p style={{
                      margin: '0',
                      fontSize: '13px',
                      color: '#059669'
                    }}>
                      {selectedScenario.communications.length} communications processed • Operations agent workflow completed
                    </p>
                  </div>

                  {/* Priority Results */}
                  <div style={{
                    backgroundColor: 'white',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                    padding: '16px',
                    marginBottom: '16px'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                      <ScaleIcon style={{ width: '16px', height: '16px', color: '#1e293b' }} />
                      <h5 style={{
                        margin: '0',
                        fontSize: '16px',
                        fontWeight: '600',
                        color: '#1e293b'
                      }}>
                        Operations Agent Results
                      </h5>
                    </div>

                    {/* Generic results display using outcome data */}
                    <div style={{ fontSize: '14px', lineHeight: '1.6' }}>
                      {/* Communications Processed */}
                      <div style={{marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px'}}>
                        <EnvelopeIcon style={{ width: '16px', height: '16px', color: '#374151' }} />
                        <strong>Communications Processed:</strong>
                      </div>

                      {selectedScenario.communications.map((comm, index) => (
                        <div key={index} style={{
                          marginBottom: '12px',
                          padding: '12px',
                          backgroundColor: index === 0 ? '#fef3c7' : '#f0f9ff',
                          borderLeft: `4px solid ${selectedScenario.color}`,
                          borderRadius: '4px'
                        }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                            <div style={{
                              width: '20px',
                              height: '20px',
                              backgroundColor: selectedScenario.color,
                              borderRadius: '50%',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              fontSize: '12px',
                              color: 'white',
                              fontWeight: 'bold'
                            }}>
                              {index + 1}
                            </div>
                            <strong>{comm.id} - {comm.sender}</strong>
                          </div>
                          • <strong>Status:</strong> {comm.status}<br/>
                          • <strong>Priority Score:</strong> {comm.priority_score}<br/>
                          • <strong>Action Taken:</strong> {comm.action}<br/>
                          • <strong>Value:</strong> {comm.value}
                        </div>
                      ))}

                      {/* Agent Outcome */}
                      <div style={{marginTop: '16px', padding: '12px', backgroundColor: '#f0fdf4', borderRadius: '6px'}}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                          <CheckBadgeIcon style={{ width: '16px', height: '16px', color: '#374151' }} />
                          <strong>Agent Outcome:</strong>
                        </div>
                        • <strong>Action:</strong> {selectedScenario.outcome.action}<br/>
                        • <strong>Status:</strong> {selectedScenario.outcome.status}<br/>
                        • <strong>Compliance:</strong> {selectedScenario.outcome.compliance}<br/>
                        • <strong>Files Created:</strong> {selectedScenario.outcome.files_created}
                      </div>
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
                        backgroundColor: '#FF6B35',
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
                        color: '#FF6B35',
                        border: '2px solid #FF6B35',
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
                  fontSize: '16px',
                  marginTop: '80px'
                }}>
                  <div style={{ marginBottom: '16px' }}>
                    <div style={{
                      width: '64px',
                      height: '64px',
                      backgroundColor: '#FF6B35',
                      borderRadius: '50%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      margin: '0 auto'
                    }}>
                      <ScaleIcon style={{ width: '32px', height: '32px', color: 'white' }} />
                    </div>
                  </div>
                  <p style={{ marginBottom: '20px' }}>Run the operations agent workflow to see the results</p>
                  <button
                    onClick={() => setActiveTab('flow')}
                    style={{
                      backgroundColor: '#FF6B35',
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

          {/* Architecture Tab */}
          {activeTab === 'architecture' && (
            <div style={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '40px 20px'
            }}>
              {/* Integration Header */}
              <div style={{
                backgroundColor: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: '8px',
                padding: '12px 24px',
                marginBottom: '32px',
                textAlign: 'center'
              }}>
                <div style={{
                  fontSize: '14px',
                  fontWeight: '600',
                  color: '#374151'
                }}>
                  Microsoft Teams or Email app with natural language processing
                </div>
              </div>

              {/* Single Horizontal Diagram */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: '240px 80px 300px 80px 240px',
                gap: '0px',
                alignItems: 'center',
                width: '100%',
                maxWidth: '1000px'
              }}>
                {/* HQ Side */}
                <div style={{
                  backgroundColor: '#dcfce7',
                  padding: '20px',
                  borderRadius: '12px',
                  border: '2px solid #16a34a',
                  textAlign: 'center',
                  height: '280px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center'
                }}>
                  <div style={{
                    width: '40px',
                    height: '40px',
                    backgroundColor: '#16a34a',
                    borderRadius: '50%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    margin: '0 auto 12px'
                  }}>
                    <BuildingOfficeIcon style={{ width: '20px', height: '20px', color: 'white' }} />
                  </div>
                  <h4 style={{
                    margin: '0 0 12px 0',
                    fontSize: '16px',
                    fontWeight: '600',
                    color: '#15803d'
                  }}>
                    HQ-Side Agent
                  </h4>
                  <div style={{ fontSize: '12px', color: '#15803d', lineHeight: '1.5' }}>
                    • Business management software<br/>
                    • Automate customer communication<br/>
                    • Risk & urgency assessment<br/>
                    • Operations dashboard<br/>
                    • Database queries<br/>
                    • Commercial terms & SLA review<br/>
                    • Automatic staff assignment<br/>
                    • Process optimization<br/>
                    • Staff notifications
                  </div>
                </div>

                {/* Connection Arrow 1 - Bidirectional */}
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}>
                  <div style={{
                    width: '60px',
                    height: '3px',
                    backgroundColor: '#94a3b8',
                    position: 'relative'
                  }}>
                    {/* Left arrow */}
                    <div style={{
                      position: 'absolute',
                      left: '-6px',
                      top: '-3px',
                      width: '0',
                      height: '0',
                      borderRight: '12px solid #94a3b8',
                      borderTop: '6px solid transparent',
                      borderBottom: '6px solid transparent'
                    }}></div>
                    {/* Right arrow */}
                    <div style={{
                      position: 'absolute',
                      right: '-6px',
                      top: '-3px',
                      width: '0',
                      height: '0',
                      borderLeft: '12px solid #94a3b8',
                      borderTop: '6px solid transparent',
                      borderBottom: '6px solid transparent'
                    }}></div>
                  </div>
                </div>

                {/* Backend Platform */}
                <div style={{
                  backgroundColor: '#fef7ff',
                  padding: '20px',
                  borderRadius: '12px',
                  border: '2px solid #a855f7',
                  textAlign: 'center',
                  height: '280px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center'
                }}>
                  <div style={{
                    width: '40px',
                    height: '40px',
                    backgroundColor: '#a855f7',
                    borderRadius: '50%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    margin: '0 auto 12px'
                  }}>
                    <ScaleIcon style={{ width: '20px', height: '20px', color: 'white' }} />
                  </div>
                  <h4 style={{
                    margin: '0 0 16px 0',
                    fontSize: '16px',
                    fontWeight: '600',
                    color: '#7c2d12'
                  }}>
                    Unified Backend Platform
                  </h4>

                  <div style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '12px',
                    fontSize: '11px',
                    color: '#a855f7'
                  }}>
                    <div style={{
                      backgroundColor: 'white',
                      padding: '8px',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0'
                    }}>
                      <div style={{ fontWeight: '600', marginBottom: '4px', color: '#7c2d12' }}>
                        Commercial Terms
                      </div>
                      Contract parsing • SLA monitoring
                    </div>

                    <div style={{
                      backgroundColor: 'white',
                      padding: '8px',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0'
                    }}>
                      <div style={{ fontWeight: '600', marginBottom: '4px', color: '#7c2d12' }}>
                        Processing Layer
                      </div>
                      Order orchestration • Workflow automation
                    </div>

                    <div style={{
                      backgroundColor: 'white',
                      padding: '8px',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0'
                    }}>
                      <div style={{ fontWeight: '600', marginBottom: '4px', color: '#7c2d12' }}>
                        Data Integration
                      </div>
                      Database connectivity • Real-time sync
                    </div>
                  </div>
                </div>

                {/* Connection Arrow 2 - Bidirectional */}
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}>
                  <div style={{
                    width: '60px',
                    height: '3px',
                    backgroundColor: '#94a3b8',
                    position: 'relative'
                  }}>
                    {/* Left arrow */}
                    <div style={{
                      position: 'absolute',
                      left: '-6px',
                      top: '-3px',
                      width: '0',
                      height: '0',
                      borderRight: '12px solid #94a3b8',
                      borderTop: '6px solid transparent',
                      borderBottom: '6px solid transparent'
                    }}></div>
                    {/* Right arrow */}
                    <div style={{
                      position: 'absolute',
                      right: '-6px',
                      top: '-3px',
                      width: '0',
                      height: '0',
                      borderLeft: '12px solid #94a3b8',
                      borderTop: '6px solid transparent',
                      borderBottom: '6px solid transparent'
                    }}></div>
                  </div>
                </div>

                {/* Client Side */}
                <div style={{
                  backgroundColor: '#dbeafe',
                  padding: '20px',
                  borderRadius: '12px',
                  border: '2px solid #3b82f6',
                  textAlign: 'center',
                  height: '280px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center'
                }}>
                  <div style={{
                    width: '40px',
                    height: '40px',
                    backgroundColor: '#3b82f6',
                    borderRadius: '50%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    margin: '0 auto 12px'
                  }}>
                    <UserGroupIcon style={{ width: '20px', height: '20px', color: 'white' }} />
                  </div>
                  <h4 style={{
                    margin: '0 0 12px 0',
                    fontSize: '16px',
                    fontWeight: '600',
                    color: '#1e40af'
                  }}>
                    Client-Side Agent
                  </h4>
                  <div style={{ fontSize: '12px', color: '#1e40af', lineHeight: '1.5' }}>
                    • Book orders automatically or via chat<br/>
                    • Automate comms to receiving party<br/>
                    • Shipment lookup<br/>
                    • Real-time status<br/>
                    • Commercial terms & SLA review
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AIPrioritizationDemo;