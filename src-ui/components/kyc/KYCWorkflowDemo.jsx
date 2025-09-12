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
  const [activeTab, setActiveTab] = useState('input');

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
                    Customer: {scenario.customer.name}<br/>
                    Type: {scenario.customer.transaction_type}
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
                      🛡️ {selectedScenario.name} Analysis Complete
                    </h4>
                    <p style={{
                      margin: '0',
                      fontSize: '16px',
                      color: '#059669'
                    }}>
                      KYC review completed in {(workflowSteps.reduce((acc, step) => acc + step.duration, 0) / 1000).toFixed(1)} seconds
                    </p>
                  </div>

                  {/* Scenario-Specific Analysis Results */}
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
                      📋 KYC Analysis Report
                    </h5>
                    <div style={{
                      backgroundColor: '#f8fafc',
                      border: '1px solid #e2e8f0',
                      borderRadius: '6px',
                      padding: '16px',
                      fontSize: '14px',
                      lineHeight: '1.6',
                      height: '280px',
                      overflow: 'auto'
                    }}>
                      {selectedScenario.key === 'standard' && (
                        <div>
                          <strong>TRANSACTION ANALYSIS REPORT - Standard Transaction</strong><br/><br/>
                          <strong>Customer Profile:</strong><br/>
                          Name: {selectedScenario.customer.name}<br/>
                          Email: {selectedScenario.customer.email}<br/>
                          Customer ID: {selectedScenario.customer.customer_id}<br/><br/>
                          
                          <strong>Transaction Details:</strong><br/>
                          • Amount: {selectedScenario.customer.amount}<br/>
                          • Product: {selectedScenario.customer.product}<br/>
                          • Pattern: Consistent with customer history<br/>
                          • Payment Method: Verified bank transfer<br/><br/>
                          
                          <strong>Risk Assessment:</strong><br/>
                          ✅ Customer verification: PASSED<br/>
                          ✅ Transaction patterns: NORMAL<br/>
                          ✅ AML screening: CLEAR<br/>
                          ✅ Sanctions check: CLEAR<br/><br/>
                          
                          <strong>Recommendation:</strong> APPROVE - Standard processing
                        </div>
                      )}
                      
                      {selectedScenario.key === 'high_value' && (
                        <div>
                          <strong>ENHANCED DUE DILIGENCE REPORT - High Value Transaction</strong><br/><br/>
                          <strong>Customer Profile:</strong><br/>
                          Name: {selectedScenario.customer.name}<br/>
                          Email: {selectedScenario.customer.email}<br/>
                          Customer ID: {selectedScenario.customer.customer_id}<br/><br/>
                          
                          <strong>Transaction Details:</strong><br/>
                          • Amount: {selectedScenario.customer.amount} (HIGH VALUE)<br/>
                          • Product: {selectedScenario.customer.product}<br/>
                          • Source of funds: Investment portfolio liquidation<br/>
                          • Beneficial ownership: Verified<br/><br/>
                          
                          <strong>Enhanced Checks Required:</strong><br/>
                          ⚠️ Large transaction threshold exceeded<br/>
                          ✅ Source of wealth documentation: PROVIDED<br/>
                          ✅ Enhanced customer verification: COMPLETED<br/>
                          ✅ Senior management approval: PENDING<br/><br/>
                          
                          <strong>Recommendation:</strong> ENHANCED REVIEW - Senior approval required
                        </div>
                      )}
                      
                      {selectedScenario.key === 'suspicious' && (
                        <div>
                          <strong>🚨 SUSPICIOUS ACTIVITY REPORT - AML ALERT</strong><br/><br/>
                          <strong>Customer Profile:</strong><br/>
                          Name: {selectedScenario.customer.name}<br/>
                          Email: {selectedScenario.customer.email}<br/>
                          Customer ID: {selectedScenario.customer.customer_id}<br/><br/>
                          
                          <strong>Suspicious Indicators:</strong><br/>
                          ❌ Unusual transaction patterns detected<br/>
                          ❌ Multiple rapid transactions from different accounts<br/>
                          ❌ Customer reluctant to provide documentation<br/>
                          ❌ Payment methods inconsistent with profile<br/><br/>
                          
                          <strong>Risk Factors:</strong><br/>
                          • Structuring behavior: DETECTED<br/>
                          • Geographic risk: HIGH<br/>
                          • Beneficial ownership: UNCLEAR<br/>
                          • PEP connections: POSSIBLE<br/><br/>
                          
                          <strong>Action:</strong> TRANSACTION BLOCKED - SAR filing initiated
                        </div>
                      )}
                      
                      {selectedScenario.key === 'new_customer' && (
                        <div>
                          <strong>NEW CUSTOMER ONBOARDING REPORT</strong><br/><br/>
                          <strong>Customer Profile:</strong><br/>
                          Name: {selectedScenario.customer.name}<br/>
                          Email: {selectedScenario.customer.email}<br/>
                          Customer ID: {selectedScenario.customer.customer_id}<br/><br/>
                          
                          <strong>Onboarding Checklist:</strong><br/>
                          ✅ Identity verification: COMPLETED<br/>
                          ⏳ Address verification: IN PROGRESS<br/>
                          ⏳ Source of funds documentation: PENDING<br/>
                          ✅ Risk appetite questionnaire: COMPLETED<br/><br/>
                          
                          <strong>Initial Assessment:</strong><br/>
                          • Customer category: Retail investor<br/>
                          • Expected transaction volume: Medium<br/>
                          • Geographic risk: Low<br/>
                          • Initial risk rating: MEDIUM<br/><br/>
                          
                          <strong>Next Steps:</strong> Complete documentation review before transaction approval
                        </div>
                      )}
                      
                      {selectedScenario.key === 'pep_customer' && (
                        <div>
                          <strong>🏛️ POLITICALLY EXPOSED PERSON (PEP) ANALYSIS</strong><br/><br/>
                          <strong>Customer Profile:</strong><br/>
                          Name: {selectedScenario.customer.name}<br/>
                          Email: {selectedScenario.customer.email}<br/>
                          Customer ID: {selectedScenario.customer.customer_id}<br/><br/>
                          
                          <strong>PEP Classification:</strong><br/>
                          • Status: CONFIRMED PEP<br/>
                          • Position: Former Diplomatic Official<br/>
                          • Jurisdiction: International<br/>
                          • Family connections: Under review<br/><br/>
                          
                          <strong>Enhanced Monitoring:</strong><br/>
                          ⚠️ Ongoing transaction monitoring required<br/>
                          ⚠️ Senior management oversight mandatory<br/>
                          ⚠️ Enhanced record keeping requirements<br/>
                          ⚠️ Regular PEP status reviews scheduled<br/><br/>
                          
                          <strong>Recommendation:</strong> ESCALATE - Compliance committee review required
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Performance Metrics */}
                  <div style={{
                    backgroundColor: 'white',
                    border: `2px solid ${selectedScenario.color}`,
                    borderRadius: '8px',
                    padding: '20px',
                    marginBottom: '24px'
                  }}>
                    <h5 style={{
                      margin: '0 0 16px 0',
                      fontSize: '18px',
                      fontWeight: '600',
                      color: selectedScenario.color
                    }}>
                      📊 Analysis Results
                    </h5>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                      gap: '16px',
                      marginBottom: '16px'
                    }}>
                      <div style={{
                        padding: '16px',
                        backgroundColor: selectedScenario.color + '10',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: `1px solid ${selectedScenario.color}30`
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: selectedScenario.color, marginBottom: '4px' }}>
                          {selectedScenario.outcome.status}
                        </div>
                        <div style={{ fontSize: '12px', color: selectedScenario.color, fontWeight: '600' }}>Status</div>
                      </div>
                      <div style={{
                        padding: '16px',
                        backgroundColor: '#eff6ff',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: '1px solid #dbeafe'
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#1d4ed8', marginBottom: '4px' }}>
                          {selectedScenario.outcome.risk_level}
                        </div>
                        <div style={{ fontSize: '12px', color: '#2563eb', fontWeight: '600' }}>Risk Level</div>
                      </div>
                      <div style={{
                        padding: '16px',
                        backgroundColor: '#f0fdf4',
                        borderRadius: '8px',
                        textAlign: 'center',
                        border: '1px solid #dcfce7'
                      }}>
                        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#15803d', marginBottom: '4px' }}>
                          {selectedScenario.outcome.confidence}
                        </div>
                        <div style={{ fontSize: '12px', color: '#059669', fontWeight: '600' }}>Confidence</div>
                      </div>
                    </div>
                    
                    <div style={{ 
                      padding: '16px',
                      backgroundColor: '#f8fafc',
                      borderRadius: '6px',
                      border: '1px solid #e2e8f0'
                    }}>
                      <strong>Action:</strong> {selectedScenario.outcome.action}<br/>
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
                  <div style={{ marginBottom: '24px', fontSize: '48px' }}>🛡️</div>
                  <p>Complete the KYC workflow to see detailed analysis results</p>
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

export default KYCWorkflowDemo;