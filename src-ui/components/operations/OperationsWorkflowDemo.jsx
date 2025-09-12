import React, { useState, useEffect } from 'react';
import {
  InboxIcon,
  MagnifyingGlassIcon,
  CircleStackIcon,
  CheckBadgeIcon,
  BoltIcon,
  DocumentTextIcon,
  ShieldCheckIcon,
  FlagIcon
} from '@heroicons/react/24/outline';

const OperationsWorkflowDemo = ({ isOpen, onClose }) => {
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [activeTab, setActiveTab] = useState('input');

  const scenarios = {
    order_inquiry: {
      name: 'Order Status Inquiry',
      description: 'Customer requesting order status updates and tracking information',
      color: '#3b82f6',
      customer: {
        name: 'Emma Thompson',
        email: 'emma.thompson@gmail.com',
        customer_id: '1756896993',
        inquiry_type: 'Order Status',
        orders: ['TXN-20241221-78432-1734789234', 'TXN-20241224-00847-1735054892'],
        amounts: ['$1,930.50', '$1,920.50']
      },
      outcome: {
        action: 'Email Sent',
        status: 'RESOLVED',
        sop_compliance: 'PASS',
        files_created: 'emails.json, order_status.json'
      }
    },
    payment_verification: {
      name: 'Payment Verification',
      description: 'Customer payment confirmation and bank transfer verification',
      color: '#10b981',
      customer: {
        name: 'John Mitchell',
        email: 'john.mitchell@business.com',
        customer_id: '1756234567',
        inquiry_type: 'Payment Verification',
        orders: ['TXN-20241220-56789-1734456789'],
        amounts: ['$45,250.00']
      },
      outcome: {
        action: 'Payment Verified',
        status: 'CONFIRMED',
        sop_compliance: 'PASS',
        files_created: 'payment_confirmation.json, bank_verification.json'
      }
    },
    delivery_coordination: {
      name: 'Delivery Coordination',
      description: 'Shipping address verification and delivery timeline coordination',
      color: '#f59e0b',
      customer: {
        name: 'Sarah Chen',
        email: 'sarah.chen@investment.com',
        customer_id: '1756345678',
        inquiry_type: 'Delivery Coordination',
        orders: ['TXN-20241219-34567-1734123456'],
        amounts: ['$78,500.00']
      },
      outcome: {
        action: 'Delivery Scheduled',
        status: 'COORDINATED',
        sop_compliance: 'PASS',
        files_created: 'shipping_details.json, delivery_schedule.json'
      }
    },
    compliance_validation: {
      name: 'SOP Compliance Check',
      description: 'Standard Operating Procedure validation for customer verification',
      color: '#8b5cf6',
      customer: {
        name: 'Robert Williams',
        email: 'robert.williams@holdings.com',
        customer_id: '1756456789',
        inquiry_type: 'Compliance Verification',
        orders: ['TXN-20241218-12345-1734012345'],
        amounts: ['$125,750.00']
      },
      outcome: {
        action: 'Compliance Verified',
        status: 'VALIDATED',
        sop_compliance: 'PASS',
        files_created: 'compliance_check.json, sop_validation.json'
      }
    },
    escalation_required: {
      name: 'Complex Escalation',
      description: 'Multi-step inquiry requiring supervisor review and specialized handling',
      color: '#ef4444',
      customer: {
        name: 'Patricia Davis',
        email: 'patricia.davis@wealth.com',
        customer_id: '1756567890',
        inquiry_type: 'Complex Escalation',
        orders: ['TXN-20241217-98765-1733987654'],
        amounts: ['$250,000.00']
      },
      outcome: {
        action: 'Escalated to Supervisor',
        status: 'ESCALATED',
        sop_compliance: 'REQUIRES_REVIEW',
        files_created: 'escalation_report.json, supervisor_notes.json'
      }
    }
  };

  const workflowSteps = [
    {
      id: 1,
      title: 'Query Reception',
      description: 'DeepAgent receives customer inquiry and initializes session',
      type: 'reception',
      duration: 3000
    },
    {
      id: 2,
      title: 'Context Analysis',
      description: 'Analyze inquiry type, customer details, and priority level',
      type: 'analysis',
      duration: 4000
    },
    {
      id: 3,
      title: 'Database Lookup',
      description: 'Query customer database for order history and account details',
      type: 'database',
      duration: 3500
    },
    {
      id: 4,
      title: 'SOP Validation',
      description: 'Validate actions against Standard Operating Procedures',
      type: 'validation',
      duration: 4500
    },
    {
      id: 5,
      title: 'Action Execution',
      description: 'Execute required actions (email, updates, coordination)',
      type: 'execution',
      duration: 4000
    },
    {
      id: 6,
      title: 'File Generation',
      description: 'Generate documentation files and audit trails',
      type: 'documentation',
      duration: 3000
    },
    {
      id: 7,
      title: 'Compliance Check',
      description: 'Final SOP compliance validation and quality assurance',
      type: 'compliance',
      duration: 3500
    },
    {
      id: 8,
      title: 'Response Complete',
      description: 'Customer inquiry resolved with full documentation',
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
        case 'reception': IconComponent = InboxIcon; break;
        case 'analysis': IconComponent = MagnifyingGlassIcon; break;
        case 'database': IconComponent = CircleStackIcon; break;
        case 'validation': IconComponent = CheckBadgeIcon; break;
        case 'execution': IconComponent = BoltIcon; break;
        case 'documentation': IconComponent = DocumentTextIcon; break;
        case 'compliance': IconComponent = ShieldCheckIcon; break;
        case 'completion': IconComponent = FlagIcon; break;
        default: IconComponent = InboxIcon; break;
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
            Operations Workflow Demo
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
          borderBottom: '1px solid #e2e8f0',
          marginBottom: '24px'
        }}>
          {['input', 'flow', 'results'].map((tab) => (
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
                color: activeTab === tab ? '#3b82f6' : '#64748b',
                borderBottom: activeTab === tab ? '2px solid #3b82f6' : '2px solid transparent',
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
                      Customer: {scenario.customer.name}<br/>
                      Type: {scenario.customer.inquiry_type}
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
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: '1fr 1fr',
                  gap: '16px',
                  fontSize: '14px'
                }}>
                  <div>
                    <strong>Customer:</strong> {selectedScenario.customer.name}<br/>
                    <strong>Email:</strong> {selectedScenario.customer.email}<br/>
                    <strong>ID:</strong> {selectedScenario.customer.customer_id}
                  </div>
                  <div>
                    <strong>Type:</strong> {selectedScenario.customer.inquiry_type}<br/>
                    <strong>Orders:</strong> {selectedScenario.customer.orders.length}<br/>
                    <strong>Total Value:</strong> {selectedScenario.customer.amounts.join(', ')}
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

          {/* Results Tab */}
          {activeTab === 'results' && selectedScenario && (
            <div style={{
              flex: 1,
              overflowY: 'auto',
              padding: '0 4px'
            }}>
              {currentStep >= workflowSteps.length ? (
                <div>
                  {/* Compact Results Display */}
                  <div style={{
                    backgroundColor: '#f0fdf4',
                    border: '2px solid #22c55e',
                    borderRadius: '8px',
                    padding: '16px',
                    marginBottom: '16px',
                    textAlign: 'center'
                  }}>
                    <h4 style={{
                      margin: '0 0 4px 0',
                      fontSize: '20px',
                      fontWeight: '600',
                      color: '#15803d'
                    }}>
                      ✅ {selectedScenario.name} Complete
                    </h4>
                    <p style={{
                      margin: '0',
                      fontSize: '13px',
                      color: '#059669'
                    }}>
                      {selectedScenario.customer.name} • {selectedScenario.customer.email}
                    </p>
                  </div>

                  {/* Compact Agent Response */}
                  <div style={{
                    backgroundColor: 'white',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                    padding: '16px',
                    marginBottom: '16px',
                    height: '280px',
                    display: 'flex',
                    flexDirection: 'column'
                  }}>
                    <h5 style={{
                      margin: '0 0 12px 0',
                      fontSize: '16px',
                      fontWeight: '600',
                      color: '#1e293b'
                    }}>
                      🤖 Operations Agent Response
                    </h5>
                    <div style={{
                      backgroundColor: '#f8fafc',
                      border: '1px solid #e2e8f0',
                      borderRadius: '6px',
                      padding: '12px',
                      fontSize: '13px',
                      lineHeight: '1.5',
                      flex: 1,
                      overflow: 'hidden'
                    }}>
                      {selectedScenario.key === 'order_inquiry' && (
                        <div>
                          <strong>✅ Order Status Update Complete</strong><br/>
                          Hello Emma Thompson,<br/><br/>
                          <strong>Orders Located:</strong><br/>
                          • #TXN-20241221-78432 ($1,930.50) - Shipping Dec 28th<br/>
                          • #TXN-20241224-00847 ($1,920.50) - Processing for shipment<br/><br/>
                          <strong>Actions Completed:</strong><br/>
                          ✓ Shipping notifications sent to your email<br/>
                          ✓ Orders flagged for expedited processing<br/>
                          ✓ Tracking info will arrive within 24 hours<br/><br/>
                          <strong>Files:</strong> Email notification, status log, shipping request
                        </div>
                      )}
                      {selectedScenario.key === 'payment_verification' && (
                        <div>
                          <strong>✅ Payment Verification Complete</strong><br/>
                          Payment confirmed for John Mitchell:<br/><br/>
                          <strong>Order Details:</strong><br/>
                          • #TXN-20241220-56789 ($45,250.00)<br/>
                          • Bank transfer verified and cleared<br/>
                          • All compliance checks passed<br/><br/>
                          <strong>Status Updates:</strong><br/>
                          ✓ Payment marked as cleared in system<br/>
                          ✓ Order moved to fulfillment queue<br/>
                          ✓ Confirmation email sent to customer<br/><br/>
                          <strong>Next:</strong> Order will ship within 3-5 business days
                        </div>
                      )}
                      {selectedScenario.key === 'delivery_coordination' && (
                        <div>
                          <strong>✅ Delivery Coordination Complete</strong><br/>
                          Shipping confirmed for Sarah Chen:<br/><br/>
                          <strong>Order:</strong> #TXN-20241219-34567 ($78,500.00)<br/>
                          <strong>Address:</strong> Verified and secure<br/><br/>
                          <strong>Delivery Schedule:</strong><br/>
                          • Departure: December 27th<br/>
                          • Expected arrival: December 30th<br/>
                          • Signature required with full insurance<br/><br/>
                          <strong>Arrangements:</strong><br/>
                          ✓ Secure transport booked<br/>
                          ✓ Full value insurance coverage<br/>
                          ✓ Real-time tracking enabled
                        </div>
                      )}
                      {selectedScenario.key === 'compliance_validation' && (
                        <div>
                          <strong>✅ SOP Compliance Complete</strong><br/>
                          Review for Robert Williams finished:<br/><br/>
                          <strong>Verification Results:</strong><br/>
                          ✓ Customer identity verified<br/>
                          ✓ Transaction limits within guidelines<br/>
                          ✓ All documentation complete<br/><br/>
                          <strong>Compliance Checks:</strong><br/>
                          ✓ KYC requirements satisfied<br/>
                          ✓ AML screening passed<br/>
                          ✓ Risk assessment: Low risk<br/>
                          ✓ SOP procedures followed<br/><br/>
                          <strong>Status:</strong> Account approved for continued trading
                        </div>
                      )}
                      {selectedScenario.key === 'escalation_required' && (
                        <div>
                          <strong>⚠️ Escalated to Supervisor</strong><br/>
                          Complex case from Patricia Davis:<br/><br/>
                          <strong>Case Details:</strong><br/>
                          • Order value: $250,000.00<br/>
                          • Requires special handling and compliance review<br/><br/>
                          <strong>Escalation Actions:</strong><br/>
                          ✓ Forwarded to Senior Operations Manager<br/>
                          ✓ Customer notified of review timeline<br/>
                          ✓ Priority handling assigned<br/><br/>
                          <strong>Timeline:</strong><br/>
                          • Supervisor contact within 24 hours<br/>
                          • Expected resolution: 48-72 hours
                        </div>
                      )}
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
                  fontSize: '16px',
                  marginTop: '80px'
                }}>
                  <div style={{ marginBottom: '16px', fontSize: '48px' }}>⏳</div>
                  <p style={{ marginBottom: '20px' }}>Run the workflow to see the Operations Agent results</p>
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

export default OperationsWorkflowDemo;