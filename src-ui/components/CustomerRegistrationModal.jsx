import React, { useState } from 'react';
import axios from 'axios';

const CustomerRegistrationModal = ({ isOpen, onClose, onCustomerCreated }) => {
  const [formData, setFormData] = useState({
    // Core identifiers
    customer_type: 'individual',
    compliance_risk_level: 'low',
    
    // Personal information (individuals)
    first_name: '',
    middle_name: '',
    last_name: '',
    date_of_birth: '',
    gender: '',
    nationality: '',
    place_of_birth: '',
    
    // Corporate information
    company_name: '',
    incorporation_date: '',
    jurisdiction_of_incorporation: '',
    company_registration_number: '',
    nature_of_business: '',
    entity_type: '',
    other_countries_business_transacted: '',

    // Corporate structure
    primary_contact_name: '',
    primary_contact_position: '',
    primary_contact_nationality: '',
    directors_list: '',
    shareholders_list: '',
    has_kyc_procedures: false,
    has_aml_procedures: false,
    
    // Contact information (required)
    email: '',
    phone: '',
    phone_secondary: '',
    address_line1: '',
    address_line2: '',
    city: '',
    postal_code: '',
    country: 'GBR',
    
    // Mailing address
    mailing_same_as_primary: true,
    mailing_address_line1: '',
    mailing_address_line2: '',
    mailing_city: '',
    mailing_postal_code: '',
    mailing_country: '',
    
    // Employment & financial
    occupation: '',
    employer_name: '',
    employer_address: '',
    employment_status: '',
    annual_income: '',
    source_of_wealth: '',
    source_of_funds: '',
    
    // Trading profile
    trading_experience: '',
    investment_objectives: '',
    storage_preferences: '',
    expected_trading_frequency: '',
    expected_monthly_volume: '',
    annual_trading_limit: '',
    single_transaction_limit: '',
    
    // Communication preferences
    communication_method: 'email',
    marketing_consent: false,
    price_alert_consent: true,
    
    // PEP status
    is_pep: false,
    
    // Account management (read-only fields for step 7)
    account_status: 'pending',
    account_open_date: '',
    kyc_status: 'pending',
    identity_verified: false,
    address_verified: false,
    source_verification_status: 'pending',
    sanctions_screened: false,
    watchlist_screened: false,
    adverse_media_screened: false,
    edd_completed: false,
    
    // Enhanced Due Diligence (EDD) fields
    edd_notarized_documents_required: false,
    edd_labor_contract_required: false,
    edd_wage_slips_required: false,
    edd_quarterly_funds_proof_required: false,
    edd_ubo_interviews_completed: false,
    edd_character_references_obtained: false,
    edd_professional_references_obtained: false,
    compliance_status: 'pending',
    compliance_notes: ''
  });

  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [step, setStep] = useState(1);
  const [pdfUploading, setPdfUploading] = useState(false);
  const [documentUploads, setDocumentUploads] = useState({
    proof_of_name: null,
    proof_of_address: null,
    pdf_form: null
  });

  // Get visible fields based on compliance risk level and customer type
  const getVisibleFields = (riskLevel, customerType) => {
    const baseFields = [
      'first_name', 'last_name', 'email', 'phone',
      'address_line1', 'city', 'postal_code', 'country',
      'trading_experience', 'expected_monthly_volume',
      // Always show basic employment fields for individuals
      'occupation', 'employment_status', 'annual_income'
    ];

    const standardFields = [
      'middle_name', 'date_of_birth', 'gender', 'nationality',
      'phone_secondary', 'address_line2',
      'employer_name', 'source_of_wealth',
      'investment_objectives', 'storage_preferences',
      'expected_trading_frequency', 'annual_trading_limit'
    ];
    
    const comprehensiveFields = [
      'place_of_birth', 'employer_address', 'source_of_funds',
      'single_transaction_limit', 'is_pep',
      'marketing_consent', 'price_alert_consent'
    ];

    let visibleFields = [...baseFields];
    
    if (riskLevel === 'medium' || riskLevel === 'high') {
      visibleFields = [...visibleFields, ...standardFields];
    }
    
    if (riskLevel === 'high') {
      visibleFields = [...visibleFields, ...comprehensiveFields];
    }

    // Add corporate fields if needed
    if (customerType === 'corporate') {
      visibleFields = visibleFields.filter(f => !['first_name', 'last_name', 'date_of_birth', 'gender', 'place_of_birth'].includes(f));
      visibleFields.push(
        'company_name', 'incorporation_date', 'jurisdiction_of_incorporation', 'company_registration_number',
        'nature_of_business', 'entity_type', 'other_countries_business_transacted',
        'primary_contact_name', 'primary_contact_position', 'primary_contact_nationality',
        'directors_list', 'shareholders_list', 'has_kyc_procedures', 'has_aml_procedures'
      );
    }

    return visibleFields;
  };

  const isFieldVisible = (fieldName) => {
    const visibleFields = getVisibleFields(formData.compliance_risk_level, formData.customer_type);
    return visibleFields.includes(fieldName);
  };

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    if (type === 'checkbox') {
      setFormData({ ...formData, [name]: checked });
    } else {
      setFormData({ ...formData, [name]: value });
    }
    
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors({ ...errors, [name]: '' });
    }
  };

  const handleGenerateTestData = async () => {
    try {
      setLoading(true);
      
      // Generate test data using the current compliance risk level and customer type
      const request = {
        customer_type: formData.customer_type,
        risk_profile: formData.compliance_risk_level,
        country: 'GBR',
        existing_emails: []
      };

      console.log('🎲 CustomerRegistrationModal_New: Submitting generate request');
      console.log('📤 Request payload:', JSON.stringify(request, null, 2));
      
      const response = await axios.post('/api/dev/kyc/generate-customer', request);
      
      console.log('🎲 CustomerRegistrationModal_New: Generate Test Data Response');
      console.log('📊 Raw API Response:', response.data);
      
      if (response.data.success) {
        const generatedData = response.data.customer_data;
        
        console.log('📦 Generated Customer Data:', generatedData);
        console.log('🏷️ Response Metadata:', response.data.metadata);
        
        // Log specific field details for debugging
        console.log('🔍 Field Analysis:');
        console.log('   └─ trading_experience:', generatedData.trading_experience);
        console.log('   └─ expected_trading_frequency:', generatedData.expected_trading_frequency, typeof generatedData.expected_trading_frequency);
        console.log('   └─ customer_type:', generatedData.customer_type);
        console.log('   └─ compliance_risk_level:', generatedData.compliance_risk_level);
        console.log('   └─ expected_monthly_volume:', generatedData.expected_monthly_volume);
        
        // Update form with generated data, preserving the current customer_type and compliance_risk_level
        const updatedFormData = {
          ...generatedData,
          customer_type: formData.customer_type,  // Keep current selection
          compliance_risk_level: formData.compliance_risk_level  // Keep current selection
        };
        
        console.log('🔄 Final Form Data to Set:', updatedFormData);
        
        setFormData(updatedFormData);
        
        // Show success message briefly
        const successMsg = `✅ Generated ${generatedData.customer_type} customer: ${generatedData.first_name || generatedData.company_name}`;
        console.log(successMsg);
        
        // Clear any existing errors
        setErrors({});
        
      } else {
        console.error('❌ Generate customer failed:', response.data);
        setErrors({ submit: 'Failed to generate test data. Please try again.' });
      }
    } catch (error) {
      console.error('❌ CustomerRegistrationModal_New: Error generating test data');
      console.error('📋 Error Details:');
      console.error('   Status:', error.response?.status);
      console.error('   Status Text:', error.response?.statusText);
      console.error('   Response Data:', error.response?.data);
      console.error('   Full Error:', error);
      setErrors({ submit: 'Failed to generate test data. Please try again.' });
    }
    
    setLoading(false);
  };

  const handlePDFUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    try {
      setPdfUploading(true);

      console.log('📄 CustomerRegistrationModal: Starting PDF upload');
      console.log('📄 File details:', {
        name: file.name,
        size: file.size,
        type: file.type
      });

      // Create FormData for file upload
      const formData_upload = new FormData();
      formData_upload.append('file', file);
      formData_upload.append('customer_type', formData.customer_type);

      console.log('📤 CustomerRegistrationModal: Uploading PDF to API');

      const response = await axios.post('/api/customers/extract-pdf', formData_upload, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      console.log('📄 CustomerRegistrationModal: PDF Upload Response');
      console.log('📊 Raw API Response:', response.data);

      if (response.data.success) {
        const { mapped_fields, detected_customer_type, field_count } = response.data;

        console.log('📦 PDF Extracted Data:', mapped_fields);
        console.log('🔍 Detected customer type:', detected_customer_type);
        console.log('📊 Field count:', field_count);

        // Update form with extracted data, preserving current selections
        const updatedFormData = {
          ...formData,
          ...mapped_fields,
          customer_type: formData.customer_type, // Keep current selection
          compliance_risk_level: formData.compliance_risk_level // Keep current selection
        };

        console.log('🔄 Final Form Data to Set:', updatedFormData);

        setFormData(updatedFormData);

        // Add the PDF file to document uploads to show it as uploaded
        setDocumentUploads(prev => ({
          ...prev,
          pdf_form: file
        }));

        // Show success message
        const successMsg = `✅ PDF processed: ${field_count} fields extracted`;
        console.log(successMsg);

        // Clear any existing errors
        setErrors({});

      } else {
        console.error('❌ PDF extraction failed:', response.data);
        setErrors({ submit: 'Failed to process PDF. Please try again.' });
      }
    } catch (error) {
      console.error('❌ CustomerRegistrationModal: Error uploading PDF');
      console.error('📋 Error Details:');
      console.error('   Status:', error.response?.status);
      console.error('   Status Text:', error.response?.statusText);
      console.error('   Response Data:', error.response?.data);
      console.error('   Full Error:', error);

      let errorMessage = 'Failed to process PDF. Please try again.';
      if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      }

      setErrors({ submit: errorMessage });
    }

    setPdfUploading(false);
    // Clear the file input
    event.target.value = '';
  };

  const handleDocumentUpload = async (event, documentType) => {
    const file = event.target.files[0];
    if (!file) return;

    try {
      console.log(`📄 CustomerRegistrationModal: Starting ${documentType} upload`);
      console.log('📄 File details:', {
        name: file.name,
        size: file.size,
        type: file.type,
        documentType: documentType
      });

      // Store the file for later submission with the form
      setDocumentUploads(prev => ({
        ...prev,
        [documentType]: file
      }));

      console.log(`✅ ${documentType} file prepared for upload: ${file.name}`);

    } catch (error) {
      console.error(`❌ CustomerRegistrationModal: Error preparing ${documentType} upload`, error);
      setErrors({
        ...errors,
        [documentType]: `Failed to prepare ${documentType.replace('_', ' ')} for upload. Please try again.`
      });
    }

    // Clear the file input
    event.target.value = '';
  };

  const validateStep = (stepNumber) => {
    const newErrors = {};

    switch (stepNumber) {
      case 1: // Setup
        if (!formData.customer_type) newErrors.customer_type = 'Customer type is required';
        if (!formData.compliance_risk_level) newErrors.compliance_risk_level = 'Risk level is required';
        break;

      case 2: // Personal/Company
        // No required fields for demo - all optional
        break;

      case 3: // Contact
        if (!formData.email?.trim()) newErrors.email = 'Email is required';
        if (formData.email && !/\S+@\S+\.\S+/.test(formData.email)) {
          newErrors.email = 'Please enter a valid email address';
        }
        break;

      case 4: // Address
        // All address fields are optional for demo
        break;

      case 5: // Trading
        // All trading fields are optional for demo
        break;

      case 6: // Employment
        // All employment fields are optional for demo
        break;

      case 7: // KYC Status
        // Read-only step, no validation needed
        break;
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNext = () => {
    if (validateStep(step)) {
      setStep(step + 1);
    }
  };

  const handlePrevious = () => {
    setStep(step - 1);
  };

  const handleClose = () => {
    if (loading) return;
    onClose();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateStep(step)) {
      return;
    }
    
    setLoading(true);
    
    try {
      // Prepare data for API
      const apiData = {
        ...formData,
        expected_monthly_volume: formData.expected_monthly_volume ? parseFloat(formData.expected_monthly_volume) : null,
        annual_trading_limit: formData.annual_trading_limit ? parseFloat(formData.annual_trading_limit) : null,
        single_transaction_limit: formData.single_transaction_limit ? parseFloat(formData.single_transaction_limit) : null,
        expected_trading_frequency: formData.expected_trading_frequency ? parseInt(formData.expected_trading_frequency) : null
      };

      // Log the data being sent to help debug issues
      console.log('🚀 CustomerRegistrationModal_New: Submitting customer data');
      console.log('📊 Form Data Summary:');
      console.log(`   Customer Type: ${apiData.customer_type}`);
      console.log(`   Name: ${apiData.customer_type === 'individual' ? `${apiData.first_name} ${apiData.last_name}` : apiData.company_name}`);
      console.log(`   Email: ${apiData.email}`);
      console.log(`   Risk Level: ${apiData.compliance_risk_level}`);
      console.log('📝 Complete API payload:');
      console.log(JSON.stringify(apiData, null, 2));
      
      // Check for potentially long values that might cause database errors
      const longFields = [];
      Object.entries(apiData).forEach(([key, value]) => {
        if (typeof value === 'string' && value.length > 50) {
          longFields.push(`${key}: ${value.length} chars`);
        }
      });
      
      if (longFields.length > 0) {
        console.warn('⚠️ Fields longer than 50 characters (may cause database errors):');
        longFields.forEach(field => console.warn(`   ${field}`));
      }

      // Check if we have any document uploads
      const hasDocuments = Object.values(documentUploads).some(file => file !== null);

      let response;
      if (hasDocuments) {
        // Create FormData for multipart upload
        const formData_multipart = new FormData();

        // Add all form fields as JSON
        formData_multipart.append('customer_data', JSON.stringify(apiData));

        // Add document files
        Object.entries(documentUploads).forEach(([key, file]) => {
          if (file) {
            formData_multipart.append(key, file);
            console.log(`📎 Adding ${key} file: ${file.name}`);
          }
        });

        console.log('📤 Sending multipart request with documents');
        response = await axios.post('/api/customers/create', formData_multipart, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        });
      } else {
        // Regular JSON submission
        response = await axios.post('/api/customers/create', apiData);
      }
      
      console.log('✅ CustomerRegistrationModal_New: Customer creation response:', response.data);
      console.log('📋 COMPLETE API RESPONSE ANALYSIS:');
      console.log('📊 Response Keys:', Object.keys(response.data));
      console.log('👤 Customer Data:', response.data.customer);
      console.log('🔄 KYC Workflow Triggered:', response.data.kyc_workflow_triggered);
      console.log('📈 KYC Workflow Result Keys:', response.data.kyc_workflow_result ? Object.keys(response.data.kyc_workflow_result) : 'None');
      
      // Dump complete customer data with all key-value pairs
      console.log('📝 COMPLETE CUSTOMER DATA DUMP (All Key-Value Pairs):');
      if (response.data.customer) {
        Object.entries(response.data.customer).forEach(([key, value]) => {
          console.log(`   ${key}: ${JSON.stringify(value)}`);
        });
      }
      
      // Dump KYC workflow result if available
      if (response.data.kyc_workflow_result) {
        console.log('🏛️ COMPLETE KYC WORKFLOW RESULT DUMP:');
        Object.entries(response.data.kyc_workflow_result).forEach(([key, value]) => {
          if (typeof value === 'object' && value !== null) {
            console.log(`   ${key}: ${JSON.stringify(value, null, 2)}`);
          } else {
            console.log(`   ${key}: ${value}`);
          }
        });
      }
      
      if (response.data.success) {
        // Log the complete customer data being passed to parent
        console.log('📤 Passing to parent component:');
        console.log('   customer_id:', response.data.customer_id);
        console.log('   customer_number:', response.data.customer_number);
        console.log('   complete_customer_data available:', !!response.data.customer);
        
        // Notify parent component that customer was created
        onCustomerCreated({
          customer_id: response.data.customer_id,
          customer_number: response.data.customer_number,
          name: formData.customer_type === 'individual' 
            ? `${formData.first_name} ${formData.last_name}`
            : formData.company_name,
          email: formData.email,
          workflow_triggered: response.data.kyc_workflow_triggered,
          complete_customer_data: response.data.customer,  // Pass complete updated customer data
          kyc_workflow_result: response.data.kyc_workflow_result  // Pass complete workflow result
        });
        
        handleClose();
      }
    } catch (error) {
      console.error('❌ CustomerRegistrationModal_New: Error creating customer');
      console.error('📋 Error Details:');
      console.error('   Status:', error.response?.status);
      console.error('   Status Text:', error.response?.statusText);
      console.error('   Response Data:', error.response?.data);
      console.error('   Full Error:', error);
      
      // Show specific error message if available from server
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.message || 
                          'Failed to create customer. Please try again.';
      
      setErrors({ submit: errorMessage });
    }
    
    setLoading(false);
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h2>📝 New Customer Registration</h2>
          <button className="close-btn" onClick={handleClose} disabled={loading}>✕</button>
        </div>

        {/* Progress Steps */}
        <div className="progress-steps">
          <div className="step-container">
            <div className={`step ${step >= 1 ? 'active' : ''}`}>
              <span className="step-number">1</span>
              <span className="step-label">Setup</span>
            </div>
            <div className={`step ${step >= 2 ? 'active' : ''}`}>
              <span className="step-number">2</span>
              <span className="step-label">{formData.customer_type === 'individual' ? 'Personal' : 'Company'}</span>
            </div>
            <div className={`step ${step >= 3 ? 'active' : ''}`}>
              <span className="step-number">3</span>
              <span className="step-label">Contact</span>
            </div>
            <div className={`step ${step >= 4 ? 'active' : ''}`}>
              <span className="step-number">4</span>
              <span className="step-label">Address</span>
            </div>
            <div className={`step ${step >= 5 ? 'active' : ''}`}>
              <span className="step-number">5</span>
              <span className="step-label">Trading</span>
            </div>
            <div className={`step ${step >= 6 ? 'active' : ''}`}>
              <span className="step-number">6</span>
              <span className="step-label">{formData.customer_type === 'individual' ? 'Employment' : 'Business'}</span>
            </div>
            <div className={`step ${step >= 7 ? 'active' : ''}`}>
              <span className="step-number">7</span>
              <span className="step-label">KYC Status</span>
            </div>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          {/* STEP 1: Setup & Compliance */}
          {step === 1 && (
            <div className="form-step">
              <h3>Setup & Compliance</h3>
              
              <div className="form-group">
                <label htmlFor="customer_type">Customer Type *</label>
                <div className="radio-group">
                  <label className="radio-label">
                    <input
                      type="radio"
                      name="customer_type"
                      value="individual"
                      checked={formData.customer_type === 'individual'}
                      onChange={handleInputChange}
                    />
                    👤 Individual Customer
                  </label>
                  <label className="radio-label">
                    <input
                      type="radio"
                      name="customer_type"
                      value="corporate"
                      checked={formData.customer_type === 'corporate'}
                      onChange={handleInputChange}
                    />
                    🏢 Corporate Customer
                  </label>
                </div>
                {errors.customer_type && <span className="error-text">{errors.customer_type}</span>}
              </div>

              <div className="form-group">
                <label htmlFor="compliance_risk_level">Compliance Risk Level *</label>
                <select
                  id="compliance_risk_level"
                  name="compliance_risk_level"
                  value={formData.compliance_risk_level}
                  onChange={handleInputChange}
                  className={errors.compliance_risk_level ? 'error' : ''}
                >
                  <option value="low">Low Risk - Basic KYC</option>
                  <option value="high">High Risk - Enhanced KYC</option>
                </select>
                {errors.compliance_risk_level && <span className="error-text">{errors.compliance_risk_level}</span>}
                <small className="field-help">
                  📊 {formData.compliance_risk_level === 'low' ? 'Basic KYC - essential information only' : 
                       'Enhanced KYC - comprehensive due diligence including PEP screening'}
                </small>
              </div>

              <div className="quick-actions-section">
                <div className="action-boxes-grid">
                  {/* Test Data Box */}
                  <div className="action-box" onClick={handleGenerateTestData} disabled={loading || pdfUploading}>
                    <div className="action-icon">
                      {loading ? <div className="spinner"></div> : <span className="plus-icon">🎲</span>}
                    </div>
                    <div className="action-text">
                      <h4>{loading ? 'Generating...' : 'Test Data'}</h4>
                      <p>Generate sample customer</p>
                    </div>
                  </div>

                  {/* PDF Upload Box */}
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={handlePDFUpload}
                    disabled={loading || pdfUploading}
                    style={{ display: 'none' }}
                    id="pdf-upload-input"
                  />
                  <div className={`action-box ${documentUploads.pdf_form ? 'uploaded' : ''}`} onClick={() => document.getElementById('pdf-upload-input').click()} disabled={loading || pdfUploading}>
                    <div className="action-icon">
                      {pdfUploading ? <div className="spinner"></div> : <span className="plus-icon">{documentUploads.pdf_form ? '✓' : '+'}</span>}
                    </div>
                    <div className="action-text">
                      <h4>{pdfUploading ? 'Processing...' : documentUploads.pdf_form ? 'Onboarding Form Added' : 'Upload Onboarding Form'}</h4>
                      <p>{documentUploads.pdf_form ? documentUploads.pdf_form.name.substring(0, 15) + '...' : 'Customer application form'}</p>
                    </div>
                  </div>

                  {/* Proof of Name Upload Box */}
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.pdf"
                    onChange={(e) => handleDocumentUpload(e, 'proof_of_name')}
                    disabled={loading}
                    style={{ display: 'none' }}
                    id="proof-of-name-upload-input"
                  />
                  <div className={`action-box ${documentUploads.proof_of_name ? 'uploaded' : ''}`} onClick={() => document.getElementById('proof-of-name-upload-input').click()} disabled={loading}>
                    <div className="action-icon">
                      <span className="plus-icon">{documentUploads.proof_of_name ? '✓' : '+'}</span>
                    </div>
                    <div className="action-text">
                      <h4>{documentUploads.proof_of_name ? 'Name Doc Added' : 'Upload Proof of Name'}</h4>
                      <p>{documentUploads.proof_of_name ? documentUploads.proof_of_name.name.substring(0, 15) + '...' : 'Passport, ID card, etc.'}</p>
                    </div>
                  </div>

                  {/* Proof of Address Upload Box */}
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.pdf"
                    onChange={(e) => handleDocumentUpload(e, 'proof_of_address')}
                    disabled={loading}
                    style={{ display: 'none' }}
                    id="proof-of-address-upload-input"
                  />
                  <div className={`action-box ${documentUploads.proof_of_address ? 'uploaded' : ''}`} onClick={() => document.getElementById('proof-of-address-upload-input').click()} disabled={loading}>
                    <div className="action-icon">
                      <span className="plus-icon">{documentUploads.proof_of_address ? '✓' : '+'}</span>
                    </div>
                    <div className="action-text">
                      <h4>{documentUploads.proof_of_address ? 'Address Doc Added' : 'Upload Proof of Address'}</h4>
                      <p>{documentUploads.proof_of_address ? documentUploads.proof_of_address.name.substring(0, 15) + '...' : 'Utility bill, bank statement'}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* STEP 2: Personal/Company Information */}
          {step === 2 && (
            <div className="form-step">
              <h3>{formData.customer_type === 'individual' ? 'Personal Information' : 'Company Information'}</h3>
              
              {/* Individual Customer Fields */}
              {formData.customer_type === 'individual' && (
                <>
                  {isFieldVisible('first_name') && (
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="first_name">First Name</label>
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
                      
                      {isFieldVisible('last_name') && (
                        <div className="form-group">
                          <label htmlFor="last_name">Last Name</label>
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
                      )}
                    </div>
                  )}
                  
                  {isFieldVisible('middle_name') && (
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
                  )}

                  {isFieldVisible('date_of_birth') && (
                    <div className="form-row">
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
                      
                      {isFieldVisible('gender') && (
                        <div className="form-group">
                          <label htmlFor="gender">Gender</label>
                          <select
                            id="gender"
                            name="gender"
                            value={formData.gender}
                            onChange={handleInputChange}
                          >
                            <option value="">Select gender</option>
                            <option value="male">Male</option>
                            <option value="female">Female</option>
                            <option value="other">Other</option>
                            <option value="prefer_not_to_say">Prefer not to say</option>
                          </select>
                        </div>
                      )}
                    </div>
                  )}

                  {isFieldVisible('nationality') && (
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="nationality">Nationality</label>
                        <select
                          id="nationality"
                          name="nationality"
                          value={formData.nationality}
                          onChange={handleInputChange}
                        >
                          <option value="">Select nationality</option>
                          <option value="GBR">British</option>
                          <option value="USA">American</option>
                          <option value="DEU">German</option>
                          <option value="FRA">French</option>
                          <option value="CAN">Canadian</option>
                          <option value="AUS">Australian</option>
                        </select>
                      </div>
                      
                      {isFieldVisible('place_of_birth') && (
                        <div className="form-group">
                          <label htmlFor="place_of_birth">Place of Birth</label>
                          <input
                            type="text"
                            id="place_of_birth"
                            name="place_of_birth"
                            value={formData.place_of_birth}
                            onChange={handleInputChange}
                            placeholder="Enter place of birth"
                          />
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}

              {/* Corporate Customer Fields */}
              {formData.customer_type === 'corporate' && (
                <>
                  <div className="form-group">
                    <label htmlFor="company_name">Company Name</label>
                    <input
                      type="text"
                      id="company_name"
                      name="company_name"
                      value={formData.company_name}
                      onChange={handleInputChange}
                      className={errors.company_name ? 'error' : ''}
                      placeholder="Enter company name"
                    />
                    {errors.company_name && <span className="error-text">{errors.company_name}</span>}
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="incorporation_date">Incorporation Date</label>
                      <input
                        type="date"
                        id="incorporation_date"
                        name="incorporation_date"
                        value={formData.incorporation_date}
                        onChange={handleInputChange}
                      />
                    </div>
                    
                    <div className="form-group">
                      <label htmlFor="jurisdiction_of_incorporation">Jurisdiction</label>
                      <select
                        id="jurisdiction_of_incorporation"
                        name="jurisdiction_of_incorporation"
                        value={formData.jurisdiction_of_incorporation}
                        onChange={handleInputChange}
                      >
                        <option value="">Select jurisdiction</option>
                        <option value="GBR">United Kingdom</option>
                        <option value="USA">United States</option>
                        <option value="DEU">Germany</option>
                        <option value="FRA">France</option>
                        <option value="CHE">Switzerland</option>
                      </select>
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="company_registration_number">Registration Number</label>
                    <input
                      type="text"
                      id="company_registration_number"
                      name="company_registration_number"
                      value={formData.company_registration_number}
                      onChange={handleInputChange}
                      placeholder="Enter company registration number"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="nature_of_business">Nature of Business</label>
                    <textarea
                      id="nature_of_business"
                      name="nature_of_business"
                      value={formData.nature_of_business}
                      onChange={handleInputChange}
                      placeholder="Describe the company's main business activities"
                      rows="3"
                    />
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="entity_type">Entity Type</label>
                      <select
                        id="entity_type"
                        name="entity_type"
                        value={formData.entity_type}
                        onChange={handleInputChange}
                      >
                        <option value="">Select entity type</option>
                        <option value="Limited Company">Limited Company</option>
                        <option value="Publicly Listed Company">Publicly Listed Company</option>
                        <option value="Sole Proprietorship">Sole Proprietorship</option>
                        <option value="Partnership">Partnership</option>
                        <option value="Trust">Trust</option>
                        <option value="Protected Cell Company">Protected Cell Company</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>

                    <div className="form-group">
                      <label htmlFor="other_countries_business_transacted">Other Countries (Business)</label>
                      <input
                        type="text"
                        id="other_countries_business_transacted"
                        name="other_countries_business_transacted"
                        value={formData.other_countries_business_transacted}
                        onChange={handleInputChange}
                        placeholder="Countries where business is conducted (or N/A)"
                      />
                    </div>
                  </div>

                  {/* Corporate Structure Section */}
                  <div className="form-section">
                    <h4>Corporate Structure</h4>

                    {/* Primary Contact Person */}
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="primary_contact_name">Primary Contact Name</label>
                        <input
                          type="text"
                          id="primary_contact_name"
                          name="primary_contact_name"
                          value={formData.primary_contact_name}
                          onChange={handleInputChange}
                          placeholder="Name of main company contact"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="primary_contact_position">Position/Title</label>
                        <input
                          type="text"
                          id="primary_contact_position"
                          name="primary_contact_position"
                          value={formData.primary_contact_position}
                          onChange={handleInputChange}
                          placeholder="CEO, Director, etc."
                        />
                      </div>
                    </div>

                    <div className="form-group">
                      <label htmlFor="primary_contact_nationality">Primary Contact Nationality</label>
                      <input
                        type="text"
                        id="primary_contact_nationality"
                        name="primary_contact_nationality"
                        value={formData.primary_contact_nationality}
                        onChange={handleInputChange}
                        placeholder="Nationality of primary contact"
                      />
                    </div>

                    {/* Directors Information */}
                    <div className="form-group">
                      <label htmlFor="directors_list">Directors</label>
                      <textarea
                        id="directors_list"
                        name="directors_list"
                        value={formData.directors_list}
                        onChange={handleInputChange}
                        placeholder="List of directors (Name, Position, Nationality - one per line)"
                        rows="4"
                      />
                    </div>

                    {/* Shareholders Information */}
                    <div className="form-group">
                      <label htmlFor="shareholders_list">Shareholders</label>
                      <textarea
                        id="shareholders_list"
                        name="shareholders_list"
                        value={formData.shareholders_list}
                        onChange={handleInputChange}
                        placeholder="List of shareholders (Name, Ownership %, Nationality - one per line)"
                        rows="4"
                      />
                    </div>

                    {/* Compliance Information */}
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="has_kyc_procedures">
                          <input
                            type="checkbox"
                            id="has_kyc_procedures"
                            name="has_kyc_procedures"
                            checked={formData.has_kyc_procedures || false}
                            onChange={(e) => setFormData({...formData, has_kyc_procedures: e.target.checked})}
                          />
                          Company has written KYC procedures
                        </label>
                      </div>
                      <div className="form-group">
                        <label htmlFor="has_aml_procedures">
                          <input
                            type="checkbox"
                            id="has_aml_procedures"
                            name="has_aml_procedures"
                            checked={formData.has_aml_procedures || false}
                            onChange={(e) => setFormData({...formData, has_aml_procedures: e.target.checked})}
                          />
                          Company has written AML procedures
                        </label>
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {/* STEP 3: Contact Information */}
          {step === 3 && (
            <div className="form-step">
              <h3>{formData.customer_type === 'individual' ? 'Contact Information' : 'Company Contact Information'}</h3>

              {/* Individual Contact Fields */}
              {formData.customer_type === 'individual' && (
                <>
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

                  {isFieldVisible('phone_secondary') && (
                    <div className="form-group">
                      <label htmlFor="phone_secondary">Secondary Phone</label>
                      <input
                        type="tel"
                        id="phone_secondary"
                        name="phone_secondary"
                        value={formData.phone_secondary}
                        onChange={handleInputChange}
                        placeholder="Enter secondary phone (optional)"
                      />
                    </div>
                  )}
                </>
              )}

              {/* Corporate Contact Fields */}
              {formData.customer_type === 'corporate' && (
                <>
                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="email">Company Email Address *</label>
                      <input
                        type="email"
                        id="email"
                        name="email"
                        value={formData.email}
                        onChange={handleInputChange}
                        className={errors.email ? 'error' : ''}
                        placeholder="Enter company email address"
                      />
                      {errors.email && <span className="error-text">{errors.email}</span>}
                    </div>

                    <div className="form-group">
                      <label htmlFor="phone">Company Phone Number</label>
                      <input
                        type="tel"
                        id="phone"
                        name="phone"
                        value={formData.phone}
                        onChange={handleInputChange}
                        placeholder="Enter company phone number"
                      />
                    </div>
                  </div>

                  {/* Primary Contact Information */}
                  <div className="form-section">
                    <h4>Primary Contact Person</h4>
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="primary_contact_name">Contact Person Name</label>
                        <input
                          type="text"
                          id="primary_contact_name"
                          name="primary_contact_name"
                          value={formData.primary_contact_name}
                          onChange={handleInputChange}
                          placeholder="Name of main company contact"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="primary_contact_position">Position/Title</label>
                        <input
                          type="text"
                          id="primary_contact_position"
                          name="primary_contact_position"
                          value={formData.primary_contact_position}
                          onChange={handleInputChange}
                          placeholder="CEO, Director, etc."
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="primary_contact_email">Contact Person Email</label>
                        <input
                          type="email"
                          id="primary_contact_email"
                          name="primary_contact_email"
                          value={formData.primary_contact_email}
                          onChange={handleInputChange}
                          placeholder="Contact person's email"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="primary_contact_phone">Contact Person Phone</label>
                        <input
                          type="tel"
                          id="primary_contact_phone"
                          name="primary_contact_phone"
                          value={formData.primary_contact_phone}
                          onChange={handleInputChange}
                          placeholder="Contact person's phone"
                        />
                      </div>
                    </div>
                  </div>
                </>
              )}
              {/* Communication Preferences - Common to Both Types */}
              <div className="form-section">
                <h4>Communication Preferences</h4>

                <div className="form-group">
                  <label htmlFor="communication_method">Preferred Communication Method</label>
                  <select
                    id="communication_method"
                    name="communication_method"
                    value={formData.communication_method}
                    onChange={handleInputChange}
                  >
                    <option value="email">📧 Email</option>
                    <option value="phone">📞 Phone</option>
                    <option value="whatsapp">📱 WhatsApp</option>
                    <option value="post">📬 Post</option>
                  </select>
                </div>

                {isFieldVisible('marketing_consent') && (
                  <div className="checkbox-section">
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        name="marketing_consent"
                        checked={formData.marketing_consent}
                        onChange={handleInputChange}
                      />
                      <span className="checkbox-text">I consent to receive marketing communications</span>
                    </label>
                  </div>
                )}

                {isFieldVisible('price_alert_consent') && (
                  <div className="checkbox-section">
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        name="price_alert_consent"
                        checked={formData.price_alert_consent}
                        onChange={handleInputChange}
                      />
                      <span className="checkbox-text">I want to receive price alerts and market updates</span>
                    </label>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* STEP 4: Address Information */}
          {step === 4 && (
            <div className="form-step">
              <h3>{formData.customer_type === 'individual' ? 'Residential Address' : 'Company Address'}</h3>
              
              <div className="form-group">
                <label htmlFor="address_line1">Address Line 1</label>
                <input
                  type="text"
                  id="address_line1"
                  name="address_line1"
                  value={formData.address_line1}
                  onChange={handleInputChange}
                  className={errors.address_line1 ? 'error' : ''}
                  placeholder="Enter street address"
                />
                {errors.address_line1 && <span className="error-text">{errors.address_line1}</span>}
              </div>

              {isFieldVisible('address_line2') && (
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
              )}

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="city">City</label>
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
                    className={errors.postal_code ? 'error' : ''}
                    placeholder="Enter postal code"
                  />
                  {errors.postal_code && <span className="error-text">{errors.postal_code}</span>}
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="country">Country</label>
                <select
                  id="country"
                  name="country"
                  value={formData.country}
                  onChange={handleInputChange}
                  className={errors.country ? 'error' : ''}
                >
                  <option value="">Select country</option>
                  <option value="GBR">🇬🇧 United Kingdom</option>
                  <option value="USA">🇺🇸 United States</option>
                  <option value="CAN">🇨🇦 Canada</option>
                  <option value="DEU">🇩🇪 Germany</option>
                  <option value="FRA">🇫🇷 France</option>
                  <option value="CHE">🇨🇭 Switzerland</option>
                  <option value="AUS">🇦🇺 Australia</option>
                </select>
                {errors.country && <span className="error-text">{errors.country}</span>}
              </div>

              <div className="checkbox-section">
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    name="mailing_same_as_primary"
                    checked={formData.mailing_same_as_primary}
                    onChange={handleInputChange}
                  />
                  <span className="checkbox-text">Mailing address is the same as primary address</span>
                </label>
              </div>

              {!formData.mailing_same_as_primary && (
                <div className="mailing-address-section">
                  <h4>Mailing Address</h4>
                  
                  <div className="form-group">
                    <label htmlFor="mailing_address_line1">Mailing Address Line 1</label>
                    <input
                      type="text"
                      id="mailing_address_line1"
                      name="mailing_address_line1"
                      value={formData.mailing_address_line1}
                      onChange={handleInputChange}
                      placeholder="Enter mailing street address"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="mailing_address_line2">Mailing Address Line 2</label>
                    <input
                      type="text"
                      id="mailing_address_line2"
                      name="mailing_address_line2"
                      value={formData.mailing_address_line2}
                      onChange={handleInputChange}
                      placeholder="Apartment, suite, etc. (optional)"
                    />
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="mailing_city">Mailing City</label>
                      <input
                        type="text"
                        id="mailing_city"
                        name="mailing_city"
                        value={formData.mailing_city}
                        onChange={handleInputChange}
                        placeholder="Enter mailing city"
                      />
                    </div>
                    
                    <div className="form-group">
                      <label htmlFor="mailing_postal_code">Mailing Postal Code</label>
                      <input
                        type="text"
                        id="mailing_postal_code"
                        name="mailing_postal_code"
                        value={formData.mailing_postal_code}
                        onChange={handleInputChange}
                        placeholder="Enter mailing postal code"
                      />
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="mailing_country">Mailing Country</label>
                    <select
                      id="mailing_country"
                      name="mailing_country"
                      value={formData.mailing_country}
                      onChange={handleInputChange}
                    >
                      <option value="">Select mailing country</option>
                      <option value="GBR">🇬🇧 United Kingdom</option>
                      <option value="USA">🇺🇸 United States</option>
                      <option value="CAN">🇨🇦 Canada</option>
                      <option value="DEU">🇩🇪 Germany</option>
                      <option value="FRA">🇫🇷 France</option>
                      <option value="CHE">🇨🇭 Switzerland</option>
                      <option value="AUS">🇦🇺 Australia</option>
                    </select>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* STEP 5: Trading Profile */}
          {step === 5 && (
            <div className="form-step">
              <h3>{formData.customer_type === 'individual' ? 'Personal Trading Profile' : 'Corporate Trading Profile'}</h3>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="trading_experience">Trading Experience</label>
                  <select
                    id="trading_experience"
                    name="trading_experience"
                    value={formData.trading_experience}
                    onChange={handleInputChange}
                    className={errors.trading_experience ? 'error' : ''}
                  >
                    <option value="">Select experience level</option>
                    <option value="novice">Novice (0-1 years)</option>
                    <option value="intermediate">Intermediate (1-3 years)</option>
                    <option value="experienced">Experienced (3-5 years)</option>
                    <option value="professional">Professional (5+ years)</option>
                  </select>
                  {errors.trading_experience && <span className="error-text">{errors.trading_experience}</span>}
                </div>
                
                {isFieldVisible('storage_preferences') && (
                  <div className="form-group">
                    <label htmlFor="storage_preferences">Storage Preferences</label>
                    <select
                      id="storage_preferences"
                      name="storage_preferences"
                      value={formData.storage_preferences}
                      onChange={handleInputChange}
                    >
                      <option value="">Select storage preference</option>
                      <option value="allocated">🏦 Allocated Storage</option>
                      <option value="unallocated">📦 Unallocated Storage</option>
                      <option value="home_delivery">🏠 Home Delivery</option>
                      <option value="vault_storage">🏛️ Vault Storage</option>
                    </select>
                  </div>
                )}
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

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="expected_monthly_volume">Expected Monthly Volume (£)</label>
                  <input
                    type="number"
                    id="expected_monthly_volume"
                    name="expected_monthly_volume"
                    value={formData.expected_monthly_volume}
                    onChange={handleInputChange}
                    placeholder="Enter expected monthly trading volume"
                    min="0"
                    step="100"
                  />
                </div>
                
                {isFieldVisible('expected_trading_frequency') && (
                  <div className="form-group">
                    <label htmlFor="expected_trading_frequency">Expected Trading Frequency (per month)</label>
                    <input
                      type="number"
                      id="expected_trading_frequency"
                      name="expected_trading_frequency"
                      value={formData.expected_trading_frequency}
                      onChange={handleInputChange}
                      placeholder="Number of trades per month"
                      min="0"
                      step="1"
                    />
                  </div>
                )}
              </div>

              {isFieldVisible('annual_trading_limit') && (
                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="annual_trading_limit">Annual Trading Limit (£)</label>
                    <input
                      type="number"
                      id="annual_trading_limit"
                      name="annual_trading_limit"
                      value={formData.annual_trading_limit}
                      onChange={handleInputChange}
                      placeholder="Enter annual trading limit"
                      min="0"
                      step="1000"
                    />
                  </div>
                  
                  {isFieldVisible('single_transaction_limit') && (
                    <div className="form-group">
                      <label htmlFor="single_transaction_limit">Single Transaction Limit (£)</label>
                      <input
                        type="number"
                        id="single_transaction_limit"
                        name="single_transaction_limit"
                        value={formData.single_transaction_limit}
                        onChange={handleInputChange}
                        placeholder="Enter single transaction limit"
                        min="0"
                        step="1000"
                      />
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* STEP 6: Employment & Financial / Corporate Structure */}
          {step === 6 && (
            <div className="form-step">
              <h3>{formData.customer_type === 'individual' ? 'Employment & Financial Information' : 'Corporate Structure & Financial Information'}</h3>

              {/* Individual Fields */}
              {formData.customer_type === 'individual' && (
                <>
                  {isFieldVisible('occupation') && (
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="occupation">Occupation</label>
                        <input
                          type="text"
                          id="occupation"
                          name="occupation"
                          value={formData.occupation}
                          onChange={handleInputChange}
                          placeholder="Enter your occupation"
                        />
                      </div>

                      {isFieldVisible('employment_status') && (
                        <div className="form-group">
                          <label htmlFor="employment_status">Employment Status</label>
                          <select
                            id="employment_status"
                            name="employment_status"
                            value={formData.employment_status}
                            onChange={handleInputChange}
                          >
                            <option value="">Select employment status</option>
                            <option value="employed">Employed</option>
                            <option value="self_employed">Self Employed</option>
                            <option value="unemployed">Unemployed</option>
                            <option value="retired">Retired</option>
                            <option value="student">Student</option>
                            <option value="other">Other</option>
                          </select>
                        </div>
                      )}
                    </div>
                  )}

                  {isFieldVisible('employer_name') && (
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
                  )}

                  {isFieldVisible('annual_income') && (
                    <div className="form-group">
                      <label htmlFor="annual_income">Annual Income Range</label>
                      <select
                        id="annual_income"
                        name="annual_income"
                        value={formData.annual_income}
                        onChange={handleInputChange}
                      >
                        <option value="">Select income range</option>
                        <option value="£0 - £25,000">£0 - £25,000</option>
                        <option value="£25,000 - £50,000">£25,000 - £50,000</option>
                        <option value="£50,000 - £100,000">£50,000 - £100,000</option>
                        <option value="£100,000 - £250,000">£100,000 - £250,000</option>
                        <option value="£250,000+">£250,000+</option>
                      </select>
                    </div>
                  )}

                  {isFieldVisible('source_of_wealth') && (
                    <div className="form-group">
                      <label htmlFor="source_of_wealth">Source of Wealth</label>
                      <textarea
                        id="source_of_wealth"
                        name="source_of_wealth"
                        value={formData.source_of_wealth}
                        onChange={handleInputChange}
                        placeholder="Describe the source of your wealth (e.g., employment, business, investments)"
                        rows="3"
                      />
                    </div>
                  )}

                  {isFieldVisible('is_pep') && (
                    <div className="pep-section">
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
                  )}
                </>
              )}

              {/* Corporate Fields */}
              {formData.customer_type === 'corporate' && (
                <>
                  {/* Corporate Structure Section */}
                  <div className="form-section">
                    <h4>Corporate Structure</h4>

                    {/* Directors Information */}
                    <div className="form-group">
                      <label htmlFor="directors_list">Directors</label>
                      <textarea
                        id="directors_list"
                        name="directors_list"
                        value={formData.directors_list}
                        onChange={handleInputChange}
                        placeholder="List of directors (Name - Position - Nationality, one per line)"
                        rows="4"
                      />
                      <small className="field-help">Example: John Smith - CEO - British</small>
                    </div>

                    {/* Shareholders Information */}
                    <div className="form-group">
                      <label htmlFor="shareholders_list">Shareholders</label>
                      <textarea
                        id="shareholders_list"
                        name="shareholders_list"
                        value={formData.shareholders_list}
                        onChange={handleInputChange}
                        placeholder="List of shareholders (Name - Ownership% - Nationality, one per line)"
                        rows="4"
                      />
                      <small className="field-help">Example: Juliana - 50% - UAE</small>
                    </div>

                    {/* Primary Contact Nationality */}
                    <div className="form-group">
                      <label htmlFor="primary_contact_nationality">Primary Contact Nationality</label>
                      <input
                        type="text"
                        id="primary_contact_nationality"
                        name="primary_contact_nationality"
                        value={formData.primary_contact_nationality}
                        onChange={handleInputChange}
                        placeholder="Nationality of primary contact person"
                      />
                    </div>
                  </div>

                  {/* Business Information */}
                  <div className="form-section">
                    <h4>Business Information</h4>

                    <div className="form-group">
                      <label htmlFor="business_nature">Nature of Business</label>
                      <textarea
                        id="business_nature"
                        name="business_nature"
                        value={formData.business_nature}
                        onChange={handleInputChange}
                        placeholder="Describe the main business activities and industry"
                        rows="3"
                      />
                    </div>

                    <div className="form-group">
                      <label htmlFor="annual_turnover">Annual Turnover Range</label>
                      <select
                        id="annual_turnover"
                        name="annual_turnover"
                        value={formData.annual_turnover}
                        onChange={handleInputChange}
                      >
                        <option value="">Select turnover range</option>
                        <option value="£0 - £250,000">£0 - £250,000</option>
                        <option value="£250,000 - £1,000,000">£250,000 - £1,000,000</option>
                        <option value="£1,000,000 - £5,000,000">£1,000,000 - £5,000,000</option>
                        <option value="£5,000,000 - £25,000,000">£5,000,000 - £25,000,000</option>
                        <option value="£25,000,000+">£25,000,000+</option>
                      </select>
                    </div>

                    <div className="form-group">
                      <label htmlFor="source_of_funds">Source of Funds for Investment</label>
                      <textarea
                        id="source_of_funds"
                        name="source_of_funds"
                        value={formData.source_of_funds}
                        onChange={handleInputChange}
                        placeholder="Describe the specific source of funds for this investment (e.g., business profits, asset sale)"
                        rows="3"
                      />
                    </div>
                  </div>

                  {/* Compliance Information */}
                  <div className="form-section">
                    <h4>Compliance</h4>

                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="has_kyc_procedures">
                          <input
                            type="checkbox"
                            id="has_kyc_procedures"
                            name="has_kyc_procedures"
                            checked={formData.has_kyc_procedures || false}
                            onChange={(e) => setFormData({...formData, has_kyc_procedures: e.target.checked})}
                          />
                          Company has written KYC procedures
                        </label>
                      </div>
                      <div className="form-group">
                        <label htmlFor="has_aml_procedures">
                          <input
                            type="checkbox"
                            id="has_aml_procedures"
                            name="has_aml_procedures"
                            checked={formData.has_aml_procedures || false}
                            onChange={(e) => setFormData({...formData, has_aml_procedures: e.target.checked})}
                          />
                          Company has written AML procedures
                        </label>
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {/* STEP 7: KYC Status (Read-Only) */}
          {step === 7 && (
            <div className="form-step">
              <h3>KYC & Compliance Status</h3>
              <p className="step-description">
                These fields are automatically managed by our onboarding and KYC processes and cannot be edited directly.
              </p>
              
              <div className="readonly-section">
                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Account Status</label>
                    <input
                      type="text"
                      value={formData.account_status}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>KYC Status</label>
                    <input
                      type="text"
                      value={formData.kyc_status}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Identity Verified</label>
                    <input
                      type="text"
                      value={formData.identity_verified ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Address Verified</label>
                    <input
                      type="text"
                      value={formData.address_verified ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Sanctions Screened</label>
                    <input
                      type="text"
                      value={formData.sanctions_screened ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Watchlist Screened</label>
                    <input
                      type="text"
                      value={formData.watchlist_screened ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Adverse Media Screened</label>
                    <input
                      type="text"
                      value={formData.adverse_media_screened ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>EDD Completed</label>
                    <input
                      type="text"
                      value={formData.edd_completed ? 'Yes' : 'No'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Compliance Status</label>
                    <input
                      type="text"
                      value={formData.compliance_status}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Source Verification</label>
                    <input
                      type="text"
                      value={formData.source_verification_status}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                {/* Enhanced Due Diligence (EDD) Fields */}
                <h4 style={{marginTop: '30px', marginBottom: '20px', color: '#666'}}>Enhanced Due Diligence (EDD) Requirements</h4>
                
                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Notarized Documents Required</label>
                    <input
                      type="text"
                      value={formData.edd_notarized_documents_required ? 'Required' : 'Not Required'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Labor Contract Required</label>
                    <input
                      type="text"
                      value={formData.edd_labor_contract_required ? 'Required' : 'Not Required'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Wage Slips Required</label>
                    <input
                      type="text"
                      value={formData.edd_wage_slips_required ? 'Required' : 'Not Required'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Quarterly Funds Proof Required</label>
                    <input
                      type="text"
                      value={formData.edd_quarterly_funds_proof_required ? 'Required' : 'Not Required'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>UBO Interviews Completed</label>
                    <input
                      type="text"
                      value={formData.edd_ubo_interviews_completed ? 'Completed' : 'Not Completed'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                  
                  <div className="form-group readonly">
                    <label>Character References Obtained</label>
                    <input
                      type="text"
                      value={formData.edd_character_references_obtained ? 'Obtained' : 'Not Obtained'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group readonly">
                    <label>Professional References Obtained</label>
                    <input
                      type="text"
                      value={formData.edd_professional_references_obtained ? 'Obtained' : 'Not Obtained'}
                      disabled
                      className="readonly-field"
                    />
                  </div>
                </div>

                <div className="form-group readonly">
                  <label>Compliance Notes</label>
                  <textarea
                    value={formData.compliance_notes || 'No compliance notes available'}
                    disabled
                    className="readonly-field"
                    rows="3"
                  />
                </div>
              </div>
            </div>
          )}

          {errors.submit && (
            <div className="error-banner">
              {errors.submit}
            </div>
          )}

          <div className="modal-footer">
            {step > 1 && (
              <button
                type="button"
                className="btn-secondary"
                onClick={handlePrevious}
                disabled={loading}
              >
                Previous
              </button>
            )}
            
            {step < 7 ? (
              <button
                type="button"
                className="btn-next"
                onClick={handleNext}
                disabled={loading}
              >
                Next
              </button>
            ) : (
              <button
                type="submit"
                className="btn-primary"
                disabled={loading}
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
        </form>
      </div>

      <style jsx>{`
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
          max-width: 800px;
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
          position: sticky;
          top: 0;
          background: white;
          z-index: 10;
        }
        
        .modal-header h2 {
          margin: 0;
          color: #1f2937;
          font-size: 1.25rem;
          font-weight: 600;
        }
        
        .close-btn {
          background: none;
          border: none;
          font-size: 1.25rem;
          cursor: pointer;
          color: #6b7280;
          padding: 4px;
          border-radius: 4px;
          width: 32px;
          height: 32px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.2s ease;
        }
        
        .close-btn:hover:not(:disabled) {
          background: #f3f4f6;
          color: #374151;
        }
        
        .close-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .progress-steps {
          padding: 20px 24px;
          border-bottom: 1px solid #e9ecef;
          background: #f8f9fa;
        }

        .step-container {
          display: flex;
          justify-content: space-between;
          align-items: center;
          position: relative;
          max-width: 100%;
          overflow-x: auto;
          gap: 8px;
        }

        .step {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 4px;
          position: relative;
          flex: 1;
          min-width: 60px;
        }

        .step-number {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          background: #e9ecef;
          color: #6c757d;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 600;
          font-size: 12px;
          transition: all 0.2s ease;
        }

        .step.active .step-number {
          background: #dc2626;
          color: white;
        }

        .step-label {
          font-size: 10px;
          color: #6c757d;
          font-weight: 500;
          text-align: center;
          line-height: 1.2;
        }

        .step.active .step-label {
          color: #dc2626;
          font-weight: 600;
        }

        .form-step {
          padding: 24px;
          min-height: 400px;
        }

        .form-step h3 {
          margin: 0 0 20px 0;
          color: #1f2937;
          font-size: 1.125rem;
          font-weight: 600;
          padding-bottom: 8px;
          border-bottom: 2px solid #dc2626;
        }

        .step-description {
          color: #6b7280;
          font-size: 0.875rem;
          margin-bottom: 20px;
          font-style: italic;
        }

        .form-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px;
          margin-bottom: 16px;
        }

        .form-group {
          display: flex;
          flex-direction: column;
          gap: 4px;
          margin-bottom: 16px;
        }

        .form-group.readonly {
          opacity: 0.7;
        }

        .form-group label {
          font-weight: 600;
          color: #374151;
          font-size: 0.875rem;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
          padding: 8px 12px;
          border: 1px solid #d1d5db;
          border-radius: 6px;
          font-size: 0.875rem;
          transition: border-color 0.2s ease, box-shadow 0.2s ease;
          background: white;
        }

        .form-group input:focus,
        .form-group select:focus,
        .form-group textarea:focus {
          outline: none;
          border-color: #dc2626;
          box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.1);
        }

        .form-group input.error,
        .form-group select.error {
          border-color: #ef4444;
          box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
        }

        .readonly-field {
          background: #f9fafb !important;
          color: #6b7280 !important;
          cursor: not-allowed !important;
        }

        .readonly-section {
          background: #f9fafb;
          padding: 20px;
          border-radius: 8px;
          border: 1px solid #e5e7eb;
        }

        .error-text {
          color: #ef4444;
          font-size: 0.75rem;
          font-weight: 500;
        }

        .field-help {
          color: #6b7280;
          font-size: 0.75rem;
          margin-top: 4px;
        }

        .radio-group {
          display: flex;
          gap: 16px;
          margin-top: 8px;
        }

        .radio-label {
          display: flex;
          align-items: center;
          gap: 8px;
          cursor: pointer;
          padding: 8px 12px;
          border-radius: 6px;
          transition: background-color 0.2s ease;
          border: 1px solid #d1d5db;
        }

        .radio-label:hover {
          background: #f3f4f6;
        }

        .radio-label input[type="radio"] {
          margin: 0;
        }

        .checkbox-group {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
          gap: 8px;
          margin-top: 8px;
        }

        .checkbox-label {
          display: flex;
          align-items: center;
          gap: 8px;
          cursor: pointer;
          padding: 6px 8px;
          border-radius: 4px;
          transition: background-color 0.2s ease;
          font-size: 0.875rem;
        }

        .checkbox-label:hover {
          background: #f3f4f6;
        }

        .checkbox-label input[type="checkbox"] {
          margin: 0;
          width: 16px;
          height: 16px;
        }

        .checkbox-section {
          margin: 16px 0;
        }

        .pep-section {
          margin: 20px 0;
        }

        .pep-checkbox {
          background: #fef3c7;
          border: 1px solid #f59e0b;
          border-radius: 8px;
          padding: 16px;
        }

        .pep-checkbox .checkbox-text {
          margin-left: 8px;
        }

        .pep-checkbox small {
          color: #92400e;
          line-height: 1.4;
        }

        .generate-data-section {
          margin: 20px 0;
          padding: 16px;
          background: #f0f9ff;
          border: 1px solid #dc2626;
          border-radius: 8px;
          text-align: center;
        }

        .btn-generate {
          background: #dc2626;
          color: white;
          border: none;
          border-radius: 6px;
          padding: 10px 20px;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 8px;
          margin: 0 auto;
        }

        .btn-generate:hover:not(:disabled) {
          background: #b91c1c;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(220, 38, 38, 0.4);
        }

        .btn-generate:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .data-actions {
          display: flex;
          flex-direction: column;
          gap: 12px;
          align-items: center;
        }

        .pdf-upload-section {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 4px;
        }

        .btn-pdf-upload {
          background: #059669;
          color: white;
          border: none;
          border-radius: 6px;
          padding: 10px 20px;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 8px;
          margin: 0 auto;
        }

        .btn-pdf-upload:hover:not(:disabled) {
          background: #047857;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(5, 150, 105, 0.4);
        }

        .btn-pdf-upload:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .loading-spinner {
          width: 14px;
          height: 14px;
          border: 2px solid transparent;
          border-top: 2px solid currentColor;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        .mailing-address-section {
          margin-top: 20px;
          padding: 16px;
          background: #f8f9fa;
          border-radius: 8px;
          border: 1px solid #dee2e6;
        }

        .mailing-address-section h4 {
          margin: 0 0 16px 0;
          color: #495057;
          font-size: 1rem;
          font-weight: 600;
        }

        .error-banner {
          background: #fef2f2;
          border: 1px solid #fecaca;
          color: #dc2626;
          padding: 12px 16px;
          border-radius: 6px;
          margin: 16px 24px;
          font-size: 0.875rem;
        }

        .modal-footer {
          padding: 20px 24px;
          border-top: 1px solid #e9ecef;
          display: flex;
          justify-content: space-between;
          gap: 12px;
          background: #f8f9fa;
          border-radius: 0 0 12px 12px;
          position: sticky;
          bottom: 0;
        }

        .btn-primary,
        .btn-next,
        .btn-secondary {
          padding: 10px 20px;
          font-size: 0.875rem;
          font-weight: 600;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .btn-primary {
          background: #dc2626;
          color: white;
        }

        .btn-primary:hover:not(:disabled) {
          background: #b91c1c;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(220, 38, 38, 0.4);
        }

        .btn-next {
          background: #16a34a;
          color: white;
        }

        .btn-next:hover:not(:disabled) {
          background: #15803d;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(22, 163, 74, 0.4);
        }

        .btn-secondary {
          background: #6b7280;
          color: white;
        }

        .btn-secondary:hover:not(:disabled) {
          background: #4b5563;
        }

        .btn-primary:disabled,
        .btn-next:disabled,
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

          .step-container {
            justify-content: flex-start;
            gap: 4px;
          }

          .step {
            min-width: 50px;
          }

          .step-number {
            width: 24px;
            height: 24px;
            font-size: 10px;
          }

          .step-label {
            font-size: 9px;
          }

          .radio-group {
            flex-direction: column;
            gap: 8px;
          }

          .checkbox-group {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
    </div>
  );
};

export default CustomerRegistrationModal;