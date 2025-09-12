import React, { useState, useEffect } from 'react';
import {
  CpuChipIcon,
  UserGroupIcon,
  ChartBarIcon,
  DocumentTextIcon,
  CheckBadgeIcon,
  CalculatorIcon,
  ScaleIcon,
  FlagIcon,
  BoltIcon,
  ClockIcon,
  MagnifyingGlassIcon,
  ShieldCheckIcon
} from '@heroicons/react/24/outline';

const KYCWorkflowDemo = ({ isOpen, onClose }) => {
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedScenario, setSelectedScenario] = useState(null);

  const scenarios = {
    standard: {
      name: 'Standard Transaction',
      description: 'Regular customer purchase within normal patterns',
      color: '#22c55e',
      customer: {
        name: 'Emma Thompson',
        email: 'emma.thompson@investment.com',
        customer_id: 'KYC-1756234567',
        transaction_type: 'Standard Purchase',
        amount: '$15,750.00',
        product: 'Gold Bullion'
      },
      outcome: {
        action: 'Transaction Approved',
        status: 'PASS',
        risk_level: 'LOW',
        confidence: '94.2%',
        files_created: 'kyc_report.json, transaction_approval.json'
      }
    },
    high_value: {
      name: 'High Value Transaction',
      description: 'Large purchase requiring enhanced due diligence',
      color: '#f59e0b',
      customer: {
        name: 'Robert Martinez',
        email: 'robert.martinez@wealth.com',
        customer_id: 'KYC-1756345678',
        transaction_type: 'High Value Purchase',
        amount: '$125,000.00',
        product: 'Platinum Bars'
      },
      outcome: {
        action: 'Enhanced Review Required',
        status: 'ENHANCED_REVIEW',
        risk_level: 'MEDIUM',
        confidence: '87.6%',
        files_created: 'enhanced_dd_report.json, compliance_review.json'
      }
    },
    suspicious: {
      name: 'Suspicious Activity',
      description: 'Transaction flagged for potential money laundering',
      color: '#ef4444',
      customer: {
        name: 'Anonymous Buyer',
        email: 'contact@private.com',
        customer_id: 'KYC-1756456789',
        transaction_type: 'Suspicious Activity',
        amount: '$78,500.00',
        product: 'Mixed Precious Metals'
      },
      outcome: {
        action: 'Transaction Blocked',
        status: 'BLOCKED',
        risk_level: 'HIGH',
        confidence: '96.8%',
        files_created: 'suspicious_activity_report.json, aml_alert.json'
      }
    },
    new_customer: {
      name: 'New Customer Onboarding',
      description: 'First-time buyer requiring complete verification',
      color: '#3b82f6',
      customer: {
        name: 'Sarah Chen',
        email: 'sarah.chen@business.com',
        customer_id: 'KYC-1756567890',
        transaction_type: 'New Customer Onboarding',
        amount: '$45,200.00',
        product: 'Gold Coins'
      },
      outcome: {
        action: 'Verification Required',
        status: 'PENDING_VERIFICATION',
        risk_level: 'MEDIUM',
        confidence: '82.1%',
        files_created: 'onboarding_checklist.json, verification_request.json'
      }
    },
    pep_customer: {
      name: 'PEP Customer Review',
      description: 'Politically exposed person requiring special monitoring',
      color: '#8b5cf6',
      customer: {
        name: 'Dr. Michael Rothschild',
        email: 'michael.rothschild@diplomatic.gov',
        customer_id: 'KYC-1756678901',
        transaction_type: 'PEP Review',
        amount: '$250,000.00',
        product: 'Investment Grade Gold'
      },
      outcome: {
        action: 'Escalated to Compliance',
        status: 'ESCALATED',
        risk_level: 'HIGH',
        confidence: '91.4%',
        files_created: 'pep_review.json, escalation_report.json'
      }
    }
  };

  const workflowSteps = [
    {
      id: 1,
      title: 'Master Triage',
      description: 'KYC Master Supervisor receives transaction and determines routing',
      type: 'supervisor',
      duration: 3000
    },
    {
      id: 2,
      title: 'Monitoring Supervisor',
      description: 'Transaction Monitoring Supervisor coordinates specialist workers',
      type: 'supervisor',
      duration: 3000
    },
    {
      id: 3,
      title: 'Transaction Risk Analysis',
      description: 'Analyzing transaction patterns and risk indicators',
      type: 'worker',
      duration: 4000
    },
    {
      id: 4,
      title: 'Customer History Analysis',
      description: 'Reviewing customer transaction history and profile',
      type: 'worker',
      duration: 4000
    },
    {
      id: 5,
      title: 'Policy Compliance Check',
      description: 'Validating against AML/KYC policies and regulations',
      type: 'worker',
      duration: 4000
    },
    {
      id: 6,
      title: 'Risk Scoring Engine',
      description: 'Calculating comprehensive risk score and confidence level',
      type: 'worker',
      duration: 4000
    },
    {
      id: 7,
      title: 'Final Decision',
      description: 'Monitoring supervisor compiles final decision and reasoning',
      type: 'decision',
      duration: 3500
    },
    {
      id: 8,
      title: 'Workflow Complete',
      description: 'Results returned to master supervisor with compliance status',
      type: 'completion',
      duration: 2000
    }
  ];

  const getStepIcon = (stepId, type, isActive, isCompleted) => {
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
      
      // Use specific icons for each step
      switch (stepId) {
        case 1: IconComponent = CpuChipIcon; break;        // Master Triage
        case 2: IconComponent = UserGroupIcon; break;      // Monitoring Supervisor  
        case 3: IconComponent = MagnifyingGlassIcon; break; // Transaction Risk Analysis
        case 4: IconComponent = ClockIcon; break;          // Customer History Analysis
        case 5: IconComponent = ShieldCheckIcon; break;    // Policy Compliance Check
        case 6: IconComponent = CalculatorIcon; break;     // Risk Scoring Engine
        case 7: IconComponent = ScaleIcon; break;          // Final Decision
        case 8: IconComponent = FlagIcon; break;           // Workflow Complete
        default: IconComponent = DocumentTextIcon; break;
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
            KYC Transaction Monitoring Demo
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
                    Customer: {scenario.customer.name}<br/>
                    Type: {scenario.customer.transaction_type}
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
                  <strong>Customer:</strong> {selectedScenario.customer.name}<br/>
                  <strong>Email:</strong> {selectedScenario.customer.email}<br/>
                  <strong>ID:</strong> {selectedScenario.customer.customer_id}
                </div>
                <div>
                  <strong>Type:</strong> {selectedScenario.customer.transaction_type}<br/>
                  <strong>Amount:</strong> {selectedScenario.customer.amount}<br/>
                  <strong>Product:</strong> {selectedScenario.customer.product}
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
                    {getStepIcon(step.id, step.type, isActive, isCompleted)}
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
                  <div><strong>Risk Level:</strong> {selectedScenario.outcome.risk_level}</div>
                  <div><strong>Confidence:</strong> {selectedScenario.outcome.confidence}</div>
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

export default KYCWorkflowDemo;