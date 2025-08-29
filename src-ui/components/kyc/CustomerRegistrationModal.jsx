import React, { useState } from 'react';
import axios from 'axios';

const CustomerRegistrationModal = ({ isOpen, onClose, onCustomerCreated }) => {
  const [formData, setFormData] = useState({
    // Basic Information - matching CustomerData schema
    customer_type: 'individual',
    first_name: '',
    middle_name: '',
    last_name: '',
    date_of_birth: '',
    gender: 'prefer_not_to_say',
    nationality: '',
    place_of_birth: '',
    
    // Contact Information - matching CustomerData schema
    email: '',
    phone: '',
    phone_secondary: '',
    address_line1: '',
    address_line2: '',
    city: '',
    postal_code: '',
    country: '',
    
    // Employment & Financial Information - matching CustomerData schema
    occupation: '',
    employer_name: '',
    employment_status: 'employed',
    annual_income_range: '',
    net_worth_range: '',
    source_of_wealth: '',
    source_of_funds: '',
    
    // Trading Profile - matching CustomerData schema
    trading_experience: 'novice',
    investment_objectives: '',
    preferred_metals: [],
    storage_preferences: 'allocated',
    risk_tolerance: 'medium',
    expected_trading_frequency: 'monthly',
    expected_monthly_volume: '',
    
    // PEP Status - matching CustomerData schema
    is_pep: false,
    pep_category: '',
    pep_position: '',
    pep_country: ''
  });

  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [step, setStep] = useState(1);
  const [generatingData, setGeneratingData] = useState(false);
  const [success, setSuccess] = useState(false);
  const [selectedRiskLevel, setSelectedRiskLevel] = useState('medium');
  const [showRiskSelector, setShowRiskSelector] = useState(false);

  const tradingExperienceOptions = [
    { value: 'novice', label: 'Novice (0-1 years)' },
    { value: 'intermediate', label: 'Intermediate (1-3 years)' },
    { value: 'experienced', label: 'Experienced (3-5 years)' },
    { value: 'professional', label: 'Professional (5+ years)' }
  ];

  const employmentStatusOptions = [
    { value: 'employed', label: 'Employed' },
    { value: 'self_employed', label: 'Self Employed' },
    { value: 'unemployed', label: 'Unemployed' },
    { value: 'retired', label: 'Retired' },
    { value: 'student', label: 'Student' }
  ];


  const preferredMetalsOptions = [
    'Gold', 'Silver', 'Platinum', 'Palladium'
  ];

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    if (type === 'checkbox') {
      if (name === 'preferred_metals') {
        const newMetals = checked 
          ? [...formData.preferred_metals, value]
          : formData.preferred_metals.filter(metal => metal !== value);
        setFormData({ ...formData, preferred_metals: newMetals });
      } else {
        setFormData({ ...formData, [name]: checked });
      }
    } else {
      setFormData({ ...formData, [name]: value });
    }
    
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors({ ...errors, [name]: '' });
    }
  };

  const validateStep = (stepNumber) => {
    const newErrors = {};
    
    if (stepNumber === 1) {
      if (!formData.first_name.trim()) newErrors.first_name = 'First name is required';
      if (!formData.last_name.trim()) newErrors.last_name = 'Last name is required';
      if (!formData.email.trim()) newErrors.email = 'Email is required';
      if (formData.email && !/\S+@\S+\.\S+/.test(formData.email)) {
        newErrors.email = 'Please enter a valid email address';
      }
    }
    
    if (stepNumber === 2) {
      if (!formData.country.trim()) newErrors.country = 'Country is required';
      if (!formData.city.trim()) newErrors.city = 'City is required';
    }
    
    if (stepNumber === 3) {
      if (!formData.trading_experience) newErrors.trading_experience = 'Trading experience is required';
      if (formData.expected_monthly_volume && isNaN(formData.expected_monthly_volume)) {
        newErrors.expected_monthly_volume = 'Please enter a valid number';
      }
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNext = () => {
    console.log(`🔄 CustomerModal: handleNext called - Current step: ${step}`);
    if (validateStep(step)) {
      console.log(`✅ CustomerModal: Step ${step} validated, moving to step ${step + 1}`);
      setStep(step + 1);
    } else {
      console.log(`❌ CustomerModal: Step ${step} validation failed`);
    }
  };

  const handlePrevious = () => {
    console.log(`⬅️ CustomerModal: handlePrevious called - Moving from step ${step} to ${step - 1}`);
    setStep(step - 1);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    console.log('🚀 CustomerModal: handleSubmit called - Form submission initiated');
    console.log(`📊 CustomerModal: Current step: ${step}, Form data:`, formData);
    
    if (!validateStep(step)) {
      console.log('❌ CustomerModal: Final step validation failed, aborting submission');
      return;
    }
    
    console.log('✅ CustomerModal: Final validation passed, proceeding with customer creation');
    setLoading(true);
    
    try {
      // Send ALL available form data - complete database compatibility
      const apiData = {
        // Basic Information - send everything we have
        customer_type: formData.customer_type || "individual",
        first_name: formData.first_name,
        middle_name: formData.middle_name || "",
        last_name: formData.last_name,
        date_of_birth: formData.date_of_birth,
        gender: formData.gender,
        nationality: formData.nationality || formData.country,
        place_of_birth: formData.place_of_birth || "",
        
        // Contact Information - send everything we have
        email: formData.email,
        phone: formData.phone,
        phone_secondary: formData.phone_secondary || "",
        address_line1: formData.address_line1,
        address_line2: formData.address_line2 || "",
        city: formData.city,
        postal_code: formData.postal_code,
        country: formData.country,
        
        // Employment & Financial - send everything we have
        occupation: formData.occupation,
        employer_name: formData.employer_name || "",
        employment_status: formData.employment_status || "employed",
        annual_income_range: formData.annual_income_range || "",
        net_worth_range: formData.net_worth_range || "",
        source_of_wealth: formData.source_of_wealth || "",
        source_of_funds: formData.source_of_funds || "",
        
        // Trading Profile - send everything we have
        trading_experience: formData.trading_experience,
        investment_objectives: formData.investment_objectives || "",
        preferred_metals: formData.preferred_metals || [],
        storage_preferences: formData.storage_preferences || "allocated",
        risk_tolerance: formData.risk_tolerance || "medium",
        expected_trading_frequency: formData.expected_trading_frequency || "monthly",
        expected_monthly_volume: formData.expected_monthly_volume ? parseFloat(formData.expected_monthly_volume) : null,
        
        // PEP Status - send everything we have
        is_pep: formData.is_pep || false,
        pep_category: formData.pep_category || "",
        pep_position: formData.pep_position || "",
        pep_country: formData.pep_country || ""
      };
      
      console.log('📤 CustomerModal: Preparing API call with data:', JSON.stringify(apiData, null, 2));
      console.log('🌐 CustomerModal: Making POST request to http://localhost:8000/api/customers/create');
      
      const response = await axios.post('http://localhost:8000/api/customers/create', apiData);
      
      console.log('📥 CustomerModal: API Response received:', response.status, response.statusText);
      console.log('📊 CustomerModal: Response data:', JSON.stringify(response.data, null, 2));
      
      // Check for correspondence log
      if (response.data.kyc_workflow_result && response.data.kyc_workflow_result.correspondence_log) {
        console.log('📧 CustomerModal: Found correspondence_log with', response.data.kyc_workflow_result.correspondence_log.length, 'entries');
        console.log('📧 CustomerModal: Correspondence details:', response.data.kyc_workflow_result.correspondence_log);
      } else {
        console.log('❌ CustomerModal: No correspondence_log found in response');
        console.log('🔍 CustomerModal: kyc_workflow_result keys:', response.data.kyc_workflow_result ? Object.keys(response.data.kyc_workflow_result) : 'No kyc_workflow_result');
      }
      
      if (response.data.success) {
        console.log('✅ CustomerModal: Customer creation successful!');
        // Create comprehensive success data for chat response
        const successData = {
          customer_id: response.data.customer?.id || response.data.customer_id,
          customer_number: response.data.customer?.customer_number || response.data.customer_number,
          name: `${formData.first_name} ${formData.last_name}`,
          email: formData.email,
          workflow_status: response.data.kyc_workflow_result?.workflow_status || 'initiated',
          progress_percentage: response.data.kyc_workflow_result?.progress_percentage || 0,
          assigned_supervisor: response.data.kyc_workflow_result?.assigned_supervisor,
          next_steps: response.data.next_steps || [],
          // Include correspondence data from workflow
          correspondence_log: response.data.kyc_workflow_result?.correspondence_log || [],
          // Include key generated data details
          generated_data: {
            employer: formData.employer_name,
            income_range: formData.annual_income_range,
            pep_status: formData.is_pep,
            trading_experience: formData.trading_experience,
            preferred_metals: formData.preferred_metals,
            monthly_volume: formData.expected_monthly_volume
          }
        };

        console.log('📊 CustomerModal: Sending enhanced success data to chat:', successData);
        
        // DON'T call onCustomerCreated yet - we need to create the rich message first!
        // onCustomerCreated(successData); // MOVED TO AFTER RICH MESSAGE CREATION
        
        // Extract comprehensive workflow data
        const workflowResult = response.data.kyc_workflow_result || {};
        const investigationData = workflowResult.investigation_assimilation || {};
        const sarData = workflowResult.sar_preparation || {};
        const correspondenceData = workflowResult.correspondence_log || [];
        const requestType = workflowResult.request_type || 'onboarding';
        
        // COMPREHENSIVE STATE KEY LOGGING FOR DEBUGGING
        console.log('🔍 === WORKFLOW RESULT STATE KEYS ANALYSIS ===');
        console.log('📋 Top-level response.data keys:', Object.keys(response.data));
        console.log('🎯 workflowResult (kyc_workflow_result) keys:', Object.keys(workflowResult));
        console.log('📊 All workflowResult key-value summary:');
        Object.keys(workflowResult).forEach(key => {
          const value = workflowResult[key];
          if (value && typeof value === 'object') {
            console.log(`   ${key}: ${typeof value} with ${Object.keys(value).length} properties`);
            if (Object.keys(value).length <= 5) {
              console.log(`     └─ Properties: [${Object.keys(value).join(', ')}]`);
            }
          } else {
            console.log(`   ${key}: ${typeof value} = ${value}`);
          }
        });
        console.log('🔍 === END STATE KEYS ANALYSIS ===');
        
        // Determine if investigation was triggered
        const investigationTriggered = requestType === 'investigation' || workflowResult.assigned_supervisor === 'investigation_supervisor';
        
        // Show enhanced success message with investigation details
        let workflowSection = '';
        
        // Debug logging for investigation data
        console.log('🔍 CustomerModal: Investigation triggered?', investigationTriggered);
        console.log('🔍 CustomerModal: Investigation data keys:', Object.keys(investigationData));
        console.log('🔍 CustomerModal: SAR data keys:', Object.keys(sarData));
        console.log('🔍 CustomerModal: Workflow result keys:', Object.keys(workflowResult));
        
        // Check for specific investigation keys in workflow result
        const investigationKeys = ['case_initialization', 'evidence_collection', 'pattern_analysis', 'network_analysis', 'risk_assessment', 'investigation_assimilation', 'sar_preparation'];
        const presentKeys = investigationKeys.filter(key => workflowResult[key]);
        const keyValues = investigationKeys.map(key => `${key}: ${workflowResult[key] ? 'HAS_DATA' : 'NULL/EMPTY'}`);
        console.log('🔍 CustomerModal: Investigation key values:', keyValues);
        console.log('🔍 CustomerModal: Present investigation keys:', presentKeys);
        if (presentKeys.length > 0) {
          console.log('🔍 CustomerModal: Investigation data found:', presentKeys.map(key => `${key}: ${typeof workflowResult[key]}`));
        }
        
        if (investigationTriggered) {
          // Check for EDD guidance for new customers first
          const eddGuidance = workflowResult.edd_guidance;
          
          if (eddGuidance) {
            // New customer - show EDD guidance instead of full investigation
            workflowSection = `
📋 **Enhanced Due Diligence (EDD) Guidance:**
• **Case ID:** ${eddGuidance.case_id || 'Generated'}
• **Priority:** ${eddGuidance.edd_priority || 'MEDIUM'}
• **Approval Required:** ${eddGuidance.approval_required ? '⚠️ Yes - Senior management approval needed' : '✅ No - Standard approval'}
• **Enhanced Monitoring:** ${eddGuidance.enhanced_monitoring ? '⚠️ Required - Ongoing enhanced monitoring' : '✅ Standard monitoring'}
• **Documentation Required:** ${eddGuidance.documentation_required ? '📄 Additional documents requested' : '✅ Standard documentation'}

🔍 **EDD Requirements:**
${eddGuidance.edd_guidance ? eddGuidance.edd_guidance.substring(0, 300) + '...' : 'Comprehensive EDD guidance provided for new customer onboarding'}

`;
          } else {
            // Existing customer - check for investigation results  
            const riskLevel = investigationData.overall_risk_level || workflowResult.risk_assessment?.risk_level || 'Unknown';
            const riskScore = investigationData.numerical_risk_score || workflowResult.risk_assessment?.overall_risk_score || 'N/A';
            const recommendation = investigationData.recommendation || workflowResult.risk_assessment?.recommendation || 'Standard processing';
            const sarRequired = investigationData.sar_required || sarData.sar_required || workflowResult.sar_preparation?.sar_required || false;
            const keyFindings = investigationData.key_findings || workflowResult.risk_assessment?.key_findings || [];
            
            if (riskLevel !== 'Unknown' || sarData.status || workflowResult.risk_assessment) {
              workflowSection = `
🔍 **Investigation Results:**
• **Risk Level:** ${riskLevel} ${riskScore !== 'N/A' ? `(Score: ${riskScore})` : ''}
• **Recommendation:** ${recommendation}
• **SAR Status:** ${sarRequired ? '⚠️ Required - Prepared for filing' : '✅ Not required'}
• **Key Findings:** ${keyFindings.length ? `${keyFindings.length} compliance issues identified` : 'Standard risk profile'}
• **Investigation Stage:** ${workflowResult.current_stage || 'Completed'}

`;
            } else {
              // Investigation was triggered but results not yet available
              workflowSection = `
🔄 **Enhanced Investigation Workflow:**
• **Type:** Full compliance investigation triggered
• **Status:** ${workflowResult.workflow_status || 'In progress'}
• **Assigned to:** ${workflowResult.assigned_supervisor || 'investigation_supervisor'}
• **Current Stage:** ${workflowResult.current_stage || 'Processing'}
• **Progress:** Investigation complete, results being processed

`;
            }
          }
        } else {
          // Standard onboarding workflow
          const onboardingRisk = workflowResult.risk_evaluation || {};
          workflowSection = `
🔄 **Standard Onboarding Workflow:**
• **Status:** ${workflowResult.workflow_status || 'Completed'}
• **Risk Level:** ${onboardingRisk.overall_risk_level || 'Medium'}
• **Risk Score:** ${onboardingRisk.numerical_risk_score || 'N/A'}
• **Recommendation:** ${onboardingRisk.recommendation || 'Approved'}
• **Assigned to:** ${workflowResult.assigned_supervisor || 'onboarding_supervisor'}

`;
        }

        // Enhanced correspondence section
        const correspondenceSection = correspondenceData.length > 0 ? `
📧 **Customer Communications:**
${correspondenceData.map((email, index) => 
  `**${index + 1}.** "${email.subject || 'KYC Document Request'}"
   → To: ${email.recipient || formData.email}
   → ${email.content ? email.content.substring(0, 120) + '...' : 'Document collection request'}
   → Status: ${email.status || '✅ sent'} at ${email.timestamp ? new Date(email.timestamp).toLocaleString() : 'now'}`
).join('\n\n')}

` : '';

        // Additional investigation details section if available
        let investigationDetailsSection = '';
        if (investigationTriggered) {
          if (workflowResult.edd_guidance) {
            // EDD guidance details for new customers
            investigationDetailsSection = `
📋 **EDD Process Details:**
• **Case Type:** New Customer Enhanced Due Diligence
• **Assessment Date:** ${new Date(workflowResult.edd_guidance.created_timestamp || Date.now()).toLocaleDateString()}
• **Risk Indicators:** ${workflowResult.edd_guidance.risk_indicators?.length || 0} identified
• **Status:** ${workflowResult.edd_guidance.status || 'Completed'}

`;
          } else if (workflowResult.case_initialization || workflowResult.evidence_collection) {
            // Full investigation details for existing customers
            investigationDetailsSection = `
🔬 **Investigation Process Details:**
${workflowResult.case_initialization ? `• **Case Initialized:** ${new Date(workflowResult.case_initialization.created_timestamp || Date.now()).toLocaleDateString()}` : ''}
${workflowResult.evidence_collection ? `• **Evidence Collected:** ${Object.keys(workflowResult.evidence_collection).length} data points` : ''}
${workflowResult.pattern_analysis ? `• **Pattern Analysis:** Completed` : ''}
${workflowResult.network_analysis ? `• **Network Analysis:** Completed` : ''}

`;
          }
        }

        // Create state log without messages key
        const stateLog = {...workflowResult};
        delete stateLog.messages; // Remove messages array for cleaner display
        
        const stateSection = `
📊 **Workflow State Log:**
\`\`\`json
${JSON.stringify(stateLog, null, 2)}
\`\`\`

`;

        console.log('💬 === CHAT MESSAGE CREATION - KEYS BEING USED ===');
        console.log('👤 Customer data from formData:', {
          name: `${formData.first_name} ${formData.last_name}`,
          email: formData.email
        });
        console.log('🆔 Customer ID sources:', {
          'response.data.customer_id': response.data.customer_id,
          'response.data.customer?.customer_number': response.data.customer?.customer_number
        });
        console.log('🔄 Workflow status keys:', {
          'workflowResult.workflow_status': workflowResult.workflow_status,
          'workflowResult.assigned_supervisor': workflowResult.assigned_supervisor,
          'workflowResult.current_stage': workflowResult.current_stage,
          'requestType': requestType,
          'investigationTriggered': investigationTriggered
        });
        console.log('📋 EDD and Investigation keys:', {
          'workflowResult.edd_guidance': !!workflowResult.edd_guidance,
          'workflowResult.case_initialization': !!workflowResult.case_initialization,
          'workflowResult.risk_assessment': !!workflowResult.risk_assessment,
          'investigationData (investigation_assimilation)': !!investigationData && Object.keys(investigationData).length > 0
        });
        console.log('💬 === END CHAT MESSAGE KEYS ===');

        const successMessage = `🎉 **Customer Successfully Created & Processed!**

📋 **Customer Profile:**
• **Name:** ${formData.first_name} ${formData.last_name}
• **Email:** ${formData.email}
• **Customer ID:** ${response.data.customer_id || response.data.customer?.customer_number}

${workflowSection}🎯 **Generated Data Processed:**
• **Employer:** ${formData.employer_name || 'N/A'}
• **Income Range:** ${formData.annual_income_range || 'N/A'}
• **PEP Status:** ${formData.is_pep ? '⚠️ Yes (Enhanced Due Diligence Required)' : '✅ No'}
• **Trading Experience:** ${formData.trading_experience}
• **Preferred Metals:** ${formData.preferred_metals.join(', ')}
• **Monthly Volume:** £${formData.expected_monthly_volume?.toLocaleString() || '0'}

${investigationDetailsSection}${correspondenceSection}${stateSection}📋 **Next Steps:**
${response.data.next_steps ? response.data.next_steps.map(step => `• ${step}`).join('\n') : '• KYC assessment completed\n• Review results in the workflow panel\n• Customer onboarding complete'}

**System Integration Complete:** The customer has been added to our database with full KYC data, workflow automation is active, and compliance processes have been initiated.${correspondenceData.length > 0 ? ' Email communications have been sent to the customer.' : ''}

Ready for your next compliance question or customer processing request!`;

        // Add the rich success message to successData for ComplianceQueryChat
        successData.enriched_success_message = successMessage;

        console.log('🎉 CustomerModal: Adding success message to parent chat:', successMessage);

        // NOW notify parent component with comprehensive data INCLUDING the rich message!
        onCustomerCreated(successData);

        // Show success state immediately
        setSuccess(true);
        setLoading(false);
        
        // Reset form and close modal with a delay to show success
        setTimeout(() => {
          setSuccess(false);
          setFormData({
            first_name: '', last_name: '', middle_name: '', email: '', phone: '',
            date_of_birth: '', address_line1: '', address_line2: '', city: '',
            postal_code: '', country: '', nationality: '', trading_experience: 'novice',
            expected_monthly_volume: '', preferred_metals: [], investment_objectives: '',
            occupation: '', employer_name: '', employment_status: 'employed',
            annual_income_range: '', source_of_wealth: '', is_pep: false
          });
          setStep(1);
          setErrors({});
          onClose();
        }, 2000); // Give user time to see the success message
      }
    } catch (error) {
      console.error('💥 CustomerModal: Customer creation failed:', error);
      console.error('💥 CustomerModal: Error response:', error.response?.data);
      console.error('💥 CustomerModal: Error status:', error.response?.status);
      console.error('💥 CustomerModal: Error headers:', error.response?.headers);
      
      let errorMessage = 'Failed to create customer. Please try again.';
      
      if (error.response?.data?.detail) {
        console.log('🔍 CustomerModal: Processing backend validation errors');
        // Handle validation errors from backend
        if (Array.isArray(error.response.data.detail)) {
          errorMessage = error.response.data.detail.map(err => err.msg || err).join(', ');
          console.log('📋 CustomerModal: Multiple validation errors:', error.response.data.detail);
        } else {
          errorMessage = error.response.data.detail;
          console.log('📋 CustomerModal: Single validation error:', error.response.data.detail);
        }
      }
      
      console.log('⚠️ CustomerModal: Setting error message:', errorMessage);
      setErrors({
        submit: errorMessage
      });
    } finally {
      console.log('🔄 CustomerModal: Setting loading to false');
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading && !generatingData) {
      onClose();
      setErrors({});
      setStep(1);
    }
  };

  const handleRiskLevelSelect = async (riskLevel) => {
    setSelectedRiskLevel(riskLevel);
    setShowRiskSelector(false);
    await handleGenerateTestData(riskLevel);
  };

  const handleGenerateTestData = async (riskLevel = selectedRiskLevel) => {
    console.log(`🎲 CustomerModal: Starting test data generation for ${riskLevel} risk level...`);
    setGeneratingData(true);
    setErrors({});
    
    try {
      const requestData = {
        customer_type: 'individual',
        risk_profile: riskLevel,
        country: 'GB',
        existing_emails: []
      };
      
      console.log('📤 CustomerModal: Sending generate data request:', JSON.stringify(requestData, null, 2));
      console.log('🌐 CustomerModal: Making POST request to http://localhost:8000/api/dev/kyc/generate-customer');
      
      const response = await axios.post('http://localhost:8000/api/dev/kyc/generate-customer', requestData);
      
      console.log('📥 CustomerModal: Generate Data API Response received:', response.status, response.statusText);
      console.log('📊 CustomerModal: Full response object:', JSON.stringify(response.data, null, 2));
      
      if (response.data.success && response.data.customer_data) {
        const customerData = response.data.customer_data;
        console.log('✅ CustomerModal: Received customer data successfully');
        console.log('🔍 CustomerModal: Customer data keys:', Object.keys(customerData));
        console.log('👤 CustomerModal: Customer data details:', JSON.stringify(customerData, null, 2));
        
        // Map ALL generated data to form structure - COMPLETE MAPPING
        const newFormData = {
          // Basic Information - COMPLETE MAPPING
          customer_type: customerData.customer_type || 'individual',
          first_name: customerData.first_name || '',
          middle_name: customerData.middle_name || '',
          last_name: customerData.last_name || '',
          date_of_birth: customerData.date_of_birth || '',
          gender: customerData.gender || 'prefer_not_to_say',
          nationality: customerData.nationality || '',
          place_of_birth: customerData.place_of_birth || '',
          
          // Contact Information - COMPLETE MAPPING
          email: customerData.email || '',
          phone: customerData.phone || '',
          phone_secondary: customerData.phone_secondary || '',
          address_line1: customerData.address_line1 || '',
          address_line2: customerData.address_line2 || '',
          city: customerData.city || '',
          postal_code: customerData.postal_code || '',
          country: customerData.country || 'GBR',
          
          // Employment & Financial Information - COMPLETE MAPPING
          occupation: customerData.occupation || '',
          employer_name: customerData.employer_name || '',
          employment_status: customerData.employment_status || 'employed',
          annual_income_range: customerData.annual_income_range || '',
          net_worth_range: customerData.net_worth_range || '',
          source_of_wealth: customerData.source_of_wealth || '',
          source_of_funds: customerData.source_of_funds || '',
          
          // Trading Profile - COMPLETE MAPPING
          trading_experience: customerData.trading_experience || 'novice',
          investment_objectives: customerData.investment_objectives || '',
          preferred_metals: customerData.preferred_metals || [],
          storage_preferences: customerData.storage_preferences || 'allocated',
          risk_tolerance: customerData.risk_tolerance || 'medium',
          expected_trading_frequency: customerData.expected_trading_frequency || 'monthly',
          expected_monthly_volume: customerData.expected_monthly_volume || '',
          
          // PEP Status - COMPLETE MAPPING
          is_pep: customerData.is_pep || false,
          pep_category: customerData.pep_category || '',
          pep_position: customerData.pep_position || '',
          pep_country: customerData.pep_country || ''
        };
        
        console.log('🔄 CustomerModal: Setting form data with mapped values:', JSON.stringify(newFormData, null, 2));
        setFormData(newFormData);
        
        console.log('✅ CustomerModal: Form data updated successfully');
        console.log('🔍 CustomerModal: Checking key fields for', riskLevel, 'risk profile:');
        console.log('  - employer_name:', newFormData.employer_name);
        console.log('  - annual_income_range:', newFormData.annual_income_range);
        console.log('  - source_of_wealth:', newFormData.source_of_wealth);
        console.log('  - expected_monthly_volume:', newFormData.expected_monthly_volume);
        console.log('  - is_pep:', newFormData.is_pep);
        console.log('  - trading_experience:', newFormData.trading_experience);
      } else {
        console.error('❌ CustomerModal: Generate data response invalid:', response.data);
      }
    } catch (error) {
      console.error('💥 CustomerModal: Failed to generate test data:', error);
      console.error('💥 CustomerModal: Error response:', error.response?.data);
      console.error('💥 CustomerModal: Error status:', error.response?.status);
      setErrors({
        generate: 'Failed to generate test data. Please try again.'
      });
    } finally {
      console.log('🔄 CustomerModal: Setting generatingData to false');
      setGeneratingData(false);
    }
  };

  if (!isOpen) return null;

  return (
    <>
      <div className="modal-overlay">
        <div className="modal-content">
        <div className="modal-header">
          <h2>📝 New Customer Registration</h2>
          <div className="header-buttons">
            <button 
              type="button"
              className="generate-data-btn" 
              onClick={() => setShowRiskSelector(true)}
              disabled={loading || generatingData}
            >
              {generatingData ? (
                <>
                  <span className="spinner-small"></span>
                  Generating...
                </>
              ) : (
                <>
                  🎲 Generate Test Data
                </>
              )}
            </button>
            <button type="button" className="close-btn" onClick={handleClose} disabled={loading || generatingData}>✕</button>
          </div>
        </div>
        
        <div className="progress-bar">
          <div className="progress-container">
            <div className={`progress-step ${step >= 1 ? 'active' : ''}`}>
              <span className="step-number">1</span>
              <span className="step-label">Personal Info</span>
            </div>
            <div className={`progress-step ${step >= 2 ? 'active' : ''}`}>
              <span className="step-number">2</span>
              <span className="step-label">Address</span>
            </div>
            <div className={`progress-step ${step >= 3 ? 'active' : ''}`}>
              <span className="step-number">3</span>
              <span className="step-label">Trading Profile</span>
            </div>
            <div className={`progress-step ${step >= 4 ? 'active' : ''}`}>
              <span className="step-number">4</span>
              <span className="step-label">Employment</span>
            </div>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          {success && (
            <div className="success-message">
              <div className="success-content">
                <div className="success-icon">✅</div>
                <h3>Customer Created Successfully!</h3>
                <p>The customer has been added and KYC workflow initiated.</p>
                <div className="success-details">
                  <p><strong>Customer ID:</strong> CU00000074</p>
                  <p><strong>Status:</strong> KYC Processing</p>
                </div>
              </div>
            </div>
          )}
          
          {!success && step === 1 && (
            <div className="form-step">
              <h3>Personal Information</h3>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="first_name">First Name *</label>
                  <input
                    type="text"
                    id="first_name"
                    name="first_name"
                    value={formData.first_name}
                    onChange={handleInputChange}
                    className={errors.first_name ? 'error' : ''}
                    placeholder="Enter first name"
                  />
                  {errors.first_name && <span className="error-text">{errors.first_name}</span>}
                </div>
                
                <div className="form-group">
                  <label htmlFor="last_name">Last Name *</label>
                  <input
                    type="text"
                    id="last_name"
                    name="last_name"
                    value={formData.last_name}
                    onChange={handleInputChange}
                    className={errors.last_name ? 'error' : ''}
                    placeholder="Enter last name"
                  />
                  {errors.last_name && <span className="error-text">{errors.last_name}</span>}
                </div>
              </div>
              
              <div className="form-group">
                <label htmlFor="middle_name">Middle Name</label>
                <input
                  type="text"
                  id="middle_name"
                  name="middle_name"
                  value={formData.middle_name}
                  onChange={handleInputChange}
                  placeholder="Enter middle name (optional)"
                />
              </div>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="email">Email Address *</label>
                  <input
                    type="email"
                    id="email"
                    name="email"
                    value={formData.email}
                    onChange={handleInputChange}
                    className={errors.email ? 'error' : ''}
                    placeholder="Enter email address"
                  />
                  {errors.email && <span className="error-text">{errors.email}</span>}
                </div>
                
                <div className="form-group">
                  <label htmlFor="phone">Phone Number</label>
                  <input
                    type="tel"
                    id="phone"
                    name="phone"
                    value={formData.phone}
                    onChange={handleInputChange}
                    placeholder="Enter phone number"
                  />
                </div>
              </div>
              
              <div className="form-group">
                <label htmlFor="date_of_birth">Date of Birth</label>
                <input
                  type="date"
                  id="date_of_birth"
                  name="date_of_birth"
                  value={formData.date_of_birth}
                  onChange={handleInputChange}
                />
              </div>
            </div>
          )}

          {!success && step === 2 && (
            <div className="form-step">
              <h3>Address Information</h3>
              
              <div className="form-group">
                <label htmlFor="address_line1">Address Line 1</label>
                <input
                  type="text"
                  id="address_line1"
                  name="address_line1"
                  value={formData.address_line1}
                  onChange={handleInputChange}
                  placeholder="Enter street address"
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="address_line2">Address Line 2</label>
                <input
                  type="text"
                  id="address_line2"
                  name="address_line2"
                  value={formData.address_line2}
                  onChange={handleInputChange}
                  placeholder="Apartment, suite, etc. (optional)"
                />
              </div>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="city">City *</label>
                  <input
                    type="text"
                    id="city"
                    name="city"
                    value={formData.city}
                    onChange={handleInputChange}
                    className={errors.city ? 'error' : ''}
                    placeholder="Enter city"
                  />
                  {errors.city && <span className="error-text">{errors.city}</span>}
                </div>
                
                <div className="form-group">
                  <label htmlFor="postal_code">Postal Code</label>
                  <input
                    type="text"
                    id="postal_code"
                    name="postal_code"
                    value={formData.postal_code}
                    onChange={handleInputChange}
                    placeholder="Enter postal code"
                  />
                </div>
              </div>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="country">Country *</label>
                  <select
                    id="country"
                    name="country"
                    value={formData.country}
                    onChange={handleInputChange}
                    className={errors.country ? 'error' : ''}
                  >
                    <option value="">Select country</option>
                    <option value="GB">United Kingdom</option>
                    <option value="US">United States</option>
                    <option value="CA">Canada</option>
                    <option value="DE">Germany</option>
                    <option value="FR">France</option>
                    <option value="CH">Switzerland</option>
                    <option value="AU">Australia</option>
                    <option value="other">Other</option>
                  </select>
                  {errors.country && <span className="error-text">{errors.country}</span>}
                </div>
                
                <div className="form-group">
                  <label htmlFor="nationality">Nationality</label>
                  <input
                    type="text"
                    id="nationality"
                    name="nationality"
                    value={formData.nationality}
                    onChange={handleInputChange}
                    placeholder="Enter nationality"
                  />
                </div>
              </div>
            </div>
          )}

          {!success && step === 3 && (
            <div className="form-step">
              <h3>Trading Profile</h3>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="trading_experience">Trading Experience *</label>
                  <select
                    id="trading_experience"
                    name="trading_experience"
                    value={formData.trading_experience}
                    onChange={handleInputChange}
                    className={errors.trading_experience ? 'error' : ''}
                  >
                    {tradingExperienceOptions.map(option => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                  {errors.trading_experience && <span className="error-text">{errors.trading_experience}</span>}
                </div>
                
                <div className="form-group">
                  <label htmlFor="expected_monthly_volume">Expected Monthly Volume (£)</label>
                  <input
                    type="number"
                    id="expected_monthly_volume"
                    name="expected_monthly_volume"
                    value={formData.expected_monthly_volume}
                    onChange={handleInputChange}
                    className={errors.expected_monthly_volume ? 'error' : ''}
                    placeholder="Enter expected monthly trading volume"
                    min="0"
                    step="100"
                  />
                  {errors.expected_monthly_volume && <span className="error-text">{errors.expected_monthly_volume}</span>}
                </div>
              </div>
              
              <div className="form-group">
                <label>Preferred Metals</label>
                <div className="checkbox-group">
                  {preferredMetalsOptions.map(metal => (
                    <label key={metal} className="checkbox-label">
                      <input
                        type="checkbox"
                        name="preferred_metals"
                        value={metal}
                        checked={formData.preferred_metals.some(m => m.toLowerCase() === metal.toLowerCase())}
                        onChange={handleInputChange}
                      />
                      <span className="checkbox-text">{metal}</span>
                    </label>
                  ))}
                </div>
              </div>
              
              <div className="form-group">
                <label htmlFor="investment_objectives">Investment Objectives</label>
                <textarea
                  id="investment_objectives"
                  name="investment_objectives"
                  value={formData.investment_objectives}
                  onChange={handleInputChange}
                  placeholder="Describe your investment goals and objectives"
                  rows="3"
                />
              </div>
            </div>
          )}

          {!success && step === 4 && (
            <div className="form-step">
              <h3>Employment & Financial Information</h3>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="occupation">Occupation</label>
                  <input
                    type="text"
                    id="occupation"
                    name="occupation"
                    value={formData.occupation}
                    onChange={handleInputChange}
                    placeholder="Enter occupation"
                  />
                </div>
                
                <div className="form-group">
                  <label htmlFor="employment_status">Employment Status</label>
                  <select
                    id="employment_status"
                    name="employment_status"
                    value={formData.employment_status}
                    onChange={handleInputChange}
                  >
                    {employmentStatusOptions.map(option => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              
              <div className="form-group">
                <label htmlFor="employer_name">Employer Name</label>
                <input
                  type="text"
                  id="employer_name"
                  name="employer_name"
                  value={formData.employer_name}
                  onChange={handleInputChange}
                  placeholder="Enter employer name"
                />
              </div>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="annual_income_range">Annual Income Range</label>
                  <input
                    type="text"
                    id="annual_income_range"
                    name="annual_income_range"
                    value={formData.annual_income_range}
                    onChange={handleInputChange}
                    placeholder="e.g., £65,000 - £85,000"
                  />
                </div>
                
                <div className="form-group">
                  <label htmlFor="source_of_wealth">Source of Wealth</label>
                  <input
                    type="text"
                    id="source_of_wealth"
                    name="source_of_wealth"
                    value={formData.source_of_wealth}
                    onChange={handleInputChange}
                    placeholder="e.g., Employment, Business, Investments"
                  />
                </div>
              </div>
              
              <div className="form-group">
                <div className="checkbox-container">
                  <label className="checkbox-label pep-checkbox">
                    <input
                      type="checkbox"
                      name="is_pep"
                      checked={formData.is_pep}
                      onChange={handleInputChange}
                    />
                    <span className="checkbox-text">
                      <strong>Politically Exposed Person (PEP)</strong>
                      <br />
                      <small>I am, or have been in the past 12 months, a politically exposed person, or a family member/close associate of a PEP</small>
                    </span>
                  </label>
                </div>
              </div>
            </div>
          )}

          {errors.submit && (
            <div className="error-banner">
              {errors.submit}
            </div>
          )}

          {!success && (
            <div className="modal-footer">
              {step > 1 && (
              <button
                type="button"
                className="btn-secondary"
                onClick={(e) => {
                  e.preventDefault(); // Prevent any form submission
                  e.stopPropagation(); // Stop event bubbling
                  console.log(`🔘 CustomerModal: Previous button clicked on step ${step}`);
                  handlePrevious();
                }}
                disabled={loading}
              >
                Previous
              </button>
            )}
            
            {step < 4 ? (
              <button
                type="button"
                className="btn-primary"
                onClick={(e) => {
                  e.preventDefault(); // Prevent any form submission
                  e.stopPropagation(); // Stop event bubbling
                  console.log(`🔘 CustomerModal: Next button clicked on step ${step}`);
                  handleNext();
                }}
                disabled={loading}
              >
                Next
              </button>
            ) : (
              <button
                type="submit"
                className="btn-primary"
                disabled={loading}
                onClick={() => {
                  console.log('🔘 CustomerModal: CREATE CUSTOMER button clicked - this should trigger form submission');
                }}
              >
                {loading ? (
                  <>
                    <span className="spinner"></span>
                    Creating Customer...
                  </>
                ) : (
                  'Create Customer & Trigger KYC'
                )}
              </button>
            )}
            </div>
          )}
        </form>
      </div>

      <style>{`
        .modal-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.7);
          display: flex;
          justify-content: center;
          align-items: center;
          z-index: 1000;
          padding: 20px;
        }

        .modal-content {
          background: white;
          border-radius: 12px;
          width: 100%;
          max-width: 700px;
          max-height: 90vh;
          overflow-y: auto;
          box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }

        .modal-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 24px;
          border-bottom: 2px solid #e9ecef;
          background: #f8f9fa;
          border-radius: 12px 12px 0 0;
        }

        .header-buttons {
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .generate-data-btn {
          background: #990F3D;
          color: white;
          border: none;
          padding: 8px 16px;
          border-radius: 6px;
          cursor: pointer;
          font-size: 14px;
          font-weight: 600;
          transition: all 0.3s ease;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .generate-data-btn:hover:not(:disabled) {
          background: #7a0c31;
          transform: translateY(-1px);
        }

        .generate-data-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .modal-header h2 {
          margin: 0;
          color: #333;
          font-size: 24px;
          font-weight: 600;
        }

        .close-btn {
          background: #dc3545;
          color: white;
          border: none;
          border-radius: 50%;
          width: 32px;
          height: 32px;
          cursor: pointer;
          font-size: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.3s ease;
        }

        .close-btn:hover:not(:disabled) {
          background: #c82333;
          transform: scale(1.1);
        }

        .close-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
          transform: none;
        }

        .progress-bar {
          padding: 20px 24px;
          border-bottom: 1px solid #e9ecef;
        }

        .progress-container {
          display: flex;
          justify-content: space-between;
          align-items: center;
          position: relative;
        }

        .progress-container::before {
          content: '';
          position: absolute;
          top: 15px;
          left: 40px;
          right: 40px;
          height: 2px;
          background: #e9ecef;
          z-index: 0;
        }

        .progress-step {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 8px;
          position: relative;
          z-index: 1;
        }

        .step-number {
          width: 32px;
          height: 32px;
          border-radius: 50%;
          background: #e9ecef;
          color: #6c757d;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 600;
          font-size: 14px;
          transition: all 0.3s ease;
        }

        .progress-step.active .step-number {
          background: #28a745;
          color: white;
        }

        .step-label {
          font-size: 12px;
          color: #6c757d;
          font-weight: 500;
          text-align: center;
        }

        .progress-step.active .step-label {
          color: #28a745;
          font-weight: 600;
        }

        .form-step {
          padding: 24px;
        }

        .form-step h3 {
          margin: 0 0 20px 0;
          color: #333;
          font-size: 20px;
          font-weight: 600;
          padding-bottom: 10px;
          border-bottom: 2px solid #28a745;
        }

        .form-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 20px;
          margin-bottom: 20px;
        }

        .form-group {
          display: flex;
          flex-direction: column;
          gap: 6px;
        }

        .form-group label {
          font-weight: 600;
          color: #495057;
          font-size: 14px;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
          padding: 12px;
          border: 2px solid #e9ecef;
          border-radius: 6px;
          font-size: 14px;
          transition: border-color 0.3s ease;
          background: white;
        }

        .form-group input:focus,
        .form-group select:focus,
        .form-group textarea:focus {
          outline: none;
          border-color: #28a745;
          box-shadow: 0 0 0 3px rgba(40, 167, 69, 0.1);
        }

        .form-group input.error,
        .form-group select.error {
          border-color: #dc3545;
          box-shadow: 0 0 0 3px rgba(220, 53, 69, 0.1);
        }

        .error-text {
          color: #dc3545;
          font-size: 12px;
          font-weight: 500;
        }

        .checkbox-group {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
          gap: 12px;
          margin-top: 8px;
        }

        .checkbox-label {
          display: flex;
          align-items: center;
          gap: 8px;
          cursor: pointer;
          padding: 8px;
          border-radius: 6px;
          transition: background-color 0.3s ease;
        }

        .checkbox-label:hover {
          background: #f8f9fa;
        }

        .checkbox-label input[type="checkbox"] {
          width: 16px;
          height: 16px;
          margin: 0;
        }

        .checkbox-text {
          font-size: 14px;
          color: #495057;
        }

        .checkbox-container {
          margin: 16px 0;
        }

        .pep-checkbox {
          background: #fff3cd;
          border: 2px solid #ffc107;
          border-radius: 8px;
          padding: 16px;
        }

        .pep-checkbox .checkbox-text {
          margin-left: 8px;
        }

        .pep-checkbox small {
          color: #856404;
          line-height: 1.4;
        }

        .error-banner {
          background: #f8d7da;
          border: 1px solid #f5c6cb;
          color: #721c24;
          padding: 12px 16px;
          border-radius: 6px;
          margin: 16px 24px;
          font-size: 14px;
        }

        .success-message {
          padding: 40px 24px;
          text-align: center;
          background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
          margin: 0;
          min-height: 300px;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .success-content {
          max-width: 400px;
        }

        .success-icon {
          font-size: 4rem;
          margin-bottom: 20px;
          animation: bounce 0.6s ease-out;
        }

        .success-message h3 {
          color: #155724;
          font-size: 24px;
          font-weight: 700;
          margin: 0 0 12px 0;
        }

        .success-message p {
          color: #155724;
          font-size: 16px;
          margin: 8px 0;
          line-height: 1.5;
        }

        .success-details {
          background: rgba(21, 87, 36, 0.1);
          border-radius: 8px;
          padding: 16px;
          margin-top: 20px;
          border: 1px solid rgba(21, 87, 36, 0.2);
        }

        .success-details p {
          margin: 4px 0;
          font-size: 14px;
        }

        @keyframes bounce {
          0%, 20%, 50%, 80%, 100% {
            transform: translateY(0);
          }
          40% {
            transform: translateY(-10px);
          }
          60% {
            transform: translateY(-5px);
          }
        }

        .modal-footer {
          padding: 20px 24px;
          border-top: 1px solid #e9ecef;
          display: flex;
          justify-content: flex-end;
          gap: 12px;
          background: #f8f9fa;
          border-radius: 0 0 12px 12px;
        }

        .btn-primary,
        .btn-secondary {
          padding: 12px 24px;
          font-size: 14px;
          font-weight: 600;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.3s ease;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .btn-primary {
          background: #28a745;
          color: white;
        }

        .btn-primary:hover:not(:disabled) {
          background: #218838;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(40, 167, 69, 0.4);
        }

        .btn-secondary {
          background: #6c757d;
          color: white;
        }

        .btn-secondary:hover:not(:disabled) {
          background: #5a6268;
        }

        .btn-primary:disabled,
        .btn-secondary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .spinner {
          width: 14px;
          height: 14px;
          border: 2px solid transparent;
          border-top: 2px solid currentColor;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        .spinner-small {
          width: 12px;
          height: 12px;
          border: 2px solid transparent;
          border-top: 2px solid currentColor;
          border-radius: 50%;
          animation: spin 1s linear infinite;
          display: inline-block;
          margin-right: 6px;
        }

        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }

        @media (max-width: 768px) {
          .modal-content {
            margin: 10px;
            max-height: calc(100vh - 20px);
          }

          .form-row {
            grid-template-columns: 1fr;
          }

          .checkbox-group {
            grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
          }
        }
      `}</style>
      </div>

      {showRiskSelector && (
        <div className="risk-selector-overlay">
          <div className="risk-selector-popup">
            <div className="risk-selector-header">
              <h3>🎯 Select Risk Level for Test Data</h3>
              <button 
                type="button" 
                className="risk-close-btn" 
                onClick={() => setShowRiskSelector(false)}
                disabled={generatingData}
              >
                ✕
              </button>
            </div>
            
            <div className="risk-options">
              <div 
                className="risk-option low"
                onClick={() => !generatingData && handleRiskLevelSelect('low')}
              >
                <div className="risk-icon">🟢</div>
                <div className="risk-details">
                  <h4>Low Risk Customer</h4>
                  <p>Standard employment, modest income (£25K-£65K)</p>
                  <p>Trading volume: £1K-£5K monthly</p>
                  <p>Workflow: Standard onboarding only</p>
                  <small>Examples: Teacher, Nurse, IT Support</small>
                </div>
              </div>
              
              <div 
                className="risk-option medium"
                onClick={() => !generatingData && handleRiskLevelSelect('medium')}
              >
                <div className="risk-icon">🟡</div>
                <div className="risk-details">
                  <h4>Medium Risk Customer</h4>
                  <p>Professional career, good income (£65K-£150K)</p>
                  <p>Trading volume: £5K-£25K monthly</p>
                  <p>Workflow: Enhanced due diligence</p>
                  <small>Examples: Manager, Doctor, Lawyer</small>
                </div>
              </div>
              
              <div 
                className="risk-option high"
                onClick={() => !generatingData && handleRiskLevelSelect('high')}
              >
                <div className="risk-icon">🔴</div>
                <div className="risk-details">
                  <h4>High Risk Customer</h4>
                  <p>Senior positions, high income (£150K+)</p>
                  <p>Trading volume: £25K-£500K+ monthly</p>
                  <p>Workflow: Full investigation required</p>
                  <small>Examples: Government Official, Senior Executive</small>
                </div>
              </div>
            </div>
            
            {generatingData && (
              <div className="generating-overlay">
                <div className="generating-message">
                  <span className="spinner"></span>
                  <p>Generating customer data...</p>
                </div>
              </div>
            )}
          </div>

          <style>{`
            .risk-selector-overlay {
              position: fixed;
              top: 0;
              left: 0;
              right: 0;
              bottom: 0;
              background: rgba(0, 0, 0, 0.8);
              display: flex;
              justify-content: center;
              align-items: center;
              z-index: 2000;
              padding: 20px;
            }

            .risk-selector-popup {
              background: white;
              border-radius: 16px;
              width: 100%;
              max-width: 800px;
              max-height: 90vh;
              overflow-y: auto;
              box-shadow: 0 25px 80px rgba(0, 0, 0, 0.4);
              position: relative;
            }

            .risk-selector-header {
              display: flex;
              justify-content: space-between;
              align-items: center;
              padding: 24px;
              border-bottom: 2px solid #e9ecef;
              background: #f8f9fa;
              border-radius: 16px 16px 0 0;
            }

            .risk-selector-header h3 {
              margin: 0;
              color: #333;
              font-size: 20px;
              font-weight: 700;
            }

            .risk-close-btn {
              background: #dc3545;
              color: white;
              border: none;
              border-radius: 50%;
              width: 32px;
              height: 32px;
              cursor: pointer;
              font-size: 16px;
              display: flex;
              align-items: center;
              justify-content: center;
              transition: all 0.3s ease;
            }

            .risk-close-btn:hover:not(:disabled) {
              background: #c82333;
              transform: scale(1.1);
            }

            .risk-close-btn:disabled {
              opacity: 0.5;
              cursor: not-allowed;
              transform: none;
            }

            .risk-options {
              padding: 24px;
              display: flex;
              flex-direction: column;
              gap: 16px;
            }

            .risk-option {
              display: flex;
              align-items: flex-start;
              gap: 16px;
              padding: 20px;
              border: 3px solid transparent;
              border-radius: 12px;
              cursor: pointer;
              transition: all 0.3s ease;
              background: #f8f9fa;
            }

            .risk-option:hover {
              transform: translateY(-2px);
              box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
            }

            .risk-option.low {
              border-color: #28a745;
            }

            .risk-option.low:hover {
              background: rgba(40, 167, 69, 0.05);
              border-color: #1e7e34;
            }

            .risk-option.medium {
              border-color: #ffc107;
            }

            .risk-option.medium:hover {
              background: rgba(255, 193, 7, 0.05);
              border-color: #e0a800;
            }

            .risk-option.high {
              border-color: #dc3545;
            }

            .risk-option.high:hover {
              background: rgba(220, 53, 69, 0.05);
              border-color: #c82333;
            }

            .risk-icon {
              font-size: 2rem;
              flex-shrink: 0;
              margin-top: 4px;
            }

            .risk-details h4 {
              margin: 0 0 8px 0;
              font-size: 18px;
              font-weight: 700;
              color: #333;
            }

            .risk-details p {
              margin: 4px 0;
              font-size: 14px;
              color: #495057;
              line-height: 1.4;
            }

            .risk-details small {
              color: #6c757d;
              font-style: italic;
              font-size: 12px;
            }

            .generating-overlay {
              position: absolute;
              top: 0;
              left: 0;
              right: 0;
              bottom: 0;
              background: rgba(255, 255, 255, 0.95);
              display: flex;
              justify-content: center;
              align-items: center;
              border-radius: 16px;
            }

            .generating-message {
              display: flex;
              flex-direction: column;
              align-items: center;
              gap: 16px;
            }

            .generating-message .spinner {
              width: 40px;
              height: 40px;
              border: 4px solid transparent;
              border-top: 4px solid #990F3D;
              border-radius: 50%;
              animation: spin 1s linear infinite;
            }

            .generating-message p {
              font-size: 18px;
              font-weight: 600;
              color: #333;
              margin: 0;
            }

            @media (max-width: 768px) {
              .risk-selector-popup {
                margin: 10px;
                max-height: calc(100vh - 20px);
              }

              .risk-option {
                flex-direction: column;
                text-align: center;
              }

              .risk-icon {
                margin-top: 0;
              }
            }
          `}</style>
        </div>
      )}
    </>
  );
};

export default CustomerRegistrationModal;