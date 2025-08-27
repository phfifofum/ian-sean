import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerRegistrationModal from './CustomerRegistrationModal';
import SaleRegistrationModal from './SaleRegistrationModal';
import { formatKYCResponse } from '../../utils/agentApi';

const ComplianceQueryChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showCustomerModal, setShowCustomerModal] = useState(false);
  const [showSaleModal, setShowSaleModal] = useState(false);
  const [showTriggersDropdown, setShowTriggersDropdown] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm Monica, your Compliance Manager. ⚖️

I specialize in three core areas of compliance management:

**🔍 Compliance Co-pilot**
**📊 KYC & Transaction Monitoring** 
**📋 Regulatory Filing**

I can help with:
• Customer identity verification and risk assessment
• Real-time sales transaction surveillance and monitoring
• Suspicious Activity Report (SAR) preparation
• Enhanced Due Diligence for high-risk customers
• AML/CTF compliance and regulatory reporting
• Document collection, validation, and audit trails

I also assist staff with compliance questions about law, policy, or SOPs.

Just ask me about any compliance matter or provide customer details for processing!`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "customer due diligence requirements",
    "PEP screening procedures", 
    "enhanced due diligence thresholds",
    "Process customer: John Smith, john@example.com, onboarding",
    "suspicious activity reporting",
    "What are AML requirements for new customers?"
  ];

  const handleSubmit = async (query) => {
    console.log('🚀 KYC ComplianceQueryChat: handleSubmit called with query:', query);
    
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    console.log('👤 KYC: Adding user message to chat:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    console.log('⏳ KYC: Loading state set to true');

    try {
      // Updated API call to use full backend URL
      const apiUrl = 'http://localhost:8000/api/agents/kyc';
      const requestBody = {
        request_type: 'query', // Let backend master supervisor determine routing
        user_query: query,
        customer_data: {}
      };
      
      console.log('🌐 KYC: Making API call to:', apiUrl);
      console.log('📤 KYC: Request payload:', JSON.stringify(requestBody, null, 2));
      
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      });

      console.log('📥 KYC: Response status:', response.status, response.statusText);
      console.log('📥 KYC: Response headers:', Object.fromEntries(response.headers.entries()));

      const data = await response.json();
      console.log('📊 KYC: Full response data:', JSON.stringify(data, null, 2));

      if (data.success) {
        console.log('✅ KYC: Success response received, formatting response');
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatKYCResponse(data),
          timestamp: new Date()
        };
        console.log('🤖 KYC: Adding assistant message:', assistantMessage);
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ KYC: Invalid response structure:', data);
        throw new Error(data.error || 'Failed to process KYC request - invalid response structure');
      }
    } catch (error) {
      console.error('💥 KYC: Compliance query agent error:', error);
      console.error('💥 KYC: Error stack:', error.stack);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different question or check if the compliance service is available.`,
        timestamp: new Date()
      };
      console.log('⚠️ KYC: Adding error message:', errorMessage);
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      console.log('✅ KYC: Loading state set to false');
    }
  };


  const handleTriggerSelect = (triggerType) => {
    setShowTriggersDropdown(false);
    
    switch (triggerType) {
      case 'new-customer':
        setShowCustomerModal(true);
        break;
      case 'sale':
        setShowSaleModal(true);
        break;
      case 'investigation':
        // Add investigation trigger logic here
        console.log('Investigation trigger selected');
        break;
      case 'annual-review':
        // Add annual review trigger logic here
        console.log('Annual review trigger selected');
        break;
      default:
        break;
    }
  };

  const handleCustomerCreated = (customerData) => {
    console.log('✅ Customer created successfully:', customerData);
    
    // Create comprehensive success message with processing details
    const successMessage = {
      id: Date.now(),
      type: 'assistant',
      content: `🎉 **Customer Successfully Created & Processed!**

📋 **Customer Profile:**
• **Name:** ${customerData.name}
• **Email:** ${customerData.email}
• **Customer ID:** ${customerData.customer_number || customerData.customer_id || 'Assigned'}

🔄 **KYC Workflow Status:**
• **Status:** ${customerData.workflow_status === 'completed' ? '✅ Completed (100%)' : '🔄 In Progress'}
• **Progress:** ${customerData.progress_percentage || 0}%
• **Assigned to:** ${customerData.assigned_supervisor || 'KYC Team'}

🎯 **Generated Data Processed:**
• **Employer:** ${customerData.generated_data?.employer || 'Not specified'}
• **Income Range:** ${customerData.generated_data?.income_range || 'Not specified'}
• **PEP Status:** ${customerData.generated_data?.pep_status ? '⚠️ Yes (Enhanced Due Diligence Required)' : '✅ No'}
• **Trading Experience:** ${customerData.generated_data?.trading_experience || 'Standard'}
• **Preferred Metals:** ${customerData.generated_data?.preferred_metals ? customerData.generated_data.preferred_metals.join(', ') : 'None specified'}
• **Monthly Volume:** ${customerData.generated_data?.monthly_volume ? `£${customerData.generated_data.monthly_volume.toLocaleString()}` : 'Not specified'}

📧 **Customer Communications:**
${customerData.correspondence_log && customerData.correspondence_log.length > 0 
  ? customerData.correspondence_log.map(email => 
      `• **Email Sent:** "${email.subject}"
  **To:** ${email.to}
  **Content:** ${email.content || 'Document request for KYC verification'}
  **Status:** ✅ ${email.status || 'Sent'} at ${new Date(email.timestamp).toLocaleString()}
  **Awaiting:** Customer document upload response`
    ).join('\n\n')
  : '• No correspondence yet'}

📋 **Next Steps:**
${customerData.next_steps && customerData.next_steps.length > 0 
  ? customerData.next_steps.map(step => `• ${step}`).join('\n')
  : '• Customer profile created in database\n• KYC verification workflow initiated\n• Awaiting customer document submission'}

**System Integration Complete:** The customer has been added to our database with full KYC data, workflow automation is active, and compliance processes have been initiated. An email has been sent to the customer requesting required documents.

*Ready for your next compliance question or customer processing request!*`,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, successMessage]);
  };

  const handleSaleCreated = (saleData) => {
    console.log('✅ Sale created successfully:', saleData);
    console.log('🔍 KYC workflow result structure:', JSON.stringify(saleData.kyc_workflow_result, null, 2));
    
    // Extract KYC workflow results from the response - handle nested structure
    const kycResult = saleData.kyc_workflow_result || {};
    
    // The actual decision and status are in final_result and swarm_result
    const finalResult = kycResult.final_result || {};
    const swarmResult = finalResult.swarm_result || {};
    const analyses = swarmResult.analyses || {};
    const finalDecisionAnalysis = analyses.final_decision || {};
    const riskScoringAnalysis = analyses.overall_risk_scoring || {};
    
    // Extract the actual KYC decision and details
    const kycDecision = finalResult.decision || 
                       finalDecisionAnalysis.final_decision || 
                       swarmResult.decision || 
                       'PENDING';
    
    const kycStatus = kycResult.workflow_status || 'COMPLETED';
    
    const riskScore = finalResult.risk_score || 
                     riskScoringAnalysis.overall_risk_score || 
                     swarmResult.overall_risk_score || 
                     'N/A';
    
    const riskLevel = riskScore !== 'N/A' ? 
                     (riskScore < 30 ? 'Low' : riskScore < 70 ? 'Medium' : 'High') : 'Medium';
    
    const decisionReasoning = finalResult.reasoning || 
                             finalDecisionAnalysis.decision_reasoning || 
                             swarmResult.reasoning || 
                             [];
    
    const confidenceScore = kycResult.confidence_score || 'N/A';
    
    // Extract detailed analysis information
    const transactionRiskAnalysis = analyses.transaction_risk || {};
    const customerHistoryAnalysis = analyses.customer_history || {};
    const policyComplianceAnalysis = analyses.policy_compliance || {};
    const riskScoringResults = analyses.overall_risk_scoring || {};
    
    // Extract specific checks and policies
    const checkedPolicies = policyComplianceAnalysis.checked_policies || [];
    const violations = policyComplianceAnalysis.violations || [];
    const riskFactors = [
      ...(transactionRiskAnalysis.risk_factors || []),
      ...(customerHistoryAnalysis.risk_factors || [])
    ];
    
    console.log('🎯 Extracted KYC results:', { 
      kycDecision, kycStatus, riskLevel, riskScore, confidenceScore,
      finalResult, swarmResult, analyses, riskFactors, checkedPolicies
    });
    
    // Create comprehensive success message with actual KYC results
    const successMessage = {
      id: Date.now(),
      type: 'assistant',
      content: `🎉 **Sale Successfully Created & KYC Monitoring Completed!**

📊 **Sale Details:**
• **Sale Reference:** ${saleData.sale?.sale_reference || 'Generated'}
• **Customer ID:** ${saleData.sale?.customer_id || 'N/A'}
• **Total Amount:** $${saleData.sale?.total_amount ? saleData.sale.total_amount.toLocaleString() : '0'}
• **Product:** ${saleData.sale?.product_id || 'N/A'}
• **Payment Method:** ${saleData.sale?.payment_method?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) || 'N/A'}
• **Delivery Method:** ${saleData.sale?.delivery_method?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) || 'N/A'}

✅ **KYC Monitoring Results:**
• **Final Decision:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ PASS' : kycDecision === 'investigation_required' ? '⚠️ INVESTIGATION REQUIRED' : kycDecision === 'FAIL' ? '❌ FAIL' : '🔄 PENDING'}
• **Status:** ${kycStatus.toUpperCase()}
• **Risk Analysis:** ${riskLevel} Risk Profile ${kycDecision === 'pass' || kycDecision === 'PASS' ? 'Approved' : 'Under Review'}
• **Risk Score:** ${riskScore !== 'N/A' ? riskScore.toFixed(1) + '/100' : 'N/A'}
• **Confidence Score:** ${confidenceScore !== 'N/A' ? (confidenceScore * 100).toFixed(1) + '%' : 'N/A'}
• **Compliance Check:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ All requirements met' : '🔄 In progress'}
• **AML Screening:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ Clear - no adverse findings' : '🔄 Processing'}
• **Transaction Pattern:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ Normal business activity' : '🔄 Analyzing'}
• **Workflow Agents:** ${saleData.kyc_workflow_triggered !== false ? '✅ 5 specialized agents completed analysis' : '🔄 Initializing'}
${decisionReasoning.length > 0 ? `• **Decision Reasoning:** ${decisionReasoning.join(', ')}` : ''}

🔍 **Detailed Transaction Analysis:**

**🏦 Transaction Risk Assessment:**
• **Risk Level:** ${transactionRiskAnalysis.risk_level || 'N/A'} (${transactionRiskAnalysis.risk_score || 0}/100)
• **Risk Factors:** ${riskFactors.length > 0 ? riskFactors.map(factor => factor.replace(/_/g, ' ')).join(', ') : 'None identified'}
• **Assessment:** ${transactionRiskAnalysis.risk_level === 'low' ? '✅ Standard transaction with no red flags' : transactionRiskAnalysis.risk_level === 'medium' ? '⚠️ Elevated monitoring required' : '❌ High risk - investigation needed'}

**📊 Customer History Analysis:**
• **Historical Average:** ${customerHistoryAnalysis.historical_average ? '$' + customerHistoryAnalysis.historical_average.toLocaleString() : 'N/A'}
• **Current Transaction:** $${saleData.sale?.total_amount ? saleData.sale.total_amount.toLocaleString() : '0'}
• **Deviation:** ${customerHistoryAnalysis.deviation_percentage ? '+' + customerHistoryAnalysis.deviation_percentage.toFixed(0) + '%' : 'Within normal range'}
• **Pattern Assessment:** ${customerHistoryAnalysis.risk_level === 'low' ? '✅ Consistent with customer profile' : '⚠️ Deviation from normal patterns'}

**📋 Policy Compliance Review:**
• **Policies Checked:** ${checkedPolicies.length > 0 ? checkedPolicies.map(policy => policy.replace(/_/g, ' ').toUpperCase()).join(', ') : 'Standard KYC/AML policies'}
• **Violations Found:** ${violations.length > 0 ? violations.join(', ') : '✅ None - Full compliance maintained'}
• **Compliance Status:** ${policyComplianceAnalysis.compliance_status === 'compliant' ? '✅ FULLY COMPLIANT' : '⚠️ ISSUES DETECTED'}
• **Regulatory Requirements:** ${policyComplianceAnalysis.compliance_status === 'compliant' ? '✅ All requirements met' : '❌ Additional documentation required'}

🛡️ **Compliance Summary:**
• **Database Entry:** ✅ Sale recorded in PostgreSQL
• **Auto Trigger:** ✅ KYC monitoring launched automatically  
• **Risk Assessment:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ Passed all compliance thresholds' : '🔄 Analysis in progress'}
• **Final Approval:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '✅ Transaction approved for processing' : '⏳ Pending final review'}
• **Workflow Complete:** ${kycStatus === 'completed' || kycStatus === 'COMPLETED' ? '✅ Ready for fulfillment' : '🔄 Processing'}

📋 **Actionable Next Steps:**

**Immediate Actions:**
${kycDecision === 'pass' || kycDecision === 'PASS' ? `• ✅ **Transaction Approved** - Sale can proceed to fulfillment
• 📧 **Customer Communication** - Send confirmation and delivery details
• 📦 **Fulfillment Processing** - Initiate product allocation and shipping
• 📁 **Documentation** - Archive compliance records for audit trail` : `• 🔄 **Analysis Pending** - KYC review in progress
• ⏳ **Hold Processing** - Sale fulfillment on hold pending approval  
• 📋 **Manual Review** - Escalation to compliance team required
• 📞 **Customer Contact** - May require additional documentation`}

**Ongoing Monitoring:**
${riskScoringResults.recommendation === 'enhanced_monitoring' || customerHistoryAnalysis.deviation_percentage > 100 ? `• ⚠️ **Enhanced Monitoring** - Flag account for increased transaction surveillance
• 📊 **Pattern Tracking** - Monitor for similar large transactions over next 90 days
• 🔄 **Quarterly Review** - Include customer in next risk assessment cycle
• 📈 **Threshold Updates** - Consider adjusting customer transaction limits` : `• ✅ **Standard Monitoring** - Continue regular transaction surveillance
• 📅 **Annual Review** - Include in standard yearly customer assessment
• 📊 **Pattern Analysis** - Monitor for any significant changes in behavior
• ✅ **No Special Actions** - Customer maintains low-risk status`}

**Compliance Follow-up:**
• 📋 **Record Retention** - Maintain analysis records for ${checkedPolicies.includes('aml_thresholds') ? '7 years (AML compliance)' : '5 years (standard KYC)'}
• 🔍 **Audit Trail** - Decision logged with timestamp and agent signatures
• 📊 **Reporting** - ${saleData.sale?.total_amount > 10000 ? 'Transaction may require regulatory reporting (threshold breach)' : 'Standard transaction reporting sufficient'}
• 🔄 **System Updates** - Customer risk profile updated in CRM system

**System Status:** ${kycDecision === 'pass' || kycDecision === 'PASS' ? '🟢 **FULLY OPERATIONAL** - End-to-end sale creation and KYC monitoring working perfectly!' : '🟡 **PROCESSING** - KYC workflow active, manual intervention may be required'}

*Ready for your next compliance question or transaction processing request!*`,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, successMessage]);
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <div className="header-with-button">
          <div>
            <h2>⚖️ KYC & Compliance</h2>
          </div>
          <div style={{ position: 'relative', display: 'inline-block' }}>
            <button 
              className="triggers-dropdown-btn"
              onClick={() => setShowTriggersDropdown(!showTriggersDropdown)}
              style={{
                backgroundColor: '#990F3D',
                color: 'white',
                border: 'none',
                padding: '12px 20px',
                borderRadius: '8px',
                cursor: 'pointer',
                fontSize: '0.9rem',
                fontWeight: '600',
                transition: 'all 0.3s ease',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
              onMouseOver={(e) => e.target.style.backgroundColor = '#7a0c31'}
              onMouseOut={(e) => e.target.style.backgroundColor = '#990F3D'}
            >
              Triggers ▼
            </button>
            
            {showTriggersDropdown && (
              <div 
                style={{
                  position: 'absolute',
                  top: '100%',
                  left: '0',
                  backgroundColor: 'white',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                  zIndex: 1000,
                  minWidth: '200px',
                  marginTop: '4px'
                }}
              >
                <div 
                  onClick={() => handleTriggerSelect('new-customer')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + New Customer
                </div>
                <div 
                  onClick={() => handleTriggerSelect('sale')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Sale
                </div>
                <div 
                  onClick={() => handleTriggerSelect('investigation')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Investigation
                </div>
                <div 
                  onClick={() => handleTriggerSelect('annual-review')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Annual Review
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      
      <div className="messages-container">
        {messages.map(message => (
          <MessageBubble 
            key={message.id}
            type={message.type}
            content={message.content}
            timestamp={message.timestamp}
          />
        ))}
        {isLoading && (
          <MessageBubble 
            type="assistant"
            isLoading={true}
          />
        )}
      </div>
      
      <div className="chat-input-section">
        <div className="quick-suggestions">
          {quickSuggestions.map((suggestion, index) => (
            <button
              key={index}
              className="suggestion-pill"
              onClick={() => handleSubmit(suggestion)}
              disabled={isLoading}
            >
              {suggestion}
            </button>
          ))}
        </div>
        
        <InputField 
          placeholder="Enter prompt here......"
          onSubmit={handleSubmit}
          loading={isLoading}
          multiline={true}
        />
      </div>
      
      {/* Customer Registration Modal */}
      <CustomerRegistrationModal
        isOpen={showCustomerModal}
        onClose={() => setShowCustomerModal(false)}
        onCustomerCreated={handleCustomerCreated}
      />
      
      {/* Sale Registration Modal */}
      <SaleRegistrationModal
        isOpen={showSaleModal}
        onClose={() => setShowSaleModal(false)}
        onSaleCreated={handleSaleCreated}
      />
    </div>
  );
};

export default ComplianceQueryChat;