import React, { useState, useEffect } from 'react';
import { ContactInfoStep, AddressStep, TradingPreferencesStep } from './CommonFormFields';

const CorporateCustomerForm = ({
  initialData,
  complianceRiskLevel,
  onSubmit,
  onClose,
  loading,
  generateTestData,
  handlePDFUpload,
  handleDocumentUpload,
  pdfUploading,
  documentUploads,
  onBackToTypeSelection,
  onStepChange
}) => {
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    customer_type: 'corporate',
    compliance_risk_level: complianceRiskLevel || 'low',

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

    // Contact information (for company)
    email: '',
    phone: '',
    primary_contact_email: '',
    primary_contact_phone: '',
    preferred_communication: 'email',

    // Address information
    address_line1: '',
    address_line2: '',
    city: '',
    postal_code: '',
    country: 'GBR',
    mailing_same_as_primary: true,
    mailing_address_line1: '',
    mailing_address_line2: '',
    mailing_city: '',
    mailing_postal_code: '',
    mailing_country: '',

    // Trading preferences
    trading_experience: '',
    storage_preferences: '',
    investment_objectives: '',
    initial_deposit: '',
    expected_trading_frequency: '',
    annual_trading_limit: '',
    single_transaction_limit: '',

    // Business information
    annual_revenue: '',
    business_description: '',

    ...initialData
  });

  const [errors, setErrors] = useState({});

  // Update form data when initialData changes (after PDF upload)
  useEffect(() => {
    if (initialData && Object.keys(initialData).length > 0) {
      console.log('CorporateCustomerForm: Updating form data with extracted data:', initialData);
      setFormData(prevFormData => ({
        ...prevFormData,
        ...initialData
      }));
    }
  }, [initialData]);

  // Notify parent of current step
  useEffect(() => {
    onStepChange?.(step);
  }, [step, onStepChange]);

  // Field visibility based on compliance risk level for corporate customers
  const getVisibleFields = (riskLevel) => {
    const baseFields = ['company_name', 'email', 'phone', 'address_line1', 'city', 'postal_code', 'country', 'trading_experience'];

    if (riskLevel === 'medium') {
      return [...baseFields, 'incorporation_date', 'jurisdiction_of_incorporation', 'entity_type', 'nature_of_business', 'primary_contact_name', 'primary_contact_position', 'primary_contact_email', 'primary_contact_phone', 'address_line2', 'storage_preferences', 'expected_trading_frequency'];
    }

    if (riskLevel === 'high') {
      return [...baseFields, 'incorporation_date', 'jurisdiction_of_incorporation', 'company_registration_number', 'entity_type', 'nature_of_business', 'other_countries_business_transacted', 'primary_contact_name', 'primary_contact_position', 'primary_contact_nationality', 'primary_contact_email', 'primary_contact_phone', 'directors_list', 'shareholders_list', 'has_kyc_procedures', 'has_aml_procedures', 'address_line2', 'storage_preferences', 'expected_trading_frequency', 'annual_trading_limit', 'single_transaction_limit', 'annual_revenue', 'business_description'];
    }

    return baseFields;
  };

  const isFieldVisible = (fieldName) => {
    const visibleFields = getVisibleFields(formData.compliance_risk_level);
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

  const handleDocumentUploadInternal = (event, documentType) => {
    const file = event.target.files[0];
    if (!file) return;

    // For PDF application form, process with LLM
    if (documentType === 'pdf_form') {
      handlePDFUpload({ target: { files: [file] } });
    } else {
      // For other documents, just store the file
      handleDocumentUpload(file, documentType);
    }
  };

  const validateStep = (currentStep) => {
    const newErrors = {};

    switch (currentStep) {
      case 1: // Setup already handled by parent
        break;

      case 2: // Company Information
        if (!formData.company_name.trim()) newErrors.company_name = 'Company name is required';
        if (isFieldVisible('incorporation_date') && !formData.incorporation_date) newErrors.incorporation_date = 'Incorporation date is required';
        if (isFieldVisible('jurisdiction_of_incorporation') && !formData.jurisdiction_of_incorporation) newErrors.jurisdiction_of_incorporation = 'Jurisdiction is required';
        break;

      case 3: // Contact Information
        if (!formData.email.trim()) newErrors.email = 'Company email is required';
        if (!formData.phone.trim()) newErrors.phone = 'Company phone is required';
        if (isFieldVisible('primary_contact_name') && !formData.primary_contact_name.trim()) newErrors.primary_contact_name = 'Primary contact name is required';
        break;

      case 4: // Address
        if (!formData.address_line1.trim()) newErrors.address_line1 = 'Street address is required';
        if (!formData.city.trim()) newErrors.city = 'City is required';
        if (!formData.postal_code.trim()) newErrors.postal_code = 'Postal code is required';
        if (!formData.country) newErrors.country = 'Country is required';
        break;

      case 5: // Trading
        if (!formData.trading_experience) newErrors.trading_experience = 'Trading experience is required';
        break;

      case 6: // Business Information - required fields based on risk level
        if (isFieldVisible('annual_revenue') && !formData.annual_revenue) newErrors.annual_revenue = 'Annual revenue is required';
        break;

      case 7: // KYC Status - read-only
        break;
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNext = () => {
    if (validateStep(step)) {
      const nextStep = step + 1;
      setStep(nextStep);
      onStepChange?.(nextStep);
    }
  };

  const handlePrevious = () => {
    const prevStep = step - 1;
    setStep(prevStep);
    onStepChange?.(prevStep);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (validateStep(step)) {
      // Include documents with form data
      const submitData = {
        ...formData,
        documents: documentUploads
      };
      console.log('CorporateCustomerForm submitting data:', submitData);
      await onSubmit(submitData);
    }
  };

  return (
    <>
      {/* STEP 1: Setup & Compliance */}
      {step === 1 && (
        <div className="form-step">
          <h3>Generate and Upload Application</h3>

          <div className="compliance-section">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="compliance_risk_level">Compliance Risk Level *</label>
                <select
                  id="compliance_risk_level"
                  name="compliance_risk_level"
                  value={formData.compliance_risk_level}
                  onChange={handleInputChange}
                  className={errors.compliance_risk_level ? 'error' : ''}
                >
                  <option value="low">🟢 Low KYC - basic information collection</option>
                  <option value="medium">🟡 Standard KYC - enhanced due diligence</option>
                  <option value="high">🔴 Enhanced KYC - comprehensive due diligence including PEP screening</option>
                </select>
              </div>

              <div className="form-group">
                <label>&nbsp;</label>
                <button
                  type="button"
                  className="btn-generate"
                  onClick={() => generateTestData('corporate')}
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="loading-spinner"></span>
                      Generating...
                    </>
                  ) : (
                    '🎲 Generate Test Data'
                  )}
                </button>
              </div>
            </div>
          </div>

          <div className="document-section">
            <div className="document-cards">
              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">📋</span>
                  <span className="document-title">Application Form</span>
                  {documentUploads.pdf_form && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Complete application form in PDF format</p>
                <input
                  type="file"
                  accept=".pdf"
                  onChange={(e) => handleDocumentUploadInternal(e, 'pdf_form')}
                  disabled={loading || pdfUploading}
                  style={{ display: 'none' }}
                  id="pdf-upload-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('pdf-upload-input').click()}
                  disabled={loading || pdfUploading}
                >
                  {pdfUploading ? 'Processing...' : documentUploads.pdf_form ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.pdf_form && (
                  <small className="filename">{documentUploads.pdf_form.name}</small>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* STEP 2: Company Information */}
      {step === 2 && (
        <div className="form-step">
          <h3>Company Information</h3>

          <div className="form-group">
            <label htmlFor="company_name">Company Name *</label>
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
            {isFieldVisible('incorporation_date') && (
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
            )}

            {isFieldVisible('jurisdiction_of_incorporation') && (
              <div className="form-group">
                <label htmlFor="jurisdiction_of_incorporation">Jurisdiction</label>
                <select
                  id="jurisdiction_of_incorporation"
                  name="jurisdiction_of_incorporation"
                  value={formData.jurisdiction_of_incorporation}
                  onChange={handleInputChange}
                >
                  <option value="">Select Jurisdiction</option>
                  <option value="GBR">United Kingdom</option>
                  <option value="USA">United States</option>
                  <option value="CAN">Canada</option>
                  <option value="CHE">Switzerland</option>
                </select>
              </div>
            )}
          </div>

          {isFieldVisible('company_registration_number') && (
            <div className="form-group">
              <label htmlFor="company_registration_number">Company Registration Number</label>
              <input
                type="text"
                id="company_registration_number"
                name="company_registration_number"
                value={formData.company_registration_number}
                onChange={handleInputChange}
                placeholder="Enter company registration number"
              />
            </div>
          )}

          {isFieldVisible('nature_of_business') && (
            <div className="form-group">
              <label htmlFor="nature_of_business">Nature of Business</label>
              <textarea
                id="nature_of_business"
                name="nature_of_business"
                value={formData.nature_of_business}
                onChange={handleInputChange}
                placeholder="Describe the nature of business"
                rows="3"
              />
            </div>
          )}

          <div className="form-row">
            {isFieldVisible('entity_type') && (
              <div className="form-group">
                <label htmlFor="entity_type">Entity Type</label>
                <select
                  id="entity_type"
                  name="entity_type"
                  value={formData.entity_type}
                  onChange={handleInputChange}
                >
                  <option value="">Select Entity Type</option>
                  <option value="Limited Company">Limited Company</option>
                  <option value="Public Limited Company">Public Limited Company</option>
                  <option value="Partnership">Partnership</option>
                  <option value="LLP">Limited Liability Partnership</option>
                  <option value="Trust">Trust</option>
                  <option value="Other">Other</option>
                </select>
              </div>
            )}

            {isFieldVisible('other_countries_business_transacted') && (
              <div className="form-group">
                <label htmlFor="other_countries_business_transacted">Countries of Operation</label>
                <input
                  type="text"
                  id="other_countries_business_transacted"
                  name="other_countries_business_transacted"
                  value={formData.other_countries_business_transacted}
                  onChange={handleInputChange}
                  placeholder="Countries where business is conducted (or N/A)"
                />
              </div>
            )}
          </div>

          {/* Corporate Structure Section */}
          {(isFieldVisible('primary_contact_name') || isFieldVisible('directors_list') || isFieldVisible('shareholders_list')) && (
            <>
              <h4>Corporate Structure</h4>

              {isFieldVisible('primary_contact_name') && (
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
              )}

              {isFieldVisible('primary_contact_nationality') && (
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
              )}

              {/* Directors Information */}
              {isFieldVisible('directors_list') && (
                <div className="form-group">
                  <label htmlFor="directors_list">Directors</label>
                  <textarea
                    id="directors_list"
                    name="directors_list"
                    value={formData.directors_list}
                    onChange={handleInputChange}
                    placeholder="List directors (Name - Position - Nationality), one per line"
                    rows="4"
                  />
                </div>
              )}

              {/* Shareholders Information */}
              {isFieldVisible('shareholders_list') && (
                <div className="form-group">
                  <label htmlFor="shareholders_list">Shareholders</label>
                  <textarea
                    id="shareholders_list"
                    name="shareholders_list"
                    value={formData.shareholders_list}
                    onChange={handleInputChange}
                    placeholder="List shareholders (Name - Percentage - Nationality), one per line"
                    rows="4"
                  />
                </div>
              )}

              {/* Compliance Information */}
              {(isFieldVisible('has_kyc_procedures') || isFieldVisible('has_aml_procedures')) && (
                <div className="checkbox-group">
                  {isFieldVisible('has_kyc_procedures') && (
                    <div className="form-group">
                      <label htmlFor="has_kyc_procedures">
                        <input
                          type="checkbox"
                          id="has_kyc_procedures"
                          name="has_kyc_procedures"
                          checked={formData.has_kyc_procedures}
                          onChange={handleInputChange}
                        />
                        Company has written KYC procedures
                      </label>
                    </div>
                  )}
                  {isFieldVisible('has_aml_procedures') && (
                    <div className="form-group">
                      <label htmlFor="has_aml_procedures">
                        <input
                          type="checkbox"
                          id="has_aml_procedures"
                          name="has_aml_procedures"
                          checked={formData.has_aml_procedures}
                          onChange={handleInputChange}
                        />
                        Company has written AML procedures
                      </label>
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          <div className="document-section">
            <h4>📄 Business Documents</h4>

            <div className="document-cards">
              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">🏢</span>
                  <span className="document-title">Business Registration Certificate</span>
                  {documentUploads.business_registration && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Official business registration certificate</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'business_registration')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="business_registration-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('business_registration-input').click()}
                  disabled={loading}
                >
                  {documentUploads.business_registration ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.business_registration && (
                  <small className="filename">{documentUploads.business_registration.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">📜</span>
                  <span className="document-title">Certificate of Incorporation</span>
                  {documentUploads.certificate_incorporation && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Official certificate of incorporation</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'certificate_incorporation')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="certificate_incorporation-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('certificate_incorporation-input').click()}
                  disabled={loading}
                >
                  {documentUploads.certificate_incorporation ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.certificate_incorporation && (
                  <small className="filename">{documentUploads.certificate_incorporation.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">📄</span>
                  <span className="document-title">Memorandum and Articles of Association</span>
                  {documentUploads.memorandum_articles && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Company constitution and articles</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'memorandum_articles')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="memorandum_articles-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('memorandum_articles-input').click()}
                  disabled={loading}
                >
                  {documentUploads.memorandum_articles ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.memorandum_articles && (
                  <small className="filename">{documentUploads.memorandum_articles.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">✅</span>
                  <span className="document-title">Certificate of Incumbency / Good Standing</span>
                  {documentUploads.good_standing && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Certificate showing company is in good standing</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'good_standing')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="good_standing-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('good_standing-input').click()}
                  disabled={loading}
                >
                  {documentUploads.good_standing ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.good_standing && (
                  <small className="filename">{documentUploads.good_standing.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">🏗️</span>
                  <span className="document-title">Company Organization Chart</span>
                  {documentUploads.organization_chart && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Organizational structure diagram</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'organization_chart')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="organization_chart-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('organization_chart-input').click()}
                  disabled={loading}
                >
                  {documentUploads.organization_chart ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.organization_chart && (
                  <small className="filename">{documentUploads.organization_chart.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">👥</span>
                  <span className="document-title">Directors and Shareholders Register</span>
                  {documentUploads.directors_shareholders_list && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">List/Register showing all current Directors and Shareholders</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'directors_shareholders_list')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="directors_shareholders_list-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('directors_shareholders_list-input').click()}
                  disabled={loading}
                >
                  {documentUploads.directors_shareholders_list ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.directors_shareholders_list && (
                  <small className="filename">{documentUploads.directors_shareholders_list.name}</small>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* STEP 3: Contact Information */}
      {step === 3 && (
        <div className="form-step">
          <h3>Contact Information</h3>

          {/* Company Contact */}
          <h4>Company Contact Details</h4>
          <div className="form-row">
            <div className="form-group">
              <label htmlFor="email">Company Email *</label>
              <input
                type="email"
                id="email"
                name="email"
                value={formData.email}
                onChange={handleInputChange}
                className={errors.email ? 'error' : ''}
                placeholder="Enter company email"
              />
              {errors.email && <span className="error-text">{errors.email}</span>}
            </div>

            <div className="form-group">
              <label htmlFor="phone">Company Phone *</label>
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
          {(isFieldVisible('primary_contact_name') || isFieldVisible('primary_contact_email') || isFieldVisible('primary_contact_phone')) && (
            <>
              <h4>Primary Contact Person</h4>
              <div className="form-row">
                {isFieldVisible('primary_contact_name') && (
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
                )}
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
                {isFieldVisible('primary_contact_email') && (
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
                )}
                {isFieldVisible('primary_contact_phone') && (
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
                )}
              </div>
            </>
          )}

          <div className="form-group">
            <label htmlFor="preferred_communication">Preferred Communication Method</label>
            <select
              id="preferred_communication"
              name="preferred_communication"
              value={formData.preferred_communication}
              onChange={handleInputChange}
            >
              <option value="email">📧 Email</option>
              <option value="phone">📞 Phone</option>
              <option value="post">📬 Post</option>
            </select>
          </div>

          <div className="document-section">
            <h4>📄 Individual Documents</h4>

            <div className="document-cards">
              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">📸</span>
                  <span className="document-title">Shareholder Passports (&gt;5% stake)</span>
                  {documentUploads.shareholder_passports && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Valid passport copies for all Shareholders with greater than 5% stake</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'shareholder_passports')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="shareholder_passports-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('shareholder_passports-input').click()}
                  disabled={loading}
                >
                  {documentUploads.shareholder_passports ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.shareholder_passports && (
                  <small className="filename">{documentUploads.shareholder_passports.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">🆔</span>
                  <span className="document-title">Primary Contact Passport</span>
                  {documentUploads.primary_contact_passport && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Valid passport copy of Primary Contact Person</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'primary_contact_passport')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="primary_contact_passport-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('primary_contact_passport-input').click()}
                  disabled={loading}
                >
                  {documentUploads.primary_contact_passport ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.primary_contact_passport && (
                  <small className="filename">{documentUploads.primary_contact_passport.name}</small>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* STEP 4: Address */}
      {step === 4 && (
        <div className="form-step">
          <h3>Company Address</h3>
          <AddressStep
            formData={formData}
            handleInputChange={handleInputChange}
            errors={errors}
            isFieldVisible={isFieldVisible}
          />
        </div>
      )}

      {/* STEP 5: Trading Preferences */}
      {step === 5 && (
        <div className="form-step">
          <h3>Trading & Investment</h3>
          <TradingPreferencesStep
            formData={formData}
            handleInputChange={handleInputChange}
            errors={errors}
            isFieldVisible={isFieldVisible}
          />
        </div>
      )}

      {/* STEP 6: Business Information */}
      {step === 6 && (
        <div className="form-step">
          <h3>Business Information</h3>

          {isFieldVisible('directors_list') && (
            <>
              {/* Corporate Structure for High Risk */}
              <div className="form-group">
                <label htmlFor="directors_list">Company Directors</label>
                <textarea
                  id="directors_list"
                  name="directors_list"
                  value={formData.directors_list}
                  onChange={handleInputChange}
                  placeholder="List directors (Name - Position - Nationality), one per line"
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
                  placeholder="List shareholders (Name - Percentage - Nationality), one per line"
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
            </>
          )}

          {/* Business Information */}
          {isFieldVisible('business_description') && (
            <div className="form-group">
              <label htmlFor="business_description">Business Description</label>
              <textarea
                id="business_description"
                name="business_description"
                value={formData.business_description}
                onChange={handleInputChange}
                placeholder="Detailed description of business activities"
                rows="3"
              />
            </div>
          )}

          {isFieldVisible('annual_revenue') && (
            <div className="form-group">
              <label htmlFor="annual_revenue">Annual Revenue</label>
              <select
                id="annual_revenue"
                name="annual_revenue"
                value={formData.annual_revenue}
                onChange={handleInputChange}
              >
                <option value="">Select Revenue Range</option>
                <option value="under_100k">Under £100,000</option>
                <option value="100k_500k">£100,000 - £500,000</option>
                <option value="500k_2m">£500,000 - £2,000,000</option>
                <option value="2m_10m">£2,000,000 - £10,000,000</option>
                <option value="10m_25m">£10,000,000 - £25,000,000</option>
                <option value="over_25m">£25,000,000+</option>
              </select>
            </div>
          )}

          {isFieldVisible('other_countries_business_transacted') && (
            <div className="form-group">
              <label htmlFor="other_countries_business_transacted">Countries of Operation</label>
              <textarea
                id="other_countries_business_transacted"
                name="other_countries_business_transacted"
                value={formData.other_countries_business_transacted}
                onChange={handleInputChange}
                placeholder="List all countries where business operations are conducted"
                rows="3"
              />
            </div>
          )}

          {/* Compliance Information */}
          {(isFieldVisible('has_kyc_procedures') || isFieldVisible('has_aml_procedures')) && (
            <>
              <h4>Compliance Procedures</h4>
              <div className="checkbox-group">
                {isFieldVisible('has_kyc_procedures') && (
                  <div className="form-group">
                    <label htmlFor="has_kyc_procedures">
                      <input
                        type="checkbox"
                        id="has_kyc_procedures"
                        name="has_kyc_procedures"
                        checked={formData.has_kyc_procedures}
                        onChange={handleInputChange}
                      />
                      Company has written KYC procedures
                    </label>
                  </div>
                )}
                {isFieldVisible('has_aml_procedures') && (
                  <div className="form-group">
                    <label htmlFor="has_aml_procedures">
                      <input
                        type="checkbox"
                        id="has_aml_procedures"
                        name="has_aml_procedures"
                        checked={formData.has_aml_procedures}
                        onChange={handleInputChange}
                      />
                      Company has written AML procedures
                    </label>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}

      {/* STEP 7: KYC Status - Read Only */}
      {step === 7 && (
        <div className="form-step">
          <h3>📋 KYC Status & Summary</h3>

          <div className="kyc-summary">
            <div className="form-row">
              <div className="form-group readonly">
                <label>Customer Type</label>
                <input
                  type="text"
                  value="🏢 Corporate Customer"
                  disabled
                  className="readonly-field"
                />
              </div>

              <div className="form-group readonly">
                <label>Compliance Level</label>
                <input
                  type="text"
                  value={`${formData.compliance_risk_level === 'low' ? '🟢 Low' : formData.compliance_risk_level === 'medium' ? '🟡 Standard' : '🔴 Enhanced'} KYC`}
                  disabled
                  className="readonly-field"
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group readonly">
                <label>Company Name</label>
                <input
                  type="text"
                  value={formData.company_name}
                  disabled
                  className="readonly-field"
                />
              </div>

              <div className="form-group readonly">
                <label>Email</label>
                <input
                  type="text"
                  value={formData.email}
                  disabled
                  className="readonly-field"
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group readonly">
                <label>Trading Experience</label>
                <input
                  type="text"
                  value={formData.trading_experience}
                  disabled
                  className="readonly-field"
                />
              </div>

              <div className="form-group readonly">
                <label>Initial Deposit</label>
                <input
                  type="text"
                  value={formData.initial_deposit ? `£${formData.initial_deposit}` : 'Not specified'}
                  disabled
                  className="readonly-field"
                />
              </div>
            </div>

            {/* Enhanced fields for higher risk levels */}
            {isFieldVisible('incorporation_date') && (
              <div className="form-row">
                <div className="form-group readonly">
                  <label>Incorporation Date</label>
                  <input
                    type="text"
                    value={formData.incorporation_date || 'Not provided'}
                    disabled
                    className="readonly-field"
                  />
                </div>

                <div className="form-group readonly">
                  <label>Jurisdiction</label>
                  <input
                    type="text"
                    value={formData.jurisdiction_of_incorporation || 'Not specified'}
                    disabled
                    className="readonly-field"
                  />
                </div>
              </div>
            )}

            {isFieldVisible('primary_contact_name') && (
              <div className="form-row">
                <div className="form-group readonly">
                  <label>Primary Contact</label>
                  <input
                    type="text"
                    value={`${formData.primary_contact_name} - ${formData.primary_contact_position}`.replace(/\s+-\s+$/, '')}
                    disabled
                    className="readonly-field"
                  />
                </div>

                <div className="form-group readonly">
                  <label>Entity Type</label>
                  <input
                    type="text"
                    value={formData.entity_type || 'Not specified'}
                    disabled
                    className="readonly-field"
                  />
                </div>
              </div>
            )}
          </div>

          {errors.submit && (
            <div className="error-text submit-error">{errors.submit}</div>
          )}
        </div>
      )}

      {/* Navigation Buttons */}
      <div className="form-navigation">
        {step > 1 ? (
          <button
            type="button"
            onClick={handlePrevious}
            className="btn-secondary"
            disabled={loading}
          >
            ← Previous
          </button>
        ) : (
          <button
            type="button"
            onClick={onBackToTypeSelection}
            className="btn-secondary"
            disabled={loading}
          >
            ← Back to Type Selection
          </button>
        )}

        {step < 7 ? (
          <button
            type="button"
            onClick={handleNext}
            className="btn-next"
            disabled={loading}
          >
            Next →
          </button>
        ) : (
          <button
            type="submit"
            onClick={handleSubmit}
            className="btn-primary"
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="loading-spinner"></span>
                Creating Customer...
              </>
            ) : (
              '✅ Complete Registration'
            )}
          </button>
        )}
      </div>
    </>
  );
};

export default CorporateCustomerForm;