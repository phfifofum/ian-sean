import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import CustomerRegistrationModal from './CustomerRegistrationModal';

const AgentWindow = () => {
  const [query, setQuery] = useState('');
  const [agentType, setAgentType] = useState('comprehensive');
  const [daysBack, setDaysBack] = useState(2);
  const [style, setStyle] = useState('professional');
  const [isLoading, setIsLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [dynamicPrompts, setDynamicPrompts] = useState([]);
  const [isLoadingPrompts, setIsLoadingPrompts] = useState(false);
  const [lastPromptUpdate, setLastPromptUpdate] = useState(null);
  
  // KYC-specific state
  const [kycTriggerType, setKycTriggerType] = useState('query');
  
  // News and Content-specific state
  const [contentType, setContentType] = useState('daily_crawl');
  
  // Customer registration modal state
  const [showCustomerModal, setShowCustomerModal] = useState(false);
  const [currentFormPage, setCurrentFormPage] = useState(0);
  
  // Workflow logs state
  const [workflowLogs, setWorkflowLogs] = useState([]);
  const [customerCreationSuccess, setCustomerCreationSuccess] = useState(null);
  const [kycFormData, setKycFormData] = useState({});
  const [kycResults, setKycResults] = useState(null);
  const [isGeneratingData, setIsGeneratingData] = useState(false);
  const [workflowResults, setWorkflowResults] = useState([]);
  const [expandedResults, setExpandedResults] = useState({});
  const [hideKycForm, setHideKycForm] = useState(false);
  const logsContainerRef = useRef(null);
  
  // Form sections for pagination
  const formSections = [
    {
      title: "📋 Personal Information",
      fields: [
        { key: 'first_name', label: 'First Name *', type: 'text', placeholder: 'Enter first name' },
        { key: 'last_name', label: 'Last Name *', type: 'text', placeholder: 'Enter last name' },
        { key: 'date_of_birth', label: 'Date of Birth *', type: 'date' },
        { key: 'email', label: 'Email Address *', type: 'email', placeholder: 'customer@example.com' },
        { key: 'phone', label: 'Phone Number', type: 'tel', placeholder: '+44 20 1234 5678' },
        { key: 'nationality', label: 'Nationality *', type: 'text', placeholder: 'British' }
      ]
    },
    {
      title: "🏠 Address Information", 
      fields: [
        { key: 'address', label: 'Address *', type: 'text', placeholder: 'Street address' },
        { key: 'city', label: 'City *', type: 'text', placeholder: 'City' },
        { key: 'country_of_residence', label: 'Country *', type: 'text', placeholder: 'United Kingdom' },
        { key: 'postal_code', label: 'Postal Code', type: 'text', placeholder: 'SW1A 1AA' }
      ]
    },
    {
      title: "💰 Financial Information",
      fields: [
        { key: 'occupation', label: 'Occupation *', type: 'text', placeholder: 'Professional occupation' },
        { key: 'employer', label: 'Employer', type: 'text', placeholder: 'Company name' },
        { key: 'annual_income', label: 'Annual Income *', type: 'number', placeholder: '50000' },
        { key: 'source_of_funds', label: 'Source of Funds *', type: 'text', placeholder: 'Employment income' }
      ]
    },
    {
      title: "⚖️ KYC & Compliance",
      fields: [
        { key: 'customer_type', label: 'Customer Type *', type: 'select', options: [
          { value: 'individual', label: 'Individual' },
          { value: 'corporate', label: 'Corporate' }
        ]},
        { key: 'risk_assessment', label: 'Risk Assessment *', type: 'select', options: [
          { value: 'low', label: 'Low' },
          { value: 'medium', label: 'Medium' },
          { value: 'high', label: 'High' }
        ]},
        { key: 'pep_status', label: 'PEP Status', type: 'select', options: [
          { value: 'no', label: 'No' },
          { value: 'yes', label: 'Yes' }
        ]},
        { key: 'sanctions_check', label: 'Sanctions Check', type: 'select', options: [
          { value: 'clear', label: 'Clear' },
          { value: 'flagged', label: 'Flagged' }
        ]}
      ]
    },
    {
      title: "📈 Trading Information",
      fields: [
        { key: 'purpose_of_relationship', label: 'Purpose of Relationship *', type: 'text', placeholder: 'Precious metals investment' },
        { key: 'expected_transaction_volume', label: 'Expected Sales Volume', type: 'text', placeholder: '£10,000 - £50,000 annually' }
      ]
    }
  ];
  
  // KYC Trigger Options
  const kycTriggerOptions = [
    { value: 'query', label: '❓ Staff Query', description: 'General compliance questions' },
    { value: 'onboarding', label: '👤 Onboarding Checks', description: 'New customer setup' },
    { value: 'sales', label: '💰 Sales Monitoring', description: 'Sales transaction analysis' },
    { value: 'investigation', label: '🔍 Investigations', description: 'Deep dive analysis' },
    { value: 'annual_review', label: '📅 Annual Reviews', description: 'Yearly compliance check' }
  ];
  
  // Content Type Options  
  const contentTypeOptions = [
    { value: 'daily_crawl', label: '🚀 Run Daily Crawl', description: 'Execute daily news data acquisition job' },
    { value: 'comprehensive', label: '📊 Comprehensive Report', description: 'Detailed market analysis report' },
    { value: 'linkedin_short', label: '📝 LinkedIn Short Post', description: 'Brief social media update' },
    { value: 'linkedin_long', label: '📄 LinkedIn Article', description: 'In-depth professional article' },
    { value: 'teams', label: '💬 Teams Post', description: 'Internal team communication' }
  ];
  


  // Function to add log entries
  const addWorkflowLog = (message, level = 'info') => {
    const newLog = {
      timestamp: new Date().toLocaleTimeString(),
      message,
      level
    };
    setWorkflowLogs(prev => [...prev, newLog]);
  };

  // Function to add workflow results
  const addWorkflowResult = (result) => {
    const workflowResult = {
      id: Date.now(),
      timestamp: new Date().toLocaleString(),
      customerName: `${result.customer_data?.first_name || ''} ${result.customer_data?.last_name || ''}`.trim(),
      customerNumber: result.customer_data?.customer_number || 'N/A',
      requestType: result.request_type || result.trigger_type || 'unknown',
      status: result.workflow_results?.workflow_status || 'unknown',
      riskLevel: result.workflow_results?.risk_level || 'unknown',
      confidence: result.workflow_results?.confidence || 'N/A',
      progressPercentage: result.workflow_results?.progress_percentage || 0,
      complianceResponse: result.compliance_response?.primary_answer || 'No response available',
      workflowResults: result.workflow_results || {},
      rawResult: result
    };
    
    setWorkflowResults(prev => [workflowResult, ...prev]);
  };

  // Toggle expanded state for workflow results
  const toggleResultExpanded = (resultId) => {
    setExpandedResults(prev => ({
      ...prev,
      [resultId]: !prev[resultId]
    }));
  };

  // Poll for workflow logs when in KYC mode
  useEffect(() => {
    if (agentType !== 'kyc') return;
    
    const pollLogs = async () => {
      try {
        const response = await axios.get('/api/workflow-logs');
        if (response.data.success && response.data.logs) {
          // Convert backend logs to frontend format
          const formattedLogs = response.data.logs.map(log => ({
            timestamp: new Date(log.timestamp).toLocaleTimeString(),
            message: log.message,
            level: log.level,
            customer_id: log.customer_id
          }));
          setWorkflowLogs(formattedLogs);
          
          // Auto-detect workflow events and create workflow result boxes
          const recentLogs = response.data.logs.filter(log => 
            new Date(log.timestamp) > new Date(Date.now() - 60000) // Last 60 seconds
          );
          
          // Look for workflow completion events and structured events
          const workflowCompletions = recentLogs.filter(log => 
            log.message.includes('KYC workflow completed successfully') ||
            log.message.includes('WORKFLOW_EVENT:') ||
            log.message.includes('Onboarding decision') ||
            log.message.includes('Risk evaluation') ||
            log.message.includes('KYC verification')
          );
          
          // Note: Removed auto-generation of fake workflow results
          // Only display real workflow results from actual KYC agent responses
        }
      } catch (error) {
        // Silently fail - don't spam console with polling errors
      }
    };

    // Poll immediately, then every 2 seconds
    pollLogs();
    const interval = setInterval(pollLogs, 2000);
    
    return () => clearInterval(interval);
  }, [agentType]);

  // Don't load dynamic prompts automatically - only when refresh button is clicked

  const loadDynamicPrompts = async () => {
    setIsLoadingPrompts(true);
    try {
      const response = await axios.get('/api/prompt-suggestions', {
        params: { max_suggestions: 6 }
      });
      
      if (response.data.success && response.data.suggestions) {
        setDynamicPrompts(response.data.suggestions);
        setLastPromptUpdate(new Date(response.data.generated_at));
        setError(null);
      } else {
        console.warn('Failed to load dynamic prompts, using fallbacks');
        setDynamicPrompts([]);
      }
    } catch (error) {
      console.error('Error loading dynamic prompts:', error);
      setDynamicPrompts([]);
    } finally {
      setIsLoadingPrompts(false);
    }
  };

  // Get prompts for current agent type
  const getPrompts = () => {
    if (dynamicPrompts.length > 0) {
      // Filter dynamic prompts by agent type or use all if none match
      let filteredPrompts = dynamicPrompts;
      
      // For LinkedIn agents, prefer certain categories
      if (agentType === 'linkedin_short' || agentType === 'linkedin_long') {
        const preferredCategories = ['trending', 'breaking', 'market_focus'];
        const preferred = dynamicPrompts.filter(p => preferredCategories.includes(p.category));
        if (preferred.length > 0) {
          filteredPrompts = preferred;
        }
      }
      
      return filteredPrompts.slice(0, 5).map(p => p.prompt);
    }
    
    // Return empty array if no dynamic prompts available
    return [];
  };

  const generateReport = async () => {
    if (!query.trim() && agentType !== 'daily_crawl') {
      setError('Please enter a search query');
      return;
    }

    setIsLoading(true);
    setError(null);
    setReport(null);

    try {
      let response;
      
      // Handle KYC agent separately
      if (agentType === 'kyc') {
        const kycRequest = {
          trigger_type: kycTriggerType,
          query: query.trim()
        };
        
        console.log('🔵 KYC REQUEST SENDING:', kycRequest);
        response = await axios.post('/api/agents/kyc', kycRequest);
        console.log('🟢 KYC RESPONSE RECEIVED:', response.data);
      } else if (agentType === 'daily_crawl') {
        // Handle daily crawl separately
        console.log('🚀 STARTING DAILY CRAWL JOB');
        response = await axios.post('/api/crawl/daily', {
          urls: [] // Empty array for default crawl
        });
        console.log('🟢 DAILY CRAWL RESPONSE RECEIVED:', response.data);
      } else {
        // Handle regular news agents
        response = await axios.post('/api/agents/news', null, {
          params: { 
            query: query.trim(),
            agent_type: agentType,
            days_back: daysBack,
            style: style
          }
        });
      }

      if (response.data.success || agentType === 'kyc' || agentType === 'daily_crawl') {
        console.log('🟡 SETTING REPORT:', response.data);
        setReport(response.data);
        
        // Capture workflow results for KYC agents
        if (agentType === 'kyc' && response.data.workflow_results) {
          console.log('🔵 KYC WORKFLOW RESULTS FOUND:', response.data.workflow_results);
          addWorkflowResult(response.data);
          
          // Parse KYC results for the summary box - only for onboarding workflows
          if (kycTriggerType === 'onboarding') {
            console.log('🟠 ONBOARDING WORKFLOW - Processing KYC results');
            console.log('KYC Response Data:', response.data);
            console.log('Workflow Results:', response.data.workflow_results);
            const finalResult = response.data.workflow_results.final_result;
            console.log('Final Result:', finalResult);
          } else {
            console.log('🟣 QUERY WORKFLOW - kycTriggerType:', kycTriggerType);
            console.log('🟣 Query workflow results processing - assigned_supervisor:', response.data.workflow_results.assigned_supervisor);
          }
          
          // Only process finalResult for onboarding workflows
          if (kycTriggerType === 'onboarding') {
            const finalResult = response.data.workflow_results.final_result;
            if (finalResult && finalResult.components) {
            const kycResultsData = {
              status: finalResult.summary || 'No status available',
              recommendation: finalResult.recommendation || 'No recommendation',
              documentCollection: finalResult.components.document_collection ? {
                status: finalResult.components.document_collection.collection_status,
                requested: finalResult.components.document_collection.requested_documents,
                received: finalResult.components.document_collection.received_documents,
                emailSent: finalResult.components.document_collection.email_sent,
                emailTo: finalResult.components.document_collection.email_details?.to
              } : null,
              kycVerification: finalResult.components.kyc_verification ? {
                status: String(finalResult.components.kyc_verification.verification_status).replace(/^.*\./, '').replace(':', ''),
                confidence: finalResult.components.kyc_verification.confidence_score,
                riskScore: finalResult.components.kyc_verification.risk_score,
                documentChecks: finalResult.components.kyc_verification.document_checks?.map(check => ({
                  type: String(check.document_type).replace(/^.*\./, '').replace(':', ''),
                  status: String(check.status).replace(/^.*\./, '').replace(':', ''),
                  confidence: check.confidence_score
                }))
              } : null,
              riskAssessment: finalResult.components.risk_assessment ? {
                level: finalResult.components.risk_assessment.risk_level,
                score: finalResult.components.risk_assessment.overall_risk_score,
                enhancedDD: finalResult.components.risk_assessment.requires_edd,
                humanReview: finalResult.components.risk_assessment.requires_human_review
              } : null
            };
            console.log('Setting KYC Results:', kycResultsData);
            setKycResults(kycResultsData);
            }
          }
        }
      } else {
        setError(response.data.result?.error || response.data.error || 'Failed to generate report');
      }
    } catch (error) {
      console.error('🔴 AGENT EXECUTION ERROR:', error);
      console.error('🔴 Error response:', error.response?.data);
      setError(`Failed to generate report: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleExampleClick = (exampleQuery) => {
    setQuery(exampleQuery);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !isLoading) {
      generateReport();
    }
  };

  // Handle customer creation success
  // Generate customer data using backend LLM with duplicate prevention
  const generateCustomerData = async (riskProfile = 'medium') => {
    setIsGeneratingData(true);
    try {
      // First check existing customers to prevent duplicates
      const existingCustomersResponse = await axios.get('/customers/');
      const existingEmails = existingCustomersResponse.data.map(c => c.email).filter(Boolean);
      
      const response = await axios.post('/api/kyc/generate-customer-data', {
        customer_type: 'individual',
        risk_profile: riskProfile,
        country: 'United Kingdom',
        existing_emails: existingEmails  // Pass existing emails to prevent duplicates
      });
      
      if (response.data.status === 'success') {
        setKycFormData(response.data.customer_data);
        setError(null);
      } else {
        setError('Failed to generate customer data');
      }
    } catch (error) {
      console.error('Error generating customer data:', error);
      setError('Failed to generate customer data: ' + error.message);
    } finally {
      setIsGeneratingData(false);
    }
  };

  const handleFormChange = (field, value) => {
    setKycFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const submitKycForm = async () => {
    try {
      setIsLoading(true);
      
      // Convert country names to ISO 3166-1 alpha-3 codes
      const countryNameToCode = {
        'United Kingdom': 'GBR',
        'United States': 'USA', 
        'Germany': 'DEU',
        'France': 'FRA',
        'Italy': 'ITA',
        'Spain': 'ESP',
        'Netherlands': 'NLD',
        'Canada': 'CAN',
        'Australia': 'AUS',
        'Switzerland': 'CHE',
        'British': 'GBR',
        'American': 'USA',
        'German': 'DEU',
        'French': 'FRA'
      };
      
      const getCountryCode = (countryName) => {
        if (!countryName) return 'GBR';
        // If already 3 characters, assume it's a code
        if (countryName.length === 3) return countryName;
        // Convert name to code
        return countryNameToCode[countryName] || 'GBR';
      };

      // Map UI field names to database field names
      const mappedFormData = {
        ...kycFormData,
        // Map address fields
        address_line1: kycFormData.address || 'Address not provided',
        country: getCountryCode(kycFormData.country_of_residence),
        nationality: getCountryCode(kycFormData.nationality),
        // Ensure required fields have defaults
        city: kycFormData.city || 'City not provided',
        postal_code: kycFormData.postal_code || '00000'
      };
      
      const response = await axios.post('/api/customers/create', mappedFormData);
      
      if (response.data.success) {
        handleCustomerCreated({
          customer_number: response.data.customer_number,
          name: `${kycFormData.first_name} ${kycFormData.last_name}`,
          workflow_triggered: response.data.kyc_workflow_triggered,
          workflow_status: response.data.workflow_status,
          next_steps: response.data.next_steps
        });
        
        // Parse KYC results if workflow completed
        if (response.data.workflow_results && response.data.workflow_results.final_result) {
          console.log('Customer Creation - KYC Results:', response.data.workflow_results);
          const finalResult = response.data.workflow_results.final_result;
          
          if (finalResult.components) {
            const kycResultsData = {
              status: finalResult.summary || 'No status available',
              recommendation: finalResult.recommendation || 'No recommendation',
              documentCollection: finalResult.components.document_collection ? {
                status: finalResult.components.document_collection.collection_status,
                requested: finalResult.components.document_collection.requested_documents,
                received: finalResult.components.document_collection.received_documents,
                emailSent: finalResult.components.document_collection.email_sent,
                emailTo: finalResult.components.document_collection.email_details?.to
              } : null,
              kycVerification: finalResult.components.kyc_verification ? {
                status: String(finalResult.components.kyc_verification.verification_status).replace(/^.*\./, '').replace(':', ''),
                confidence: finalResult.components.kyc_verification.confidence_score,
                riskScore: finalResult.components.kyc_verification.risk_score,
                documentChecks: finalResult.components.kyc_verification.document_checks?.map(check => ({
                  type: String(check.document_type).replace(/^.*\./, '').replace(':', ''),
                  status: String(check.status).replace(/^.*\./, '').replace(':', ''),
                  confidence: check.confidence_score
                }))
              } : null,
              riskAssessment: finalResult.components.risk_assessment ? {
                level: finalResult.components.risk_assessment.risk_level,
                score: finalResult.components.risk_assessment.overall_risk_score,
                enhancedDD: finalResult.components.risk_assessment.requires_edd,
                humanReview: finalResult.components.risk_assessment.requires_human_review
              } : null
            };
            
            console.log('Setting KYC Results from Customer Creation:', kycResultsData);
            setKycResults(kycResultsData);
          }
        }
        
        // Clear form
        setKycFormData({});
      } else {
        setError(response.data.error || 'Failed to create customer');
      }
    } catch (error) {
      console.error('Error creating customer:', error);
      setError('Failed to create customer: ' + error.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCustomerCreated = (customerInfo) => {
    console.log('✅ AgentWindow: Customer created callback received');
    console.log('📋 COMPLETE CUSTOMER INFO RECEIVED FROM MODAL:');
    console.log('📊 CustomerInfo Keys:', Object.keys(customerInfo));
    
    // Dump all key-value pairs from customerInfo
    Object.entries(customerInfo).forEach(([key, value]) => {
      if (key === 'complete_customer_data' && value) {
        console.log(`📝 ${key}: Complete CustomerData object with ${Object.keys(value).length} fields`);
        console.log('   🔍 CustomerData Key-Value Dump:');
        Object.entries(value).forEach(([k, v]) => {
          console.log(`      ${k}: ${JSON.stringify(v)}`);
        });
      } else if (key === 'kyc_workflow_result' && value) {
        console.log(`🏛️ ${key}: KYC workflow result with ${Object.keys(value).length} fields`);
        console.log('   🔍 KYC Workflow Key-Value Dump:');
        Object.entries(value).forEach(([k, v]) => {
          if (typeof v === 'object' && v !== null) {
            console.log(`      ${k}: ${JSON.stringify(v, null, 2)}`);
          } else {
            console.log(`      ${k}: ${v}`);
          }
        });
      } else {
        console.log(`   ${key}: ${JSON.stringify(value)}`);
      }
    });
    
    // Show success message
    setCustomerCreationSuccess(customerInfo);
    
    // Hide the KYC form after successful creation
    setHideKycForm(true);
    
    // Auto-set KYC onboarding trigger type but don't populate query field
    if (agentType === 'kyc') {
      setKycTriggerType('onboarding');
    }
    
    // Don't auto-clear success message - let user close it manually
    // This allows them to see the workflow status persistently
  };

  // Convert markdown to HTML for display
  const formatMarkdown = (text) => {
    if (!text) return '';
    
    return text
      // Headers
      .replace(/^### (.*$)/gm, '<h3>$1</h3>')
      .replace(/^## (.*$)/gm, '<h2>$1</h2>')
      .replace(/^# (.*$)/gm, '<h1>$1</h1>')
      // Links
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="report-link">$1</a>')
      // Bold text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      // Italic text
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      // Line breaks
      .replace(/\n\n/g, '</p><p>')
      .replace(/\n/g, '<br/>');
  };

  return (
    <div className="news-agent-wrapper">
      <div className="news-agent-header">
        <h2>🤖 AI Agents</h2>
        <p>Professional AI agents for news analysis and compliance management with intelligent search capabilities</p>
        
        {/* Row 1: Agent Selection Buttons */}
        <div className="agent-selection-row">
          <div className="agent-buttons">
            <button 
              className={`agent-btn ${(agentType === 'daily_crawl' || agentType === 'comprehensive' || agentType === 'linkedin_short' || agentType === 'linkedin_long' || agentType === 'teams') ? 'active' : ''}`}
              onClick={() => setAgentType('comprehensive')}
              disabled={isLoading}
            >
              📰 News and Content
            </button>
            <button 
              className={`agent-btn ${agentType === 'kyc' ? 'active' : ''}`}
              onClick={() => setAgentType('kyc')}
              disabled={isLoading}
            >
              🏛️ KYC Compliance
            </button>
          </div>
        </div>
        
        {/* Row 2: Content Type Buttons (News and Content) */}
        {(agentType === 'daily_crawl' || agentType === 'comprehensive' || agentType === 'linkedin_short' || agentType === 'linkedin_long' || agentType === 'teams') && (
          <div className="content-type-section">
            <label className="content-type-label">Content Type:</label>
            <div className="content-buttons-grid">
              {contentTypeOptions.map((option) => (
                <button
                  key={option.value}
                  className={`content-btn ${contentType === option.value ? 'active' : ''}`}
                  onClick={() => {
                    setContentType(option.value);
                    setAgentType(option.value); // Update agentType to match the selected content type
                  }}
                  disabled={isLoading}
                  title={option.description}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        )}
        
        {/* Row 3: Agent Options */}
        {agentType === 'kyc' && (
              <div className="trigger-type-section">
                <label className="trigger-type-label">Trigger Type:</label>
                <div className="trigger-buttons-grid">
                  {kycTriggerOptions.map((option) => (
                    <button
                      key={option.value}
                      className={`trigger-btn ${kycTriggerType === option.value ? 'active' : ''}`}
                      onClick={() => setKycTriggerType(option.value)}
                      disabled={isLoading}
                      title={option.description}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
        )}
        


        
        {/* Customer Creation Success Banner */}
        {agentType === 'kyc' && customerCreationSuccess && (
          <div className="customer-success-banner" style={{marginBottom: '20px'}}>
            <div className="success-header">
              ✅ Customer Created Successfully!
            </div>
            <div className="success-details">
              <strong>{customerCreationSuccess.name}</strong> (ID: {customerCreationSuccess.customer_number})
              <br />
              {customerCreationSuccess.workflow_triggered && (
                <>
                  <div style={{marginTop: '8px', padding: '8px', backgroundColor: '#e8f5e8', borderRadius: '4px'}}>
                    <div style={{fontWeight: 'bold', color: '#2d5a2d', marginBottom: '4px'}}>
                      🔄 KYC Workflow Status: TRIGGERED
                    </div>
                    <div style={{fontSize: '13px', color: '#2d5a2d', marginBottom: '8px'}}>
                      {customerCreationSuccess.workflow_status}
                    </div>
                    {customerCreationSuccess.next_steps && (
                      <div>
                        <div style={{fontWeight: 'bold', color: '#2d5a2d', fontSize: '13px', marginBottom: '4px'}}>
                          Workflow Steps:
                        </div>
                        <ul style={{fontSize: '12px', color: '#2d5a2d', margin: '0', paddingLeft: '16px'}}>
                          {customerCreationSuccess.next_steps.map((step, index) => (
                            <li key={index} style={{marginBottom: '2px'}}>{step}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                  
                  {/* Auto-dismiss after workflow completes */}
                  <div style={{marginTop: '8px'}}>
                    <button 
                      onClick={() => setCustomerCreationSuccess(null)}
                      style={{
                        padding: '6px 12px',
                        backgroundColor: '#6c757d',
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      ✕ Dismiss
                    </button>
                  </div>
                  
                  <small style={{color: '#666'}}>
                    💡 KYC workflows are automatically triggered. Watch the live logs and workflow results below.
                  </small>
                </>
              )}
            </div>
            <button 
              className="close-success"
              onClick={() => setCustomerCreationSuccess(null)}
            >
              ✕
            </button>
          </div>
        )}

        
      </div>

      {error && (
        <div className="error" style={{ marginBottom: '20px' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {isLoading && (
        <div className="loading" style={{ textAlign: 'center', padding: '40px' }}>
          <div className="spinner"></div>
          <p>AI agent is analyzing articles and generating your report...</p>
          <p style={{ fontSize: '12px', color: '#666' }}>This may take 30-60 seconds</p>
        </div>
      )}

      {/* Conditional Content Based on Agent Type and Trigger */}
      {agentType === 'kyc' && kycTriggerType === 'onboarding' && !hideKycForm ? (
        /* KYC Onboarding: Show Comprehensive Customer Creation Form */
        <div className="kyc-onboarding-section">
          <div className="onboarding-header">
            <h4>👤 KYC Customer Onboarding</h4>
            <p>Create new customer with comprehensive KYC details</p>
            <div className="generation-controls">
              <div className="risk-profile-selector">
                <label htmlFor="risk-profile">Risk Profile:</label>
                <select 
                  id="risk-profile"
                  value={kycFormData.risk_profile || 'medium'}
                  onChange={(e) => handleFormChange('risk_profile', e.target.value)}
                  className="risk-profile-select"
                >
                  <option value="low">🟢 Low Risk - Standard customer</option>
                  <option value="medium">🟡 Medium Risk - Additional checks needed</option>
                  <option value="high">🔴 High Risk - Enhanced due diligence required</option>
                </select>
              </div>
              
              <button 
                className={`generate-data-btn ${isGeneratingData ? 'loading' : ''}`}
                onClick={() => generateCustomerData(kycFormData.risk_profile || 'medium')}
                disabled={isGeneratingData || isLoading}
              >
                {isGeneratingData ? (
                  <>
                    <div className="mini-spinner"></div>
                    Generating...
                  </>
                ) : (
                  <>
                    🎲 Generate Sample Data
                  </>
                )}
              </button>
              <span className="generation-info">Auto-fills form with realistic customer data based on selected risk profile</span>
            </div>
          </div>
          
          {/* Paginated Form */}
          <div className="paginated-form">
            {/* Form Progress */}
            <div className="form-progress">
              <div className="progress-bar">
                <div 
                  className="progress-fill"
                  style={{ width: `${((currentFormPage + 1) / formSections.length) * 100}%` }}
                ></div>
              </div>
              <span className="progress-text">
                Step {currentFormPage + 1} of {formSections.length}: {formSections[currentFormPage]?.title}
              </span>
            </div>

            {/* Current Form Section */}
            <div className="form-section">
              <h5>{formSections[currentFormPage]?.title}</h5>
              <div className="form-fields">
                {formSections[currentFormPage]?.fields.map((field) => (
                  <div key={field.key} className="form-group">
                    <label>{field.label}</label>
                    {field.type === 'select' ? (
                      <select 
                        value={kycFormData[field.key] || (field.options?.[0]?.value || '')} 
                        onChange={(e) => handleFormChange(field.key, e.target.value)}
                      >
                        {field.options?.map(option => (
                          <option key={option.value} value={option.value}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input 
                        type={field.type} 
                        value={kycFormData[field.key] || ''} 
                        onChange={(e) => handleFormChange(field.key, e.target.value)}
                        placeholder={field.placeholder} 
                      />
                    )}
                  </div>
                ))}
              </div>
            </div>
            
            {/* Form Navigation */}
            <div className="form-navigation">
              <button 
                className="nav-btn prev"
                onClick={() => setCurrentFormPage(prev => Math.max(0, prev - 1))}
                disabled={currentFormPage === 0}
              >
                ◀ Previous
              </button>
              
              <span className="page-indicator">
                {currentFormPage + 1} / {formSections.length}
              </span>
              
              {currentFormPage < formSections.length - 1 ? (
                <button 
                  className="nav-btn next"
                  onClick={() => setCurrentFormPage(prev => Math.min(formSections.length - 1, prev + 1))}
                >
                  Next ▶
                </button>
              ) : (
                <button 
                  className="create-customer-btn-primary"
                  onClick={submitKycForm}
                  disabled={isLoading || !kycFormData.first_name || !kycFormData.last_name || !kycFormData.email}
                >
                  {isLoading ? (
                    <>
                      <div className="spinner inline-spinner"></div>
                      Creating Customer...
                    </>
                  ) : (
                    '✅ Create Customer & Start KYC'
                  )}
                </button>
              )}
            </div>

          </div>
        </div>
      ) : (agentType !== 'kyc' || (agentType === 'kyc' && kycTriggerType !== 'onboarding')) ? (
        /* Normal Prompt/Search Interface - Show for non-KYC agents OR KYC staff queries */
        <>
          {/* Row 4: Example Prompts Above Input Box */}
          <div className="example-prompts-section">
            <div className="prompts-header-inline">
              <div className="prompts-title-section">
                <h4>
                  {dynamicPrompts.length > 0 ? '🎯 Smart Prompts (Based on Latest Articles):' : 'Example Prompts:'}
                </h4>
                <button
                  className={`refresh-icon-btn ${isLoadingPrompts ? 'loading' : ''}`}
                  onClick={loadDynamicPrompts}
                  disabled={isLoadingPrompts || isLoading}
                  title={`Refresh prompts based on latest articles${lastPromptUpdate ? ' - Last updated: ' + lastPromptUpdate.toLocaleTimeString() : ''}`}
                >
                  {isLoadingPrompts ? (
                    <div className="mini-spinner"></div>
                  ) : (
                    '🔄'
                  )}
                </button>
              </div>
              {dynamicPrompts.length > 0 && (
                <div className="prompt-legend-inline">
                  <span className="legend-item">
                    <span className="legend-color category-trending"></span>
                    Trending
                  </span>
                  <span className="legend-item">
                    <span className="legend-color category-breaking"></span>
                    Breaking
                  </span>
                  <span className="legend-item">
                    <span className="legend-color category-market_focus"></span>
                    Market Focus
                  </span>
                  <span className="legend-item">
                    <span className="legend-color category-analysis"></span>
                    Analysis
                  </span>
                </div>
              )}
            </div>
            
            <div className="prompts-container-inline">
              {getPrompts().map((prompt, index) => {
                // Find the dynamic prompt data for enhanced display
                const dynamicPrompt = dynamicPrompts.find(p => p.prompt === prompt);
                
                return (
                  <button
                    key={`${prompt}-${index}`}
                    className={`prompt-btn-inline ${dynamicPrompt ? `category-${dynamicPrompt.category}` : 'fallback'}`}
                    onClick={() => handleExampleClick(prompt)}
                    disabled={isLoading || isLoadingPrompts}
                    title={dynamicPrompt ? 
                      `Category: ${dynamicPrompt.category} | Source: ${dynamicPrompt.source_channel} | ${dynamicPrompt.article_count} articles` : 
                      'Fallback prompt'
                    }
                  >
                    <span className="prompt-text">{prompt}</span>
                    {dynamicPrompt && (
                      <span className="prompt-metadata">
                        <span className="category-tag">{dynamicPrompt.category}</span>
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Row 5: Search Input */}
          <div className="news-input-container">
            <input
              type="text"
              className="news-input"
              placeholder={agentType === 'kyc' ? 
                "Enter compliance query (e.g. 'AML requirements for gold purchases', 'customer due diligence', 'suspicious activity reporting')..." :
                "Enter news query (e.g. 'gold prices', 'Federal Reserve policy', 'Bitcoin trends')..."}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
            />
            {agentType !== 'kyc' && (
              <div className="inline-option-group">
                <label>Days Back:</label>
                <select 
                  className="inline-option-select"
                  value={daysBack}
                  onChange={(e) => setDaysBack(parseInt(e.target.value))}
                  disabled={isLoading}
                >
                  <option value={1}>1 day</option>
                  <option value={2}>2 days</option>
                  <option value={3}>3 days</option>
                  <option value={7}>1 week</option>
                  <option value={14}>2 weeks</option>
                  <option value={30}>1 month</option>
                </select>
              </div>
            )}
            {/* Show Run Agent button for non-KYC agents OR KYC staff queries (not onboarding workflows) */}
            {(agentType !== 'kyc' || (agentType === 'kyc' && kycTriggerType !== 'onboarding')) && (
              <button 
                className={`news-generate-btn ${(isLoading || !query.trim()) ? 'disabled' : ''}`}
                onClick={generateReport} 
                disabled={isLoading || !query.trim()}
              >
                {isLoading ? (
                  <>
                    <div className="spinner inline-spinner"></div>
                    Generating...
                  </>
                ) : (
                  '🚀 Run Agent'
                )}
              </button>
            )}
          </div>
        </>
      ) : null}

      {report && (
        <div className="report-container">
          <div className="report-header">
            <h3>
              {agentType === 'daily_crawl' && '🚀 Daily Crawl Job Results'}
              {agentType === 'comprehensive' && '📊 Comprehensive News Report'}
              {agentType === 'linkedin_short' && '📝 LinkedIn Short Post'}
              {agentType === 'linkedin_long' && '📄 LinkedIn Article'}
              {agentType === 'teams' && '💬 Teams Post'}
              {agentType === 'kyc' && '🏛️ KYC Compliance Analysis'}
            </h3>
            <div className="report-stats">
              {agentType === 'kyc' ? (
                <>
                  <span className="stat-item">🏛️ Agent: KYC Compliance</span>
                  <span className="stat-item">🎯 Trigger: {report.request_type || kycTriggerType}</span>
                  <span className="stat-item">⚖️ Request: {report.request_type}</span>
                  {report.workflow_results && (
                    <>
                      <span className="stat-item">📊 Status: {report.workflow_results.workflow_status}</span>
                      <span className="stat-item">🔴 Risk: {report.workflow_results.risk_level}</span>
                    </>
                  )}
                </>
              ) : (
                <>
                  <span className="stat-item">🤖 Agent: {report.agent_type}</span>
                  <span className="stat-item">🎯 Query: "{report.query}"</span>
                  <span className="stat-item">📅 Days: {report.days_back || daysBack}</span>
                  {(report.agent_type === 'linkedin_short' || report.agent_type === 'linkedin_long') && (
                    <span className="stat-item">🎨 Style: {report.style || style}</span>
                  )}
                </>
              )}
              {report.result?.articles_found && (
                <span className="stat-item">📰 Articles: {report.result.articles_found}</span>
              )}
            </div>
          </div>

          <div className="report-content">
            {agentType === 'kyc' ? (
              <div className="kyc-report">
                {report.success ? (
                  <div>
                    <h3>🏛️ KYC Compliance Analysis Results</h3>
                    
                    {report.workflow_results && (
                      <div className="kyc-summary">
                        <div className="kyc-stat">
                          <strong>Request ID:</strong> {report.workflow_results.request_id}
                        </div>
                        <div className="kyc-stat">
                          <strong>Workflow Status:</strong> 
                          <span className={`status-badge ${report.workflow_results.workflow_status}`}>
                            {report.workflow_results.workflow_status}
                          </span>
                        </div>
                        <div className="kyc-stat">
                          <strong>Risk Level:</strong> 
                          <span className={`risk-badge ${report.workflow_results.risk_level}`}>
                            {report.workflow_results.risk_level}
                          </span>
                        </div>
                        {report.workflow_results.todo_management_used && (
                          <div className="todo-section">
                            <h4>📋 Todo Management</h4>
                            <div className="todo-stats">
                              <span>Complexity: <strong>{report.workflow_results.inquiry_complexity}</strong></span>
                              <span>Todos Created: <strong>{report.workflow_results.todos_created}</strong></span>
                              <span>Todos Completed: <strong>{report.workflow_results.todos_completed}</strong></span>
                              <span>Progress: <strong>{Math.round(report.workflow_results.progress_percentage)}%</strong></span>
                            </div>
                          </div>
                        )}
                        
                        {report.workflow_results.hitl_required && (
                          <div className="hitl-alert">
                            <strong>⚠️ Human Review Required</strong>
                            <p>This case requires manual review by compliance team.</p>
                          </div>
                        )}
                        
                        {report.workflow_results.account_blocked && (
                          <div className="block-alert">
                            <strong>🚫 Account Blocked</strong>
                            <p>Account has been blocked pending investigation.</p>
                          </div>
                        )}
                        
                      </div>
                    )}
                    
                    {/* SEARCH RESULTS SUMMARY BOX */}
                    {report.search_results && (
                      <details className="search-summary-box">
                        <summary className="search-summary-header">
                          📊 Search Results Summary (Click to expand)
                          <span className="total-count">
                            Total: {(report.search_results.elasticsearch_results?.length || 0) + (report.search_results.graph_results?.length || 0)} documents found
                          </span>
                        </summary>
                        <div className="search-summary-content">
                          
                          {/* Quick Stats */}
                          <div className="search-stats-grid">
                            <div className="stat-box es-stat">
                              <div className="stat-number">{report.search_results.elasticsearch_results?.length || 0}</div>
                              <div className="stat-label">🔍 Elasticsearch Results</div>
                            </div>
                            <div className="stat-box neo-stat">
                              <div className="stat-number">{report.search_results.graph_results?.length || 0}</div>
                              <div className="stat-label">🕸️ Neo4j Graph Results</div>
                            </div>
                            {report.search_results.deduplication_summary && (
                              <div className="stat-box dup-stat">
                                <div className="stat-number">{report.search_results.deduplication_summary.duplicates_removed || 0}</div>
                                <div className="stat-label">🔄 Duplicates Removed</div>
                              </div>
                            )}
                          </div>

                          {/* Elasticsearch Results List */}
                          {report.search_results.articles && report.search_results.articles.length > 0 && (
                            <div className="results-section">
                              <h4>🔍 Elasticsearch Documents ({report.search_results.elasticsearch_results?.length || 0})</h4>
                              <div className="results-list">
                                {report.search_results.articles.slice(0, 5).map((article, index) => (
                                  <div key={index} className="result-item es-result">
                                    <div className="result-title">📄 {article.title || 'Untitled Document'}</div>
                                    <div className="result-meta">
                                      <span className="result-id">ID: {article.id ? `${article.id.substring(0, 15)}...` : 'N/A'}</span>
                                      <span className="result-score">Score: {(article._score || 0).toFixed(2)}</span>
                                    </div>
                                  </div>
                                ))}
                                {report.search_results.articles.length > 5 && (
                                  <div className="more-results">... and {report.search_results.articles.length - 5} more</div>
                                )}
                              </div>
                            </div>
                          )}

                          {/* Neo4j Graph Results List */}
                          {report.search_results.graph_results && report.search_results.graph_results.length > 0 && (
                            <div className="results-section">
                              <h4>🕸️ Graph Discovery Documents ({report.search_results.graph_results?.length || 0})</h4>
                              <div className="results-list">
                                {report.search_results.graph_results.slice(0, 5).map((result, index) => (
                                  <div key={index} className="result-item graph-result">
                                    <div className="result-title">🔗 {result.title || 'Untitled Document'}</div>
                                    <div className="result-meta">
                                      <span className="result-id">ID: {result.id ? `${result.id.substring(0, 15)}...` : 'N/A'}</span>
                                      <span className="result-method">{result.discovery_method}</span>
                                      <span className="result-strength">Strength: {(result.relationship_strength || 0).toFixed(2)}</span>
                                    </div>
                                  </div>
                                ))}
                                {report.search_results.graph_results.length > 5 && (
                                  <div className="more-results">... and {report.search_results.graph_results.length - 5} more</div>
                                )}
                              </div>
                            </div>
                          )}

                          {/* Removed Duplicates List */}
                          {report.search_results.duplicates_removed && report.search_results.duplicates_removed.length > 0 && (
                            <div className="results-section">
                              <h4>🔄 Duplicates Removed ({report.search_results.duplicates_removed.length})</h4>
                              <p className="section-description">These were found by Graph RAG but already existed in Elasticsearch results:</p>
                              <div className="results-list">
                                {report.search_results.duplicates_removed.slice(0, 3).map((duplicate, index) => (
                                  <div key={index} className="result-item duplicate-result">
                                    <div className="result-title">🗂️ {duplicate.title || 'Untitled Document'}</div>
                                    <div className="result-meta">
                                      <span className="result-id">ID: {duplicate.id ? `${duplicate.id.substring(0, 15)}...` : 'N/A'}</span>
                                      <span className="result-reason">{duplicate.removed_reason}</span>
                                    </div>
                                  </div>
                                ))}
                                {report.search_results.duplicates_removed.length > 3 && (
                                  <div className="more-results">... and {report.search_results.duplicates_removed.length - 3} more</div>
                                )}
                              </div>
                            </div>
                          )}

                        </div>
                      </details>
                    )}
                    
                    {/* 1. FIRST: Show Compliance Response (Primary Answer) */}
                    {report.compliance_response && (
                      <div className="compliance-response-section">
                        <h3>🎯 Compliance Answer</h3>
                        <div className="compliance-content">
                          <div className="primary-answer">
                            <div className="answer-content" 
                                 dangerouslySetInnerHTML={{ __html: report.compliance_response.primary_answer?.replace(/\n/g, '<br/>') || 'No answer provided' }}>
                            </div>
                          </div>
                          
                          <div className="compliance-metadata">
                            <div className="metadata-item">
                              <strong>Regulatory Basis:</strong> {report.compliance_response.regulatory_basis || 'N/A'}
                            </div>
                            <div className="metadata-item">
                              <strong>Confidence Score:</strong> 
                              <span className="confidence-score">{((report.compliance_response.confidence_score || 0) * 100).toFixed(0)}%</span>
                            </div>
                            {report.compliance_response.applicable_thresholds && (
                              <div className="thresholds-section">
                                <strong>Applicable Thresholds:</strong>
                                <div className="thresholds-grid">
                                  {Object.entries(report.compliance_response.applicable_thresholds).map(([key, value]) => (
                                    <div key={key} className="threshold-item">
                                      {key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}: <strong>{value}</strong>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    )}
                    
                    {/* 2. SECOND: Show Search Results & References - Collapsed by default for cleaner UI */}
                    {report.search_results && false && (
                      <div className="search-results-section">
                        <h3>📚 Search Results & References</h3>
                        
                        {/* Search Summary */}
                        {report.search_results.search_summary && (
                          <div className="search-summary">
                            <h4>📊 Reference Summary</h4>
                            <div className="summary-stats">
                              <div className="summary-stat">
                                <span className="stat-icon">📚</span>
                                <span className="stat-label">Knowledge Base Matches:</span>
                                <span className="stat-value">{report.search_results.search_summary.elasticsearch_matches || 0}</span>
                              </div>
                              <div className="summary-stat">
                                <span className="stat-icon">🔗</span>
                                <span className="stat-label">Related Regulations:</span>
                                <span className="stat-value">{report.search_results.search_summary.graph_relationships || 0}</span>
                              </div>
                              <div className="summary-stat">
                                <span className="stat-icon">📖</span>
                                <span className="stat-label">Total References:</span>
                                <span className="stat-value">{report.search_results.search_summary.total_references || 0}</span>
                              </div>
                            </div>
                            {report.search_results.search_summary.search_coverage && (
                              <div className="search-coverage">
                                <strong>Coverage Areas:</strong> {report.search_results.search_summary.search_coverage.join(', ')}
                              </div>
                            )}
                          </div>
                        )}
                        
                        {/* Elasticsearch Direct Results */}
                        {report.search_results.elasticsearch_direct_matches && (
                          <div className="elasticsearch-results">
                            <div className="section-header-enhanced">
                              <div className="section-title">
                                <h4>🔍 Direct Document Matches</h4>
                                <div className="search-type-badge direct-match">ELASTICSEARCH DIRECT</div>
                              </div>
                              <div className="section-description">
                                <p><strong>What this shows:</strong> Exact documents from our compliance knowledge base that directly match your query terms.</p>
                                <div className="search-tip">
                                  <span className="tip-icon">💡</span>
                                  <strong>Search tip:</strong> To find these documents directly, search for: <code>"{query}"</code>
                                </div>
                              </div>
                            </div>
                            
                            <div className="search-metadata">
                              <span><strong>Index:</strong> {report.search_results.elasticsearch_direct_matches.index_used}</span>
                              <span><strong>Total Found:</strong> {report.search_results.elasticsearch_direct_matches.total_matches}</span>
                              <span><strong>Showing:</strong> Top {Math.min(report.search_results.elasticsearch_direct_matches.results?.length || 0, report.search_results.elasticsearch_direct_matches.total_matches)} results</span>
                            </div>
                            
                            {report.search_results.elasticsearch_direct_matches.results && report.search_results.elasticsearch_direct_matches.results.length > 0 ? (
                              <div className="elasticsearch-documents">
                                {report.search_results.elasticsearch_direct_matches.results.map((doc, index) => (
                                  <div key={index} className="search-document direct-document">
                                    <div className="doc-header">
                                      <div className="doc-title-row">
                                        <span className="doc-icon">📄</span>
                                        <h5>{doc.title || 'Regulatory Document'}</h5>
                                        <span className="match-type-indicator direct">DIRECT MATCH</span>
                                      </div>
                                      <div className="doc-metadata">
                                        <span className="doc-type">{doc.document_type?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) || 'Document'}</span>
                                        <span className="relevance-score high">{(doc.relevance_score * 100 || 0).toFixed(0)}% relevant</span>
                                      </div>
                                    </div>
                                    <div className="doc-details">
                                      <div className="doc-source">📊 Source: {doc.source}</div>
                                      {doc.category && <div className="doc-category">🏷️ Category: {doc.category.replace('_', ' ')}</div>}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <div className="no-results">No direct document matches found for your query.</div>
                            )}
                          </div>
                        )}
                        
                        {/* Neo4j Graph Relationships */}
                        {report.search_results.neo4j_graph_relationships && (
                          <div className="neo4j-results">
                            <div className="section-header-enhanced">
                              <div className="section-title">
                                <h4>🕸️ Related Knowledge Connections</h4>
                                <div className="search-type-badge graph-relationship">NEO4J GRAPH RAG</div>
                              </div>
                              <div className="section-description">
                                <p><strong>What this shows:</strong> Related regulations and policies discovered through knowledge graph relationships. These may not directly contain your search terms but are conceptually connected.</p>
                                <div className="search-tip">
                                  <span className="tip-icon">💡</span>
                                  <strong>Search tip:</strong> To explore relationships, search for connected terms like: {report.search_results.neo4j_graph_relationships.results?.[0]?.connected_elements?.map(el => `"${el}"`).join(', ') || 'related concepts'}
                                </div>
                              </div>
                            </div>
                            
                            <div className="search-metadata">
                              <span><strong>Total Relationships:</strong> {report.search_results.neo4j_graph_relationships.total_relationships}</span>
                              <span><strong>Connection Types:</strong> {[...new Set(report.search_results.neo4j_graph_relationships.results?.map(r => r.relationship_type) || [])].join(', ')}</span>
                            </div>
                            
                            {report.search_results.neo4j_graph_relationships.results && report.search_results.neo4j_graph_relationships.results.length > 0 ? (
                              <div className="graph-relationships">
                                {report.search_results.neo4j_graph_relationships.results.map((rel, index) => (
                                  <div key={index} className="graph-relationship relational-document">
                                    <div className="relationship-header">
                                      <div className="relationship-title-row">
                                        <span className="relationship-icon">🔗</span>
                                        <h5>{rel.relationship_type.replace('_', ' ')}</h5>
                                        <span className="match-type-indicator relational">GRAPH CONNECTION</span>
                                      </div>
                                      <div className="relationship-metadata">
                                        <span className="relationship-strength strong">Connection Strength: {(rel.strength * 100 || 0).toFixed(0)}%</span>
                                      </div>
                                    </div>
                                    <div className="relationship-content">
                                      {rel.connected_elements && (
                                        <div className="connected-elements">
                                          <div className="elements-header">
                                            <span className="elements-icon">🏷️</span>
                                            <strong>Connected Compliance Topics:</strong>
                                          </div>
                                          <div className="elements-list">
                                            {rel.connected_elements.map((element, i) => (
                                              <span key={i} className="element-tag graph-tag">{element}</span>
                                            ))}
                                          </div>
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <div className="no-results">No graph relationships found for your query.</div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                    
                    {/* 3. THIRD: Show Search Results Details - Collapsible */}
                    <details className="search-details-section">
                      <summary className="search-summary">📚 Search Results & Document Matches (Click to expand)</summary>
                      <div className="search-details-content">
                        
                        {/* 1. Elasticsearch Document Matches */}
                        {report.search_results && report.search_results.articles && report.search_results.articles.length > 0 && (
                          <div className="es-matches-section">
                            <h4>📄 Elasticsearch Direct Matches ({report.search_results.articles.length})</h4>
                            <p className="match-description">Documents with direct text matches from the KYC knowledge base:</p>
                            <div className="document-list">
                              {report.search_results.articles.map((doc, index) => (
                                <div key={index} className="document-item">
                                  <div className="document-header">
                                    <span className="doc-title">📑 {doc.title || doc.source_title || 'Untitled Document'}</span>
                                    <span className="doc-score">Relevance: {(doc.relevance_score || doc._score || 0).toFixed(2)}</span>
                                  </div>
                                  <div className="document-meta">
                                    <span className="doc-type">{doc.document_type || doc.category || 'Document'}</span>
                                    {doc.source && <span className="doc-source">Source: {doc.source}</span>}
                                    <span className="doc-id">ID: {doc.id ? `${doc.id.substring(0, 20)}...` : 'N/A'}</span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* 2. Neo4j Graph Relationship Matches */}
                        {report.search_results && report.search_results.graph_results && report.search_results.graph_results.length > 0 && (
                          <div className="graph-matches-section">
                            <h4>🕸️ Graph Relationship Discoveries ({report.search_results.graph_results.length})</h4>
                            <p className="match-description">Related documents found through knowledge graph relationships:</p>
                            <div className="document-list">
                              {report.search_results.graph_results.map((relation, index) => (
                                <div key={index} className="document-item graph-item">
                                  <div className="document-header">
                                    <span className="doc-title">🔗 {relation.source_title || relation.title || 'Untitled Relationship'}</span>
                                    <span className="doc-score">Strength: {(relation.relationship_strength || relation._score || 0).toFixed(2)}</span>
                                  </div>
                                  <div className="document-meta">
                                    <span className="doc-type">{relation.relationship_type || 'RELATED_TO'}</span>
                                    {relation.authority && <span className="doc-source">Authority: {relation.authority}</span>}
                                    {relation.category && <span className="doc-category">Category: {relation.category}</span>}
                                    <span className="doc-id">ID: {relation.id ? `${relation.id.substring(0, 20)}...` : 'N/A'}</span>
                                  </div>
                                  {relation.match_reason && (
                                    <div className="match-reason">
                                      <small>{relation.match_reason}</small>
                                    </div>
                                  )}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Deduplication Details */}
                        {report.search_results && report.search_results.deduplication_summary && (
                          <div className="deduplication-section">
                            <h4>🔄 Search Deduplication Analysis</h4>
                            <p className="match-description">Graph RAG discovered additional documents, but some were already found by Elasticsearch:</p>
                            
                            <div className="dedup-stats">
                              <div className="stat-row">
                                <span className="stat-label">🔍 Elasticsearch Found:</span>
                                <span className="stat-value">{report.search_results.elasticsearch_results?.length || 0} documents</span>
                              </div>
                              <div className="stat-row">
                                <span className="stat-label">🕸️ Graph RAG Discovered:</span>
                                <span className="stat-value">{report.search_results.deduplication_summary.total_graph_found || 0} documents</span>
                              </div>
                              <div className="stat-row">
                                <span className="stat-label">✨ Unique Graph Documents:</span>
                                <span className="stat-value">{report.search_results.deduplication_summary.unique_graph_kept || 0} kept</span>
                              </div>
                              <div className="stat-row">
                                <span className="stat-label">🔄 Duplicates Removed:</span>
                                <span className="stat-value">{report.search_results.deduplication_summary.duplicates_removed || 0} documents</span>
                              </div>
                            </div>

                            {/* Show removed duplicates */}
                            {report.search_results.duplicates_removed && report.search_results.duplicates_removed.length > 0 && (
                              <div className="duplicates-removed">
                                <h5>🗂️ Duplicates Removed (Graph RAG found these, but they were already in Elasticsearch results):</h5>
                                <div className="document-list">
                                  {report.search_results.duplicates_removed.map((duplicate, index) => (
                                    <div key={index} className="document-item duplicate-item">
                                      <div className="document-header">
                                        <span className="doc-title">📑 {duplicate.title || 'Untitled Document'}</span>
                                        <span className="doc-score">Strength: {(duplicate.relationship_strength || 0).toFixed(2)}</span>
                                      </div>
                                      <div className="document-meta">
                                        <span className="doc-type">{duplicate.discovery_method || 'Graph Discovery'}</span>
                                        <span className="doc-id">ID: {duplicate.id ? `${duplicate.id.substring(0, 20)}...` : 'N/A'}</span>
                                      </div>
                                      <div className="duplicate-reason">
                                        <small>🔄 {duplicate.removed_reason}</small>
                                      </div>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        )}

                        {/* 4. Final Total Results Used in Report */}
                        {report.search_results && report.search_results.final_total_results && report.search_results.final_total_results.length > 0 && (
                          <div className="final-results-section">
                            <h4>✨ Final Articles Used in Report ({report.search_results.final_total_results.length})</h4>
                            <p className="match-description">These are the deduplicated articles actually used to generate the compliance report:</p>
                            <div className="document-list">
                              {report.search_results.final_total_results.map((doc, index) => (
                                <div key={index} className="document-item final-item">
                                  <div className="document-header">
                                    <span className="doc-title">✅ {doc.title || doc.source_title || 'Untitled Document'}</span>
                                    <span className="doc-score">Score: {(doc._score || 0).toFixed(2)}</span>
                                  </div>
                                  <div className="document-meta">
                                    <span className="doc-type">{doc.document_type || doc.category || 'Document'}</span>
                                    {doc.source && <span className="doc-source">Source: {doc.source}</span>}
                                    <span className="doc-id">ID: {doc.id ? `${doc.id.substring(0, 20)}...` : 'N/A'}</span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Show message if no detailed results available */}
                        {(!report.search_results || 
                          (!report.search_results.articles?.length && 
                           !report.search_results.graph_results?.length && 
                           !report.search_results.final_total_results?.length)) && (
                          <div className="no-details">
                            <p>No detailed search results available to display.</p>
                          </div>
                        )}

                      </div>
                    </details>

                    {/* 4. FOURTH: Show Debug Information (Reasoning Chain & Audit Trail) - Collapsible */}
                    <details className="debug-section">
                      <summary className="debug-summary">🔍 Technical Details & Analysis (Click to expand)</summary>
                      <div className="debug-content">
                      <h3>🔍 Debug & Analysis Details</h3>
                      
                      {/* Reasoning Chain */}
                      {report.workflow_results && report.workflow_results.reasoning_chain && report.workflow_results.reasoning_chain.length > 0 && (
                        <div className="reasoning-section">
                          <h4>🧠 Agent Reasoning Steps ({report.workflow_results.reasoning_chain.length})</h4>
                          <div className="reasoning-container">
                            {report.workflow_results.reasoning_chain.map((reason, index) => (
                              <div key={index} className="reasoning-step">
                                <span className="step-number">{index + 1}</span>
                                <span className="step-content">{reason}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Audit Trail */}
                      {report.audit_trail && (
                        <div className="audit-trail-section">
                          <h4>📋 Processing Audit Trail</h4>
                          
                          {report.audit_trail.query_details && (
                            <div className="query-details">
                              <h5>Query Details:</h5>
                              <div className="query-info">
                                <div><strong>Query:</strong> {report.audit_trail.query_details.query_text || 'N/A'}</div>
                                <div><strong>Type:</strong> {report.audit_trail.query_details.query_type || 'N/A'}</div>
                                <div><strong>User:</strong> {report.audit_trail.query_details.user_id || 'N/A'}</div>
                              </div>
                            </div>
                          )}
                          
                          {report.audit_trail.processing_stages && (
                            <div className="processing-stages">
                              <h5>Processing Stages ({report.audit_trail.processing_stages.length}):</h5>
                              <div className="stages-list">
                                {report.audit_trail.processing_stages.map((stage, index) => (
                                  <div key={index} className="stage-item">
                                    <span className="stage-number">{index + 1}</span>
                                    <span className="stage-name">{stage.replace(/_/g, ' ')}</span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                          
                          <div className="audit-summary">
                            <div><strong>Processing Steps:</strong> {report.audit_trail.total_processing_steps || 0}</div>
                            <div><strong>Decisions Made:</strong> {report.audit_trail.decisions_made?.length || 0}</div>
                            <div><strong>Actions Taken:</strong> {report.audit_trail.actions_taken?.length || 0}</div>
                          </div>
                        </div>
                      )}

                      {/* System Performance */}
                      {report.system_performance && (
                        <div className="system-performance-section">
                          <h4>⚡ System Performance</h4>
                          <div className="performance-grid">
                            <div className="perf-item">
                              <strong>Elasticsearch:</strong> 
                              <span className={`status-indicator ${report.system_performance.elasticsearch_status?.includes('Connected') ? 'connected' : 'issue'}`}>
                                {report.system_performance.elasticsearch_status}
                              </span>
                            </div>
                            <div className="perf-item">
                              <strong>Neo4j:</strong> 
                              <span className={`status-indicator ${report.system_performance.neo4j_status?.includes('Connected') ? 'connected' : 'issue'}`}>
                                {report.system_performance.neo4j_status}
                              </span>
                            </div>
                            <div className="perf-item">
                              <strong>Knowledge Base:</strong> 
                              <span className="status-indicator connected">{report.system_performance.knowledge_base_availability}</span>
                            </div>
                            <div className="perf-item">
                              <strong>Processing Time:</strong> 
                              <span className="processing-time">{report.system_performance.processing_time_ms}ms</span>
                            </div>
                            <div className="perf-item">
                              <strong>Response Time:</strong> 
                              <span className="response-category">{report.system_performance.response_time_category}</span>
                            </div>
                          </div>
                        </div>
                      )}
                      </div>
                    </details>
                    
                    {report.request_parameters && (
                      <div className="test-params">
                        <h4>📝 Request Parameters</h4>
                        <div className="param-grid">
                          <div>Trigger Type: <strong>{report.request_parameters.trigger_type}</strong></div>
                          <div>Query: <strong>{report.request_parameters.query}</strong></div>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="kyc-error">
                    <h3>❌ KYC Analysis Failed</h3>
                    <p><strong>Error:</strong> {report.error}</p>
                    <p><strong>Trigger Type:</strong> {report.request_type}</p>
                    <p><strong>Query:</strong> {report.query}</p>
                  </div>
                )}
              </div>
            ) : (
              <div 
                className="report-text"
                dangerouslySetInnerHTML={{ 
                  __html: `<div>${formatMarkdown(report.result?.report || report.result?.post_content || report.result?.content || report.result?.article_content || report.report || 'No content generated')}</div>` 
                }}
              />
            )}
            
            {/* Show additional LinkedIn agent data */}
            {report.result && (report.agent_type === 'linkedin_short' || report.agent_type === 'linkedin_long') && (
              <div className="linkedin-extras">
                {report.result.hashtags && report.result.hashtags.length > 0 && (
                  <div className="hashtags-section">
                    <h4>Hashtags:</h4>
                    <div className="hashtags">
                      {report.result.hashtags.map((tag, index) => (
                        <span key={index} className="hashtag">{tag}</span>
                      ))}
                    </div>
                  </div>
                )}
                
                {report.result.engagement_score && (
                  <div className="engagement-score">
                    <h4>Engagement Score: {report.result.engagement_score}/10</h4>
                  </div>
                )}
                
                {report.result.target_audience && (
                  <div className="target-audience">
                    <h4>Target Audience:</h4>
                    <ul>
                      {report.result.target_audience.map((audience, index) => (
                        <li key={index}>{audience}</li>
                      ))}
                    </ul>
                  </div>
                )}
                
                {report.result.best_posting_times && (
                  <div className="posting-times">
                    <h4>Best Posting Times:</h4>
                    <div className="times">
                      {report.result.best_posting_times.map((time, index) => (
                        <span key={index} className="time-badge">{time}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {(report.processing_log || report.result?.processing_log) && (
            <div className="processing-log">
              <details>
                <summary className="log-summary">
                  🔍 Processing Log ({(report.processing_log || report.result?.processing_log || []).length} steps)
                </summary>
                <div className="log-content">
                  {(report.processing_log || report.result?.processing_log || []).map((log, index) => (
                    <div key={index} className="log-entry">
                      {log}
                    </div>
                  ))}
                </div>
              </details>
            </div>
          )}
        </div>
      )}

      <style>{`
        .news-agent-wrapper {
          max-width: 1200px;
          margin: 0 auto;
        }
        
        .news-agent-header {
          margin-bottom: 30px;
        }
        
        .agent-config {
          margin-bottom: 25px;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 8px;
          border: 1px solid #e9ecef;
        }
        
        .config-row {
          display: flex;
          gap: 20px;
          flex-wrap: wrap;
        }
        
        .config-group {
          display: flex;
          flex-direction: column;
          gap: 8px;
          min-width: 150px;
        }
        
        .config-group label {
          font-weight: 600;
          color: #495057;
          font-size: 14px;
        }
        
        .agent-select, .days-select, .style-select {
          padding: 10px 12px;
          border: 2px solid #ddd;
          border-radius: 6px;
          font-size: 14px;
          background: white;
          cursor: pointer;
          transition: border-color 0.3s ease;
        }
        
        .agent-select:focus, .days-select:focus, .style-select:focus {
          outline: none;
          border-color: #667eea;
        }
        
        .agent-select:disabled, .days-select:disabled, .style-select:disabled {
          background: #f5f5f5;
          cursor: not-allowed;
        }
        
        .example-prompts {
          margin-top: 20px;
        }
        
        .prompts-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 10px;
        }
        
        .example-prompts h4 {
          margin: 0;
          color: #495057;
          font-size: 16px;
          font-weight: 600;
        }
        
        .refresh-prompts-btn {
          padding: 8px 16px;
          background: #28a745;
          color: white;
          border: none;
          border-radius: 6px;
          font-size: 12px;
          cursor: pointer;
          transition: all 0.3s ease;
          display: flex;
          align-items: center;
          gap: 6px;
          font-weight: 500;
        }
        
        .refresh-prompts-btn:hover:not(:disabled) {
          background: #218838;
          transform: translateY(-1px);
        }
        
        .refresh-prompts-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
        
        .refresh-prompts-btn.loading {
          background: #ffc107;
          color: #212529;
        }
        
        .mini-spinner {
          width: 12px;
          height: 12px;
          border: 2px solid transparent;
          border-top: 2px solid currentColor;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }
        
        .prompt-update-info {
          font-size: 12px;
          color: #6c757d;
          margin-bottom: 15px;
          font-style: italic;
        }
        
        .prompt-count {
          color: #28a745;
          font-weight: 500;
        }
        
        .prompt-buttons {
          display: flex;
          flex-wrap: wrap;
          gap: 12px;
          margin-bottom: 15px;
        }
        
        .prompt-btn {
          padding: 10px 16px;
          background: #e9ecef;
          border: 1px solid #dee2e6;
          border-radius: 8px;
          font-size: 13px;
          cursor: pointer;
          transition: all 0.3s ease;
          color: #495057;
          position: relative;
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 4px;
          min-height: 50px;
        }
        
        .prompt-btn.fallback {
          background: #f8f9fa;
          border-color: #e9ecef;
        }
        
        .prompt-btn.category-trending {
          background: linear-gradient(135deg, #ff6b6b, #feca57);
          color: white;
          border-color: #ff6b6b;
        }
        
        .prompt-btn.category-breaking {
          background: linear-gradient(135deg, #ff3838, #ff6348);
          color: white;
          border-color: #ff3838;
        }
        
        .prompt-btn.category-market_focus {
          background: linear-gradient(135deg, #5f27cd, #a55eea);
          color: white;
          border-color: #5f27cd;
        }
        
        .prompt-btn.category-analysis {
          background: linear-gradient(135deg, #0abde3, #006ba6);
          color: white;
          border-color: #0abde3;
        }
        
        .prompt-btn.category-geopolitical {
          background: linear-gradient(135deg, #fd79a8, #e84393);
          color: white;
          border-color: #fd79a8;
        }
        
        .prompt-btn.category-technology {
          background: linear-gradient(135deg, #00cec9, #55a3ff);
          color: white;
          border-color: #00cec9;
        }
        
        .prompt-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        
        .prompt-btn.fallback:hover:not(:disabled) {
          background: #667eea;
          color: white;
          border-color: #667eea;
        }
        
        .prompt-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
        
        .prompt-text {
          font-weight: 500;
          line-height: 1.2;
        }
        
        .prompt-metadata {
          display: flex;
          gap: 6px;
          font-size: 10px;
          opacity: 0.9;
        }
        
        .category-tag, .channel-tag {
          background: rgba(255,255,255,0.2);
          padding: 2px 6px;
          border-radius: 3px;
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }
        
        .prompt-legend {
          display: flex;
          gap: 15px;
          flex-wrap: wrap;
          margin-top: 10px;
          padding-top: 10px;
          border-top: 1px solid #e9ecef;
        }
        
        .legend-item {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 11px;
          color: #6c757d;
          font-weight: 500;
        }
        
        .legend-color {
          width: 12px;
          height: 12px;
          border-radius: 3px;
          display: inline-block;
        }
        
        .legend-color.category-trending {
          background: linear-gradient(135deg, #ff6b6b, #feca57);
        }
        
        .legend-color.category-breaking {
          background: linear-gradient(135deg, #ff3838, #ff6348);
        }
        
        .legend-color.category-market_focus {
          background: linear-gradient(135deg, #5f27cd, #a55eea);
        }
        
        .legend-color.category-analysis {
          background: linear-gradient(135deg, #0abde3, #006ba6);
        }
        
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        
        .linkedin-extras {
          margin-top: 25px;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 8px;
          border-top: 1px solid #e9ecef;
        }
        
        .hashtags-section, .engagement-score, .target-audience, .posting-times {
          margin-bottom: 20px;
        }
        
        .hashtags {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-top: 10px;
        }
        
        .hashtag {
          background: #667eea;
          color: white;
          padding: 4px 12px;
          border-radius: 12px;
          font-size: 12px;
          font-weight: 500;
        }
        
        .times {
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          margin-top: 10px;
        }
        
        .time-badge {
          background: #28a745;
          color: white;
          padding: 6px 12px;
          border-radius: 6px;
          font-size: 12px;
          font-weight: 500;
        }
        
        .target-audience ul {
          margin: 10px 0;
          padding-left: 20px;
        }
        
        .target-audience li {
          margin-bottom: 5px;
          color: #495057;
        }
        
        .engagement-score h4 {
          color: #28a745;
          margin-bottom: 5px;
        }
        
        .news-agent-header h2 {
          margin-bottom: 10px;
          color: #333;
          font-size: 24px;
        }
        
        .news-agent-header p {
          color: #666;
          margin-bottom: 20px;
          font-size: 16px;
        }
        
        .news-input-container {
          display: flex;
          gap: 12px;
          margin-bottom: 30px;
          align-items: stretch;
        }
        
        .inline-option-group {
          display: flex;
          flex-direction: column;
          gap: 4px;
          min-width: 120px;
        }
        
        .inline-option-group label {
          font-size: 12px;
          font-weight: 500;
          color: #666;
          text-align: center;
        }
        
        .inline-option-select {
          padding: 8px 12px;
          border: 2px solid #ddd;
          border-radius: 6px;
          font-size: 14px;
          background: white;
          cursor: pointer;
          transition: border-color 0.3s ease;
        }
        
        .inline-option-select:focus {
          outline: none;
          border-color: #667eea;
        }
        
        .inline-option-select:disabled {
          background-color: #f5f5f5;
          cursor: not-allowed;
        }
        
        .news-input {
          flex: 1;
          padding: 14px 16px;
          font-size: 16px;
          border: 2px solid #ddd;
          border-radius: 8px;
          outline: none;
          transition: border-color 0.3s ease;
        }
        
        .news-input:focus {
          border-color: #667eea;
        }
        
        .news-input:disabled {
          background-color: #f5f5f5;
          cursor: not-allowed;
        }
        
        .news-generate-btn {
          padding: 14px 24px;
          font-size: 16px;
          font-weight: bold;
          border: none;
          border-radius: 8px;
          background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
          color: white;
          cursor: pointer;
          transition: all 0.3s ease;
          white-space: nowrap;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .news-generate-btn:hover:not(.disabled) {
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(40, 167, 69, 0.4);
        }
        
        .news-generate-btn.disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
        
        .inline-spinner {
          display: inline-block;
          margin: 0;
        }
        
        .report-container {
          margin-top: 30px;
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          background: white;
          box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .report-header {
          background: #ffffff;
          border-bottom: 2px solid #667eea;
          padding: 20px;
          border-radius: 8px 8px 0 0;
        }
        
        .report-header h3 {
          margin: 0 0 15px 0;
          color: #333;
          font-size: 20px;
          font-weight: 600;
        }
        
        .report-stats {
          display: flex;
          gap: 25px;
          flex-wrap: wrap;
        }
        
        .stat-item {
          background: #f8f9fa;
          padding: 8px 12px;
          border-radius: 6px;
          font-size: 14px;
          color: #495057;
          border: 1px solid #e9ecef;
          font-weight: 500;
        }
        
        .report-content {
          padding: 25px;
          max-height: 800px;
          overflow-y: auto;
          background: white;
        }
        
        .report-text {
          line-height: 1.7;
          font-size: 15px;
          color: #333;
        }
        
        .processing-log {
          margin: 20px;
          margin-top: 0;
          padding-top: 20px;
          border-top: 1px solid #e9ecef;
        }
        
        .log-summary {
          cursor: pointer;
          font-weight: 600;
          margin-bottom: 15px;
          color: #495057;
          font-size: 14px;
        }
        
        .log-summary:hover {
          color: #667eea;
        }
        
        .log-content {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 6px;
          padding: 15px;
          font-size: 13px;
          font-family: 'Courier New', monospace;
          color: #495057;
        }
        
        .log-entry {
          margin-bottom: 6px;
          padding: 2px 0;
        }
        
        .log-entry:last-child {
          margin-bottom: 0;
        }
        
        .report-link {
          color: #2196F3;
          text-decoration: none;
          font-weight: 500;
        }
        
        .report-link:hover {
          text-decoration: underline;
        }
        
        .report-content h1 {
          color: #333;
          border-bottom: 2px solid #667eea;
          padding-bottom: 10px;
          margin-bottom: 20px;
        }
        
        .report-content h2 {
          color: #444;
          margin-top: 25px;
          margin-bottom: 15px;
          padding-left: 10px;
          border-left: 4px solid #667eea;
        }
        
        .report-content h3 {
          color: #555;
          margin-top: 20px;
          margin-bottom: 10px;
        }
        
        .report-content p {
          margin-bottom: 15px;
        }
        
        .report-content strong {
          color: #333;
        }
        
        /* KYC-specific styles */
        .kyc-report {
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }
        
        .kyc-summary {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 8px;
          padding: 20px;
          margin-bottom: 20px;
        }
        
        .kyc-stat {
          margin-bottom: 12px;
          display: flex;
          align-items: center;
          gap: 10px;
        }
        
        .status-badge, .risk-badge {
          padding: 4px 8px;
          border-radius: 4px;
          font-size: 12px;
          font-weight: 600;
          text-transform: uppercase;
        }
        
        .status-badge.completed { background: #d4edda; color: #155724; }
        .status-badge.in_progress { background: #d1ecf1; color: #0c5460; }
        .status-badge.pending_hitl { background: #fff3cd; color: #856404; }
        
        .risk-badge.low { background: #d4edda; color: #155724; }
        .risk-badge.medium { background: #fff3cd; color: #856404; }
        .risk-badge.high { background: #f8d7da; color: #721c24; }
        .risk-badge.critical { background: #f5c6cb; color: #721c24; }
        
        .todo-section {
          background: #e3f2fd;
          border-left: 4px solid #2196f3;
          padding: 15px;
          margin: 15px 0;
          border-radius: 4px;
        }
        
        .todo-stats {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 10px;
          margin-top: 10px;
        }
        
        .hitl-alert {
          background: #fff3cd;
          border: 1px solid #ffeaa7;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
          border-left: 4px solid #fdcb6e;
        }
        
        .block-alert {
          background: #f8d7da;
          border: 1px solid #f5c6cb;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
          border-left: 4px solid #dc3545;
        }
        
        .decisions-section {
          background: #f1f3f4;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
        }

        .decision-summary {
          display: flex;
          gap: 20px;
          flex-wrap: wrap;
        }

        .decision-item {
          background: white;
          padding: 8px 12px;
          border-radius: 4px;
          border: 1px solid #ddd;
          font-size: 14px;
        }

        /* Debug Section Styles */
        .debug-section {
          background: #f8f9fa;
          border: 2px solid #e9ecef;
          border-radius: 8px;
          margin: 20px 0;
        }
        
        .debug-summary {
          padding: 15px 20px;
          cursor: pointer;
          font-weight: 600;
          color: #495057;
          background: #f8f9fa;
          border-radius: 8px;
          user-select: none;
          transition: background-color 0.3s ease;
        }
        
        .debug-summary:hover {
          background: #e9ecef;
        }
        
        .debug-content {
          padding: 0 20px 20px 20px;
        }
        
        /* Search Details Section Styles */
        .search-details-section {
          background: #f8f9fa;
          border: 2px solid #e9ecef;
          border-radius: 8px;
          margin: 20px 0;
        }
        
        .search-summary {
          padding: 15px 20px;
          cursor: pointer;
          font-weight: 600;
          color: #495057;
          background: #f8f9fa;
          border-radius: 8px;
          user-select: none;
          transition: background-color 0.3s ease;
        }
        
        .search-summary:hover {
          background: #e9ecef;
        }
        
        .search-details-content {
          padding: 0 20px 20px 20px;
        }
        
        .es-matches-section, .graph-matches-section {
          margin: 20px 0;
          padding: 15px;
          background: white;
          border-radius: 6px;
          border: 1px solid #dee2e6;
        }
        
        .es-matches-section h4, .graph-matches-section h4 {
          color: #495057;
          margin-bottom: 10px;
        }
        
        .match-description {
          color: #6c757d;
          font-size: 14px;
          margin-bottom: 15px;
        }
        
        .document-list {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }
        
        .document-item {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 4px;
          padding: 12px;
        }
        
        .graph-item {
          background: #f0f8f0;
          border-color: #d4edda;
        }
        
        .document-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
        }
        
        .doc-title {
          font-weight: 600;
          color: #495057;
          flex: 1;
          margin-right: 10px;
        }
        
        .doc-score {
          background: #007bff;
          color: white;
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 12px;
          font-weight: 500;
        }
        
        .graph-item .doc-score {
          background: #28a745;
        }
        
        .document-meta {
          display: flex;
          gap: 15px;
          font-size: 13px;
          color: #6c757d;
          margin-bottom: 5px;
        }
        
        .doc-type, .doc-source, .doc-category {
          background: #e9ecef;
          padding: 2px 6px;
          border-radius: 4px;
          font-weight: 500;
        }
        
        .match-reason {
          margin-top: 8px;
          padding: 8px;
          background: #fff;
          border-radius: 4px;
          font-style: italic;
          color: #6c757d;
        }
        
        .no-details {
          text-align: center;
          color: #6c757d;
          padding: 20px;
          font-style: italic;
        }

        .debug-section h3 {
          color: #495057;
          border-bottom: 2px solid #dee2e6;
          padding-bottom: 10px;
          margin-bottom: 20px;
        }

        .debug-section h4 {
          color: #6c757d;
          margin-top: 20px;
          margin-bottom: 15px;
        }

        .debug-section h5 {
          color: #6c757d;
          margin-top: 15px;
          margin-bottom: 10px;
          font-size: 16px;
        }
        
        .reasoning-section ul {
          background: white;
          border-radius: 4px;
          padding: 15px;
          margin: 10px 0;
        }
        
        .reasoning-section li {
          margin-bottom: 8px;
          padding: 5px 0;
          border-bottom: 1px solid #eee;
        }
        
        .reasoning-section li:last-child {
          border-bottom: none;
        }
        
        .test-params {
          background: #e8f5e8;
          border: 1px solid #c3e6c3;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
        }
        
        .param-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 10px;
          margin-top: 10px;
        }
        
        .param-grid div {
          background: white;
          padding: 8px 12px;
          border-radius: 4px;
          border: 1px solid #ddd;
        }
        
        .kyc-error {
          background: #f8d7da;
          border: 1px solid #f5c6cb;
          border-radius: 6px;
          padding: 20px;
          color: #721c24;
        }
        
        /* Enhanced reasoning chain styles */
        .reasoning-container {
          max-height: 400px;
          overflow-y: auto;
          background: white;
          border: 1px solid #e9ecef;
          border-radius: 6px;
          padding: 15px;
          margin: 10px 0;
        }
        
        .reasoning-step {
          display: flex;
          align-items: flex-start;
          gap: 12px;
          padding: 8px 0;
          border-bottom: 1px solid #f8f9fa;
        }
        
        .reasoning-step:last-child {
          border-bottom: none;
        }
        
        .step-number {
          background: #667eea;
          color: white;
          border-radius: 50%;
          width: 24px;
          height: 24px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: 600;
          flex-shrink: 0;
        }
        
        .step-content {
          flex: 1;
          line-height: 1.4;
          font-size: 14px;
          color: #495057;
        }
        
        /* Compliance Response Section */
        .compliance-response-section {
          background: #e8f5e8;
          border: 1px solid #c3e6c3;
          border-radius: 8px;
          padding: 20px;
          margin: 20px 0;
        }
        
        .compliance-content {
          display: flex;
          flex-direction: column;
          gap: 20px;
        }
        
        .primary-answer {
          background: white;
          border-radius: 6px;
          padding: 15px;
          border-left: 4px solid #28a745;
        }
        
        .answer-content {
          margin-top: 10px;
          line-height: 1.6;
          color: #333;
        }
        
        .compliance-metadata {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        
        .metadata-item {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        
        .confidence-score {
          background: #28a745;
          color: white;
          padding: 4px 8px;
          border-radius: 4px;
          font-weight: 600;
          font-size: 12px;
        }
        
        .thresholds-section {
          background: white;
          border-radius: 6px;
          padding: 15px;
          margin-top: 10px;
        }
        
        .thresholds-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 10px;
          margin-top: 10px;
        }
        
        .threshold-item {
          background: #f8f9fa;
          padding: 8px 12px;
          border-radius: 4px;
          border: 1px solid #e9ecef;
        }
        
        /* Search Results Section */
        .search-results-section {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 8px;
          padding: 20px;
          margin: 20px 0;
        }
        
        .search-summary {
          background: white;
          border-radius: 6px;
          padding: 15px;
          margin-bottom: 20px;
          border-left: 4px solid #667eea;
        }
        
        .summary-stats {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 15px;
          margin-top: 15px;
        }
        
        .summary-stat {
          display: flex;
          align-items: center;
          gap: 8px;
          background: #f8f9fa;
          padding: 10px 15px;
          border-radius: 6px;
          border: 1px solid #e9ecef;
        }
        
        .stat-icon {
          font-size: 18px;
        }
        
        .stat-label {
          font-size: 14px;
          color: #495057;
        }
        
        .stat-value {
          font-weight: 600;
          color: #333;
          margin-left: auto;
          background: #667eea;
          color: white;
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 12px;
        }
        
        .search-coverage {
          margin-top: 15px;
          padding: 10px;
          background: #e3f2fd;
          border-radius: 4px;
          font-size: 14px;
        }
        
        .search-metadata {
          display: flex;
          gap: 20px;
          flex-wrap: wrap;
          margin-bottom: 15px;
          font-size: 14px;
          color: #495057;
        }
        
        .elasticsearch-results, .neo4j-results {
          background: white;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
          border-left: 4px solid #0abde3;
        }
        
        .neo4j-results {
          border-left-color: #5f27cd;
        }
        
        .elasticsearch-documents, .graph-relationships {
          display: flex;
          flex-direction: column;
          gap: 12px;
          margin-top: 15px;
        }
        
        .search-document, .graph-relationship {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 6px;
          padding: 15px;
          transition: box-shadow 0.3s ease;
        }
        
        .search-document:hover, .graph-relationship:hover {
          box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .doc-header, .relationship-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          margin-bottom: 10px;
        }
        
        .doc-header h5, .relationship-header h5 {
          margin: 0;
          color: #333;
          font-size: 16px;
        }
        
        .doc-metadata {
          display: flex;
          gap: 10px;
          align-items: center;
        }
        
        .doc-type {
          background: #0abde3;
          color: white;
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 600;
          text-transform: uppercase;
        }
        
        .relevance-score, .relationship-strength {
          background: #28a745;
          color: white;
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 600;
        }
        
        .doc-source, .doc-category {
          font-size: 13px;
          color: #6c757d;
          margin: 5px 0;
        }
        
        .elements-list {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-top: 8px;
        }
        
        .element-tag {
          background: #5f27cd;
          color: white;
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 500;
        }
        
        .no-results {
          color: #6c757d;
          font-style: italic;
          text-align: center;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 4px;
          margin-top: 10px;
        }
        
        /* Audit Trail Section */
        .audit-trail-section {
          background: #fff3e0;
          border: 1px solid #ffcc02;
          border-radius: 8px;
          padding: 20px;
          margin: 20px 0;
        }
        
        .query-details, .processing-stages {
          background: white;
          border-radius: 6px;
          padding: 15px;
          margin: 15px 0;
          border-left: 4px solid #ff9800;
        }
        
        .query-info {
          display: flex;
          flex-direction: column;
          gap: 8px;
          margin-top: 10px;
        }
        
        .stages-list {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
          gap: 10px;
          margin-top: 15px;
        }
        
        .stage-item {
          display: flex;
          align-items: center;
          gap: 10px;
          background: #f8f9fa;
          padding: 10px;
          border-radius: 6px;
          border: 1px solid #e9ecef;
        }
        
        .stage-number {
          background: #ff9800;
          color: white;
          border-radius: 50%;
          width: 24px;
          height: 24px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: 600;
          flex-shrink: 0;
        }
        
        .stage-name {
          font-size: 14px;
          font-weight: 500;
          text-transform: capitalize;
        }
        
        .audit-summary {
          background: white;
          border-radius: 6px;
          padding: 15px;
          margin-top: 15px;
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 15px;
        }
        
        /* System Performance Section */
        .system-performance-section {
          background: #e8f5e8;
          border: 1px solid #4caf50;
          border-radius: 8px;
          padding: 20px;
          margin: 20px 0;
        }
        
        .performance-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 15px;
          margin-top: 15px;
        }
        
        .perf-item {
          background: white;
          border-radius: 6px;
          padding: 15px;
          border: 1px solid #c8e6c9;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }
        
        .status-indicator {
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 600;
        }
        
        .status-indicator.connected {
          background: #4caf50;
          color: white;
        }
        
        .status-indicator.issue {
          background: #ff9800;
          color: white;
        }
        
        .processing-time {
          background: #2196f3;
          color: white;
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 600;
        }
        
        .response-category {
          background: #4caf50;
          color: white;
          padding: 4px 8px;
          border-radius: 12px;
          font-size: 11px;
          font-weight: 600;
        }
        
        /* Enhanced Search Results Styling */
        .section-header-enhanced {
          background: #f8f9fa;
          border-radius: 8px;
          padding: 16px;
          margin-bottom: 16px;
          border-left: 4px solid #0066cc;
        }
        
        .section-title {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 8px;
        }
        
        .search-type-badge {
          padding: 4px 10px;
          border-radius: 12px;
          font-size: 10px;
          font-weight: bold;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }
        
        .search-type-badge.direct-match {
          background: #1976d2;
          color: white;
        }
        
        .search-type-badge.graph-relationship {
          background: #8e24aa;
          color: white;
        }
        
        .section-description {
          font-size: 13px;
          color: #555;
          line-height: 1.4;
        }
        
        .search-tip {
          margin-top: 8px;
          padding: 8px 12px;
          background: #fff3cd;
          border: 1px solid #ffc107;
          border-radius: 6px;
          font-size: 12px;
        }
        
        .search-tip code {
          background: #e9ecef;
          padding: 2px 6px;
          border-radius: 3px;
          font-family: 'Courier New', monospace;
        }
        
        .tip-icon {
          margin-right: 6px;
        }
        
        .doc-title-row, .relationship-title-row {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
        }
        
        .doc-icon, .relationship-icon {
          font-size: 16px;
        }
        
        .match-type-indicator {
          padding: 2px 6px;
          border-radius: 8px;
          font-size: 9px;
          font-weight: bold;
          text-transform: uppercase;
          letter-spacing: 0.3px;
          margin-left: auto;
        }
        
        .match-type-indicator.direct {
          background: #e3f2fd;
          color: #1976d2;
          border: 1px solid #1976d2;
        }
        
        .match-type-indicator.relational {
          background: #f3e5f5;
          color: #8e24aa;
          border: 1px solid #8e24aa;
        }
        
        .direct-document {
          border-left: 4px solid #1976d2;
          background: #f8fbff;
        }
        
        .relational-document {
          border-left: 4px solid #8e24aa;
          background: #faf8ff;
        }
        
        .relevance-score.high {
          background: #388e3c;
        }
        
        .relationship-strength.strong {
          background: #7b1fa2;
        }
        
        .element-tag.graph-tag {
          background: linear-gradient(135deg, #8e24aa, #ab47bc);
        }
        
        .elements-header {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-bottom: 8px;
        }
        
        .elements-icon {
          font-size: 14px;
        }

        /* Search Summary Box Styles */
        .search-summary-box {
          background: linear-gradient(135deg, #f8f9fa, #e9ecef);
          border: 2px solid #dee2e6;
          border-radius: 8px;
          margin: 20px 0;
          overflow: hidden;
        }

        .search-summary-header {
          padding: 15px 20px;
          cursor: pointer;
          font-weight: 600;
          color: #495057;
          background: linear-gradient(135deg, #ffffff, #f8f9fa);
          user-select: none;
          transition: all 0.3s ease;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .search-summary-header:hover {
          background: linear-gradient(135deg, #f8f9fa, #e9ecef);
        }

        .total-count {
          background: #007bff;
          color: white;
          padding: 4px 12px;
          border-radius: 16px;
          font-size: 14px;
          font-weight: 500;
        }

        .search-summary-content {
          padding: 20px;
          background: white;
        }

        .search-stats-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 15px;
          margin-bottom: 25px;
        }

        .stat-box {
          text-align: center;
          padding: 15px;
          border-radius: 8px;
          border: 2px solid;
        }

        .es-stat {
          background: #e3f2fd;
          border-color: #2196f3;
          color: #1565c0;
        }

        .neo-stat {
          background: #f3e5f5;
          border-color: #9c27b0;
          color: #7b1fa2;
        }

        .dup-stat {
          background: #fff3e0;
          border-color: #ff9800;
          color: #e65100;
        }

        .stat-number {
          font-size: 24px;
          font-weight: bold;
          margin-bottom: 5px;
        }

        .stat-label {
          font-size: 12px;
          font-weight: 600;
          text-transform: uppercase;
        }

        .results-section {
          margin: 20px 0;
        }

        .results-section h4 {
          color: #495057;
          margin-bottom: 10px;
          padding-bottom: 5px;
          border-bottom: 2px solid #dee2e6;
        }

        .section-description {
          color: #6c757d;
          font-size: 14px;
          margin-bottom: 15px;
        }

        .results-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .result-item {
          background: #f8f9fa;
          border: 1px solid #dee2e6;
          border-radius: 4px;
          padding: 10px;
          transition: all 0.2s ease;
        }

        .result-item:hover {
          background: #e9ecef;
          border-color: #adb5bd;
        }

        .es-result {
          border-left: 4px solid #2196f3;
        }

        .graph-result {
          border-left: 4px solid #9c27b0;
        }

        .duplicate-result {
          border-left: 4px solid #ff9800;
          background: #fff8f0;
        }

        .result-title {
          font-weight: 600;
          color: #495057;
          margin-bottom: 5px;
        }

        .result-meta {
          display: flex;
          gap: 15px;
          flex-wrap: wrap;
          font-size: 12px;
          color: #6c757d;
        }

        .result-id, .result-score, .result-method, .result-strength, .result-reason {
          background: #dee2e6;
          padding: 2px 6px;
          border-radius: 3px;
          font-weight: 500;
        }

        .result-score {
          background: #2196f3;
          color: white;
        }

        .result-strength {
          background: #9c27b0;
          color: white;
        }

        .more-results {
          text-align: center;
          color: #6c757d;
          font-style: italic;
          padding: 8px;
        }

        /* New Customer Button Styles */
        .new-customer-btn {
          background: linear-gradient(135deg, #28a745, #20c997);
          color: white;
          border: none;
          padding: 14px 28px;
          border-radius: 8px;
          font-size: 16px;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
          display: flex;
          align-items: center;
          gap: 8px;
          box-shadow: 0 2px 8px rgba(40, 167, 69, 0.3);
        }

        .new-customer-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 16px rgba(40, 167, 69, 0.4);
        }

        .new-customer-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        /* Customer Success Banner */
        .customer-success-banner {
          background: linear-gradient(135deg, #d4edda, #c3e6cb);
          border: 2px solid #28a745;
          border-radius: 8px;
          padding: 16px;
          margin-top: 12px;
          position: relative;
          display: flex;
          flex-direction: column;
          gap: 8px;
          animation: slideDown 0.3s ease-out;
        }

        .success-header {
          font-size: 16px;
          font-weight: 600;
          color: #155724;
        }

        .success-details {
          font-size: 14px;
          color: #155724;
          line-height: 1.4;
        }

        .close-success {
          position: absolute;
          top: 8px;
          right: 12px;
          background: #28a745;
          color: white;
          border: none;
          border-radius: 50%;
          width: 24px;
          height: 24px;
          cursor: pointer;
          font-size: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.3s ease;
        }

        .close-success:hover {
          background: #218838;
          transform: scale(1.1);
        }

        @keyframes slideDown {
          from {
            opacity: 0;
            transform: translateY(-20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        /* New Clean Layout Styles */
        
        /* Row 1: Agent Selection Buttons */
        .agent-selection-row {
          margin-bottom: 20px;
        }
        
        .agent-buttons {
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
        }
        
        .agent-btn {
          padding: 12px 20px;
          border: 2px solid #e9ecef;
          background: white;
          border-radius: 8px;
          cursor: pointer;
          transition: all 0.2s ease;
          font-weight: 500;
          white-space: nowrap;
        }
        
        .agent-btn:hover {
          border-color: #667eea;
          background: #f8f9ff;
        }
        
        .agent-btn.active {
          border-color: #667eea;
          background: #667eea;
          color: white;
        }
        
        .agent-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
        
        /* Row 2: Agent Options */
        .agent-options-row {
          margin-bottom: 20px;
        }
        
        .options-container {
          display: flex;
          gap: 20px;
          align-items: center;
          flex-wrap: wrap;
        }
        
        .option-group {
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .option-group label {
          font-weight: 500;
          color: #495057;
          white-space: nowrap;
        }
        
        .option-select {
          padding: 8px 12px;
          border: 1px solid #ced4da;
          border-radius: 4px;
          background: white;
          min-width: 120px;
        }
        
        .create-customer-btn {
          padding: 8px 16px;
          background: #28a745;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-weight: 500;
        }
        
        .create-customer-btn:hover {
          background: #218838;
        }
        
        /* Row 3: Prompts Row */
        .prompts-row {
          margin-bottom: 20px;
        }
        
        .refresh-section {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 15px;
        }
        
        .prompt-update-info {
          font-size: 12px;
          color: #666;
        }
        
        .example-prompts-carousel {
          border: 1px solid #e9ecef;
          border-radius: 8px;
          padding: 15px;
          background: #f8f9fa;
        }
        
        .example-prompts-carousel .prompts-header {
          margin-bottom: 10px;
        }
        
        .prompts-container {
          display: flex;
          gap: 10px;
          overflow-x: auto;
          padding-bottom: 10px;
          scrollbar-width: thin;
        }
        
        .prompts-container::-webkit-scrollbar {
          height: 6px;
        }
        
        .prompts-container::-webkit-scrollbar-track {
          background: #f1f1f1;
          border-radius: 3px;
        }
        
        .prompts-container::-webkit-scrollbar-thumb {
          background: #c1c1c1;
          border-radius: 3px;
        }
        
        .prompt-btn {
          flex-shrink: 0;
          min-width: 200px;
          max-width: 280px;
        }

        /* Inline Prompts Layout */
        .example-prompts-section {
          margin-bottom: 25px;
          padding: 15px;
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 8px;
        }

        .prompts-header-inline {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 10px;
          flex-wrap: wrap;
        }

        .prompts-header-inline h4 {
          margin: 0;
          color: #495057;
          font-size: 16px;
          font-weight: 600;
        }

        .prompt-legend-inline {
          display: flex;
          gap: 15px;
          flex-wrap: wrap;
        }

        .prompts-title-section {
          display: flex;
          align-items: center;
          gap: 10px;
        }

        .refresh-icon-btn {
          padding: 4px 6px;
          background: #28a745;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 14px;
          min-width: 26px;
          height: 26px;
        }

        .refresh-icon-btn:hover:not(:disabled) {
          background: #218838;
          transform: scale(1.1);
        }

        .refresh-icon-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .refresh-icon-btn.loading {
          background: #ffc107;
          color: #212529;
        }

        .prompts-container-inline {
          display: flex;
          gap: 8px;
          overflow-x: auto;
          padding-bottom: 10px;
          scrollbar-width: thin;
        }

        .prompts-container-inline::-webkit-scrollbar {
          height: 6px;
        }

        .prompts-container-inline::-webkit-scrollbar-track {
          background: #f1f1f1;
          border-radius: 3px;
        }

        .prompts-container-inline::-webkit-scrollbar-thumb {
          background: #c1c1c1;
          border-radius: 3px;
        }

        .prompt-btn-inline {
          padding: 6px 12px;
          border: 1px solid #ced4da;
          background: white;
          border-radius: 4px;
          cursor: pointer;
          transition: all 0.2s ease;
          font-size: 13px;
          white-space: nowrap;
          display: flex;
          align-items: center;
          gap: 6px;
          flex-shrink: 0;
        }

        .prompt-btn-inline:hover:not(:disabled) {
          border-color: #667eea;
          background: #f8f9ff;
        }

        .prompt-btn-inline:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .prompt-btn-inline .category-tag {
          font-size: 10px;
          padding: 2px 6px;
          border-radius: 3px;
          background: #e9ecef;
          color: #495057;
          font-weight: 500;
        }

        .prompt-btn-inline.category-trending .category-tag {
          background: #d4edda;
          color: #155724;
        }

        .prompt-btn-inline.category-breaking .category-tag {
          background: #f8d7da;
          color: #721c24;
        }

        .prompt-btn-inline.category-market_focus .category-tag {
          background: #d1ecf1;
          color: #0c5460;
        }

        .prompt-btn-inline.category-analysis .category-tag {
          background: #e2e3e5;
          color: #383d41;
        }

        /* Add spacing between prompts and input */
        .news-input-container {
          margin-top: 20px;
        }

        /* KYC Onboarding Form Styles */
        .kyc-onboarding-section {
          margin-bottom: 25px;
          padding: 20px;
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 8px;
        }

        .onboarding-header {
          margin-bottom: 20px;
          text-align: center;
        }

        .onboarding-header h4 {
          margin: 0 0 5px 0;
          color: #495057;
          font-size: 18px;
          font-weight: 600;
        }

        .onboarding-header p {
          margin: 0;
          color: #6c757d;
          font-size: 14px;
        }

        .onboarding-form {
          max-width: 600px;
          margin: 0 auto;
        }

        .form-row {
          display: flex;
          gap: 15px;
          margin-bottom: 15px;
        }

        .form-group {
          flex: 1;
        }

        .form-group label {
          display: block;
          margin-bottom: 5px;
          font-weight: 500;
          color: #495057;
          font-size: 14px;
        }

        .form-group input,
        .form-group select {
          width: 100%;
          padding: 8px 12px;
          border: 1px solid #ced4da;
          border-radius: 4px;
          font-size: 14px;
          background: white;
          box-sizing: border-box;
        }

        .form-group input:focus,
        .form-group select:focus {
          outline: none;
          border-color: #667eea;
          box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1);
        }

        .form-actions {
          text-align: center;
          margin-top: 20px;
        }

        .create-customer-btn-primary {
          padding: 12px 24px;
          background: #667eea;
          color: white;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-size: 16px;
          font-weight: 500;
          transition: all 0.2s ease;
        }

        .create-customer-btn-primary:hover:not(:disabled) {
          background: #5a6fd8;
          transform: translateY(-1px);
        }

        .create-customer-btn-primary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        /* Generation Controls */
        .generation-controls {
          display: flex;
          align-items: center;
          gap: 15px;
          margin-top: 10px;
          padding: 10px;
          background: #e3f2fd;
          border-radius: 6px;
          border: 1px solid #bbdefb;
        }

        .generate-data-btn {
          padding: 8px 16px;
          background: #2196f3;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
          font-weight: 500;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 6px;
          min-width: 160px;
          min-height: 38px;
          justify-content: center;
        }

        .generate-data-btn:hover:not(:disabled) {
          background: #1976d2;
          transform: translateY(-1px);
        }

        .generate-data-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .generate-data-btn.loading {
          background: #ff9800;
        }

        .generation-info {
          font-size: 13px;
          color: #1565c0;
          font-style: italic;
        }
        
        /* Paginated Form Styles */
        .paginated-form {
          max-width: none;
          margin: 0;
        }
        
        .form-progress {
          margin-bottom: 20px;
          text-align: center;
        }
        
        .progress-bar {
          width: 100%;
          height: 8px;
          background: #f0f0f0;
          border-radius: 4px;
          overflow: hidden;
          margin-bottom: 10px;
        }
        
        .progress-fill {
          height: 100%;
          background: linear-gradient(90deg, #2196f3, #4caf50);
          transition: width 0.3s ease;
        }
        
        .progress-text {
          font-size: 14px;
          color: #666;
          font-weight: 500;
        }
        
        .form-fields {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
          gap: 20px;
          margin-bottom: 20px;
        }
        
        .form-navigation {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 20px 0;
          border-top: 1px solid #e9ecef;
        }
        
        .nav-btn {
          padding: 10px 20px;
          border: none;
          border-radius: 6px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .nav-btn.prev {
          background: #f8f9fa;
          color: #495057;
          border: 1px solid #dee2e6;
        }
        
        .nav-btn.next {
          background: #667eea;
          color: white;
        }
        
        .nav-btn:hover:not(:disabled) {
          transform: translateY(-1px);
        }
        
        .nav-btn.prev:hover:not(:disabled) {
          background: #e9ecef;
        }
        
        .nav-btn.next:hover:not(:disabled) {
          background: #5a6fd8;
        }
        
        .nav-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
          transform: none;
        }
        
        .page-indicator {
          font-size: 16px;
          font-weight: 600;
          color: #495057;
          background: #f8f9fa;
          padding: 8px 16px;
          border-radius: 20px;
          border: 1px solid #dee2e6;
        }

        /* Content Type Buttons (News and Content) */
        .content-type-section {
          margin-bottom: 20px;
        }
        
        .content-type-label {
          display: block;
          margin-bottom: 12px;
          font-weight: 600;
          color: #495057;
          font-size: 16px;
        }
        
        .content-buttons-grid {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 12px;
          width: 100%;
        }
        
        @media (max-width: 768px) {
          .content-buttons-grid {
            grid-template-columns: repeat(2, 1fr);
          }
        }
        
        @media (max-width: 480px) {
          .content-buttons-grid {
            grid-template-columns: 1fr;
          }
        }
        
        .content-btn {
          padding: 12px 16px;
          background: #f8f9fa;
          color: #495057;
          border: 2px solid #e9ecef;
          border-radius: 8px;
          cursor: pointer;
          font-size: 13px;
          font-weight: 500;
          text-align: center;
          transition: all 0.2s ease;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        
        .content-btn:hover:not(:disabled) {
          background: #e9ecef;
          border-color: #667eea;
          transform: translateY(-1px);
          box-shadow: 0 2px 4px rgba(102, 126, 234, 0.2);
        }
        
        .content-btn.active {
          background: #667eea;
          color: white;
          border-color: #5a6fd8;
          box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
        }
        
        .content-btn.active:hover {
          background: #5a6fd8;
          border-color: #4c63d2;
        }
        
        .content-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        /* KYC Trigger Type Buttons */
        .trigger-type-section {
          margin-bottom: 20px;
        }
        
        .trigger-type-label {
          display: block;
          margin-bottom: 12px;
          font-weight: 600;
          color: #495057;
          font-size: 16px;
        }
        
        .trigger-buttons-grid {
          display: grid;
          grid-template-columns: repeat(5, 1fr);
          gap: 12px;
          width: 100%;
        }
        
        @media (max-width: 768px) {
          .trigger-buttons-grid {
            grid-template-columns: repeat(2, 1fr);
          }
        }
        
        @media (max-width: 480px) {
          .trigger-buttons-grid {
            grid-template-columns: 1fr;
          }
        }
        
        .trigger-btn {
          padding: 12px 16px;
          background: #f8f9fa;
          color: #495057;
          border: 2px solid #e9ecef;
          border-radius: 8px;
          cursor: pointer;
          font-size: 13px;
          font-weight: 500;
          text-align: center;
          transition: all 0.2s ease;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        
        .trigger-btn:hover:not(:disabled) {
          background: #e9ecef;
          border-color: #667eea;
          transform: translateY(-1px);
          box-shadow: 0 2px 4px rgba(102, 126, 234, 0.2);
        }
        
        .trigger-btn.active {
          background: #667eea;
          color: white;
          border-color: #5a6fd8;
          box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
        }
        
        .trigger-btn.active:hover {
          background: #5a6fd8;
          border-color: #4c63d2;
        }
        
        .trigger-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        /* Comprehensive Form */
        .comprehensive-form {
          max-width: none;
          margin: 0;
        }

        .form-section {
          margin-bottom: 25px;
          padding: 15px;
          background: white;
          border: 1px solid #e0e0e0;
          border-radius: 6px;
        }

        .form-section h5 {
          margin: 0 0 15px 0;
          color: #333;
          font-size: 16px;
          font-weight: 600;
          padding-bottom: 8px;
          border-bottom: 2px solid #f0f0f0;
        }

        .form-row {
          display: flex;
          gap: 15px;
          margin-bottom: 15px;
        }

        .form-row:last-child {
          margin-bottom: 0;
        }

        .form-group {
          flex: 1;
          min-width: 200px;
        }

        .form-group label {
          display: block;
          margin-bottom: 5px;
          font-weight: 500;
          color: #495057;
          font-size: 14px;
        }

        .form-group input,
        .form-group select {
          width: 100%;
          padding: 8px 12px;
          border: 1px solid #ced4da;
          border-radius: 4px;
          font-size: 14px;
          background: white;
          box-sizing: border-box;
          transition: border-color 0.2s ease;
        }

        .form-group input:focus,
        .form-group select:focus {
          outline: none;
          border-color: #667eea;
          box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1);
        }

        .form-actions {
          text-align: center;
          margin-top: 25px;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 6px;
          display: flex;
          gap: 15px;
          justify-content: center;
        }

        .modal-btn-secondary {
          padding: 12px 24px;
          background: #6c757d;
          color: white;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-size: 16px;
          font-weight: 500;
          transition: all 0.2s ease;
        }

        .modal-btn-secondary:hover:not(:disabled) {
          background: #5a6268;
          transform: translateY(-1px);
        }

        .modal-btn-secondary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
      `}</style>

      {/* Workflow Results Section - Above Logs */}
      {workflowResults.length > 0 && (
        <div className="workflow-results" style={{marginTop: '20px', marginBottom: '20px'}}>
          <div className="results-header" style={{
            padding: '12px',
            backgroundColor: '#e8f4f8',
            border: '1px solid #b8daff',
            borderRadius: '8px 8px 0 0',
            fontWeight: 'bold',
            color: '#0c5460'
          }}>
            📊 Workflow Results ({workflowResults.length})
          </div>
          
          {workflowResults.map((result) => (
            <div key={result.id} style={{
              border: '1px solid #b8daff',
              borderTop: 'none',
              backgroundColor: '#ffffff'
            }}>
              {/* Result Header - Always Visible */}
              <div 
                onClick={() => toggleResultExpanded(result.id)}
                style={{
                  padding: '12px',
                  backgroundColor: '#f8fdff',
                  cursor: 'pointer',
                  borderBottom: expandedResults[result.id] ? '1px solid #dee2e6' : 'none',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
                }}
              >
                <div style={{display: 'flex', alignItems: 'center', gap: '12px'}}>
                  <span style={{fontSize: '18px'}}>
                    {expandedResults[result.id] ? '🔽' : '▶️'}
                  </span>
                  <div>
                    <strong>{result.customerName || 'Unknown Customer'}</strong> 
                    <span style={{color: '#666', marginLeft: '8px'}}>({result.customerNumber})</span>
                  </div>
                </div>
                <div style={{display: 'flex', alignItems: 'center', gap: '12px'}}>
                  <span style={{
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '12px',
                    fontWeight: 'bold',
                    backgroundColor: result.status === 'completed' ? '#d4edda' : '#fff3cd',
                    color: result.status === 'completed' ? '#155724' : '#856404',
                    border: result.status === 'completed' ? '1px solid #c3e6cb' : '1px solid #ffeaa7'
                  }}>
                    {result.status.toUpperCase()}
                  </span>
                  <span style={{
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '12px',
                    fontWeight: 'bold',
                    backgroundColor: result.riskLevel === 'low' ? '#d4edda' : result.riskLevel === 'medium' ? '#fff3cd' : '#f8d7da',
                    color: result.riskLevel === 'low' ? '#155724' : result.riskLevel === 'medium' ? '#856404' : '#721c24'
                  }}>
                    {result.riskLevel.toUpperCase()} RISK
                  </span>
                  <span style={{color: '#666', fontSize: '12px'}}>
                    {result.timestamp}
                  </span>
                </div>
              </div>
              
              {/* Expanded Content */}
              {expandedResults[result.id] && (
                <div style={{padding: '16px'}}>
                  {/* Workflow Summary */}
                  <div style={{marginBottom: '16px'}}>
                    <h4 style={{margin: '0 0 8px 0', color: '#0c5460'}}>📋 Workflow Summary</h4>
                    <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px'}}>
                      <div><strong>Request Type:</strong> {result.requestType}</div>
                      <div><strong>Progress:</strong> {result.progressPercentage}%</div>
                      <div><strong>Risk Level:</strong> {result.riskLevel}</div>
                      <div><strong>Confidence:</strong> {result.confidence}</div>
                    </div>
                  </div>
                  
                  {/* Compliance Response */}
                  <div style={{marginBottom: '16px'}}>
                    <h4 style={{margin: '0 0 8px 0', color: '#0c5460'}}>📑 Compliance Response</h4>
                    <div style={{
                      maxHeight: '300px',
                      overflowY: 'auto',
                      padding: '12px',
                      backgroundColor: '#f8f9fa',
                      border: '1px solid #dee2e6',
                      borderRadius: '4px',
                      fontSize: '14px',
                      lineHeight: '1.5',
                      whiteSpace: 'pre-wrap'
                    }}>
                      {result.complianceResponse}
                    </div>
                  </div>
                  
                  {/* Technical Details (Collapsible) */}
                  <details style={{marginTop: '12px'}}>
                    <summary style={{cursor: 'pointer', fontWeight: 'bold', color: '#666'}}>
                      🔧 Technical Details
                    </summary>
                    <div style={{
                      marginTop: '8px',
                      padding: '12px',
                      backgroundColor: '#f8f9fa',
                      border: '1px solid #dee2e6',
                      borderRadius: '4px',
                      fontSize: '12px'
                    }}>
                      <pre style={{margin: 0, whiteSpace: 'pre-wrap', fontSize: '11px'}}>
                        {JSON.stringify(result.workflowResults, null, 2)}
                      </pre>
                    </div>
                  </details>
                </div>
              )}
            </div>
          ))}
          
          {/* Clear Results Button */}
          <div style={{
            padding: '8px 12px',
            backgroundColor: '#f8f9fa',
            border: '1px solid #b8daff',
            borderTop: 'none',
            borderRadius: '0 0 8px 8px',
            textAlign: 'right'
          }}>
            <button 
              onClick={() => setWorkflowResults([])}
              style={{
                background: '#dc3545',
                color: 'white',
                border: 'none',
                padding: '4px 12px',
                borderRadius: '4px',
                fontSize: '12px',
                cursor: 'pointer'
              }}
            >
              Clear All Results
            </button>
          </div>
        </div>
      )}

      {/* Workflow Results Display - Above Logs */}
      {workflowResults.length > 0 && (
        <div className="workflow-results-section" style={{marginTop: '30px', marginBottom: '20px'}}>
          <h3 style={{color: '#495057', marginBottom: '15px'}}>🔄 Workflow Results</h3>
          {workflowResults.map((result, index) => (
            <div key={index} className="workflow-result-box" style={{
              border: '1px solid #dee2e6',
              borderRadius: '8px',
              marginBottom: '15px',
              backgroundColor: '#ffffff'
            }}>
              <div 
                className="workflow-result-header" 
                onClick={() => toggleResultExpanded(result.id)}
                style={{
                  padding: '12px 16px',
                  backgroundColor: result.success ? '#d4edda' : '#f8d7da',
                  borderBottom: '1px solid #dee2e6',
                  borderRadius: '8px 8px 0 0',
                  cursor: 'pointer',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
                }}
              >
                <div style={{display: 'flex', alignItems: 'center', gap: '10px'}}>
                  <span style={{fontSize: '18px'}}>
                    {result.success ? '✅' : '❌'}
                  </span>
                  <strong style={{color: result.success ? '#155724' : '#721c24'}}>
                    {result.agent_type === 'kyc' ? '🏛️ KYC Workflow' : `📰 ${result.agent_type}`} - {result.timestamp}
                  </strong>
                </div>
                <span style={{
                  transform: expandedResults[result.id] ? 'rotate(90deg)' : 'rotate(0deg)',
                  transition: 'transform 0.2s',
                  fontSize: '12px'
                }}>
                  ▶
                </span>
              </div>
              
              {expandedResults[result.id] && (
                <div className="workflow-result-content" style={{padding: '16px'}}>
                  
                  {/* Summary Section */}
                  <div className="result-summary" style={{
                    backgroundColor: '#f8f9fa',
                    padding: '12px',
                    borderRadius: '6px',
                    marginBottom: '16px'
                  }}>
                    <h4 style={{margin: '0 0 8px 0', color: '#495057'}}>📋 Summary</h4>
                    <div style={{fontSize: '14px', color: '#6c757d'}}>
                      <strong>Status:</strong> {result.success ? 'Completed Successfully' : 'Failed'}
                      <br />
                      <strong>Processing Time:</strong> {result.processing_time || 'N/A'}
                      <br />
                      {result.workflow_results?.request_id && (
                        <>
                          <strong>Request ID:</strong> {result.workflow_results.request_id}
                          <br />
                        </>
                      )}
                    </div>
                  </div>

                  {/* KYC-specific Results */}
                  {result.agent_type === 'kyc' && result.workflow_results && (
                    <div className="kyc-specific-results" style={{marginBottom: '16px'}}>
                      <h4 style={{color: '#495057', marginBottom: '10px'}}>🏛️ KYC Compliance Response</h4>
                      
                      {/* Risk Assessment */}
                      {result.workflow_results.risk_level && (
                        <div style={{marginBottom: '12px'}}>
                          <strong>Risk Level:</strong> 
                          <span className={`risk-badge ${result.workflow_results.risk_level}`} style={{
                            marginLeft: '8px',
                            padding: '4px 8px',
                            borderRadius: '4px',
                            fontSize: '12px',
                            backgroundColor: result.workflow_results.risk_level === 'high' ? '#f8d7da' : 
                                           result.workflow_results.risk_level === 'medium' ? '#fff3cd' : '#d4edda',
                            color: result.workflow_results.risk_level === 'high' ? '#721c24' : 
                                   result.workflow_results.risk_level === 'medium' ? '#856404' : '#155724'
                          }}>
                            {result.workflow_results.risk_level.toUpperCase()}
                          </span>
                        </div>
                      )}
                      
                      {/* Workflow Status */}
                      {result.workflow_results.workflow_status && (
                        <div style={{marginBottom: '12px'}}>
                          <strong>Workflow Status:</strong> 
                          <span style={{
                            marginLeft: '8px',
                            padding: '4px 8px',
                            borderRadius: '4px',
                            fontSize: '12px',
                            backgroundColor: '#e3f2fd',
                            color: '#1976d2'
                          }}>
                            {result.workflow_results.workflow_status}
                          </span>
                        </div>
                      )}
                      
                      {/* Email Actions */}
                      {(result.workflow_results.emails_sent || result.workflow_results.email_responses_processed) && (
                        <div className="email-actions" style={{
                          backgroundColor: '#e8f4fd',
                          padding: '12px',
                          borderRadius: '6px',
                          marginBottom: '12px'
                        }}>
                          <h5 style={{margin: '0 0 8px 0', color: '#0066cc'}}>📧 Email Communication</h5>
                          {result.workflow_results.emails_sent > 0 && (
                            <div>📤 Emails Sent: <strong>{result.workflow_results.emails_sent}</strong></div>
                          )}
                          {result.workflow_results.email_responses_processed > 0 && (
                            <div>📥 Responses Processed: <strong>{result.workflow_results.email_responses_processed}</strong></div>
                          )}
                        </div>
                      )}
                      
                      {/* Additional Flags */}
                      <div className="compliance-flags">
                        {result.workflow_results.hitl_required && (
                          <div style={{
                            padding: '8px 12px',
                            backgroundColor: '#fff3cd',
                            color: '#856404',
                            borderRadius: '4px',
                            marginBottom: '6px',
                            fontSize: '14px'
                          }}>
                            ⚠️ Human Review Required
                          </div>
                        )}
                        
                        {result.workflow_results.account_blocked && (
                          <div style={{
                            padding: '8px 12px',
                            backgroundColor: '#f8d7da',
                            color: '#721c24',
                            borderRadius: '4px',
                            marginBottom: '6px',
                            fontSize: '14px'
                          }}>
                            🚫 Account Blocked
                          </div>
                        )}
                        
                        {result.workflow_results.edd_triggered && (
                          <div style={{
                            padding: '8px 12px',
                            backgroundColor: '#cff4fc',
                            color: '#055160',
                            borderRadius: '4px',
                            marginBottom: '6px',
                            fontSize: '14px'
                          }}>
                            🔍 Enhanced Due Diligence Triggered
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Search Results Summary */}
                  {result.search_results && (
                    <div className="search-results-summary" style={{
                      backgroundColor: '#f0f8f0',
                      padding: '12px',
                      borderRadius: '6px',
                      marginBottom: '16px'
                    }}>
                      <h4 style={{margin: '0 0 8px 0', color: '#2d5a2d'}}>🔍 Knowledge Base Search</h4>
                      <div style={{fontSize: '14px', color: '#2d5a2d'}}>
                        <div>📄 Elasticsearch Results: <strong>{result.search_results.elasticsearch_results?.length || 0}</strong></div>
                        <div>🕸️ Graph Results: <strong>{result.search_results.graph_results?.length || 0}</strong></div>
                        {result.search_results.deduplication_summary?.duplicates_removed && (
                          <div>🔄 Duplicates Removed: <strong>{result.search_results.deduplication_summary.duplicates_removed}</strong></div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Technical Details */}
                  <details style={{marginTop: '12px'}}>
                    <summary style={{
                      cursor: 'pointer',
                      fontWeight: 'bold',
                      color: '#6c757d',
                      marginBottom: '8px'
                    }}>
                      🔧 Technical Details
                    </summary>
                    <div style={{
                      backgroundColor: '#f8f9fa',
                      padding: '12px',
                      borderRadius: '4px',
                      fontSize: '12px',
                      fontFamily: 'monospace',
                      color: '#495057',
                      marginTop: '8px',
                      maxHeight: '200px',
                      overflowY: 'auto'
                    }}>
                      <pre style={{margin: 0, whiteSpace: 'pre-wrap'}}>
                        {JSON.stringify(result, null, 2)}
                      </pre>
                    </div>
                  </details>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* KYC Results Summary - Only for onboarding workflows */}
      {kycResults && kycTriggerType === 'onboarding' && (
        <div className="kyc-results-container" style={{marginTop: '30px', marginBottom: '20px'}}>
          <div className="kyc-results-header" style={{
            padding: '12px',
            backgroundColor: '#e7f3ff',
            border: '2px solid #007bff',
            borderBottom: 'none',
            borderRadius: '8px 8px 0 0',
            fontWeight: 'bold',
            color: '#0056b3'
          }}>
            <span>📋 KYC Results Summary</span>
          </div>
          <div className="kyc-results-content" style={{
            padding: '16px',
            backgroundColor: '#fff',
            border: '2px solid #007bff',
            borderTop: 'none',
            borderRadius: '0 0 8px 8px',
            fontFamily: 'Monaco, monospace',
            fontSize: '13px',
            lineHeight: '1.4'
          }}>
            {/* Overall Status */}
            <div style={{marginBottom: '16px', padding: '12px', backgroundColor: '#f8f9fa', borderRadius: '6px'}}>
              <strong>📋 Status:</strong> {kycResults.status}
            </div>

            {/* Document Collection */}
            {kycResults.documentCollection && (
              <div style={{marginBottom: '16px', padding: '12px', backgroundColor: '#fff3cd', borderRadius: '6px', border: '1px solid #ffc107'}}>
                <strong>📄 DOCUMENT COLLECTION</strong>
                <div style={{marginTop: '8px', paddingLeft: '16px'}}>
                  <div><strong>Status:</strong> {kycResults.documentCollection.status}</div>
                  <div><strong>Requested:</strong> {kycResults.documentCollection.requested?.join(', ')}</div>
                  <div><strong>Received:</strong> {kycResults.documentCollection.received?.join(', ')}</div>
                  {kycResults.documentCollection.emailSent && (
                    <div style={{marginTop: '4px', color: '#0066cc'}}>
                      ✉️ <strong>Email sent to:</strong> {kycResults.documentCollection.emailTo}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* KYC Verification */}
            {kycResults.kycVerification && (
              <div style={{marginBottom: '16px', padding: '12px', backgroundColor: '#d1ecf1', borderRadius: '6px', border: '1px solid #17a2b8'}}>
                <strong>🔍 KYC VERIFICATION</strong>
                <div style={{marginTop: '8px', paddingLeft: '16px'}}>
                  <div><strong>Status:</strong> {kycResults.kycVerification.status}</div>
                  <div><strong>Confidence Score:</strong> {kycResults.kycVerification.confidence}</div>
                  <div><strong>Risk Score:</strong> {kycResults.kycVerification.riskScore}</div>
                  {kycResults.kycVerification.documentChecks?.map((check, idx) => (
                    <div key={idx} style={{marginLeft: '16px', fontSize: '12px'}}>
                      <strong>{check.type}:</strong> {check.status} ({check.confidence})
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Risk Assessment */}
            {kycResults.riskAssessment && (
              <div style={{marginBottom: '16px', padding: '12px', backgroundColor: '#f8d7da', borderRadius: '6px', border: '1px solid #dc3545'}}>
                <strong>⚠️ RISK ASSESSMENT</strong>
                <div style={{marginTop: '8px', paddingLeft: '16px'}}>
                  <div><strong>Risk Level:</strong> <span style={{color: kycResults.riskAssessment.level === 'HIGH' ? '#dc3545' : '#28a745'}}>{kycResults.riskAssessment.level}</span></div>
                  <div><strong>Risk Score:</strong> {kycResults.riskAssessment.score}/100</div>
                  <div><strong>Enhanced DD Required:</strong> {kycResults.riskAssessment.enhancedDD ? '✅ Yes' : '❌ No'}</div>
                  <div><strong>Human Review Required:</strong> {kycResults.riskAssessment.humanReview ? '✅ Yes' : '❌ No'}</div>
                </div>
              </div>
            )}

            {/* Final Recommendation */}
            <div style={{padding: '12px', backgroundColor: '#d4edda', borderRadius: '6px', border: '1px solid #28a745'}}>
              <strong>💡 Final Recommendation:</strong> {kycResults.recommendation}
            </div>
          </div>
        </div>
      )}

      {/* Graph Outputs - Only for onboarding workflows */}
      {kycTriggerType === 'onboarding' && (
      <div className="workflow-logs" style={{marginTop: '30px', marginBottom: '20px'}}>
          <div className="logs-header" style={{
            padding: '12px',
            backgroundColor: '#f8f9fa',
            border: '1px solid #dee2e6',
            borderBottom: 'none',
            borderRadius: '8px 8px 0 0',
            fontWeight: 'bold',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <span>📊 Graph Outputs</span>
            <button 
              onClick={() => setWorkflowLogs([])}
              style={{
                background: 'none',
                border: 'none',
                fontSize: '12px',
                color: '#6c757d',
                cursor: 'pointer'
              }}
            >
              Clear
            </button>
          </div>
          <div 
            ref={logsContainerRef}
            className="logs-content" 
            style={{
              height: '200px',
              overflowY: 'auto',
              padding: '12px',
              backgroundColor: '#000',
              color: '#00ff00',
              fontFamily: 'Monaco, Consolas, "Courier New", monospace',
              fontSize: '12px',
              border: '1px solid #dee2e6',
              borderRadius: '0 0 8px 8px',
              whiteSpace: 'pre-wrap'
            }}
          >
            {workflowLogs.length === 0 ? (
              <div style={{color: '#6c757d', fontStyle: 'italic'}}>
                Waiting for workflow activity...
              </div>
            ) : (
              workflowLogs.map((log, index) => (
                <div key={index} style={{marginBottom: '4px'}}>
                  <span style={{color: '#888'}}>[{log.timestamp}]</span> 
                  <span style={{color: log.level === 'error' ? '#ff6b6b' : log.level === 'warn' ? '#ffd43b' : '#00ff00'}}>
                    {log.level.toUpperCase()}
                  </span>: {log.message}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Customer Registration Modal */}
      <CustomerRegistrationModal
        isOpen={showCustomerModal}
        onClose={() => setShowCustomerModal(false)}
        onCustomerCreated={handleCustomerCreated}
      />
    </div>
  );
};

export default AgentWindow;