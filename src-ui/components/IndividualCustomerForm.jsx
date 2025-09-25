import React, { useState, useEffect } from 'react';
import { ContactInfoStep, AddressStep, TradingPreferencesStep } from './CommonFormFields';

const IndividualCustomerForm = ({
  initialData,
  complianceRiskLevel,
  setComplianceRiskLevel,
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
    customer_type: 'individual',
    compliance_risk_level: complianceRiskLevel || 'low',

    // Personal information
    first_name: '',
    middle_name: '',
    last_name: '',
    date_of_birth: '',
    gender: '',
    nationality: '',
    place_of_birth: '',

    // Contact information
    email: '',
    phone: '',
    phone_secondary: '',
    preferred_communication: 'email',
    marketing_consent: false,
    price_alerts: false,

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

    // Employment information
    occupation: '',
    employment_status: '',
    employer_name: '',
    annual_income: '',
    source_of_funds: '',
    politically_exposed: false,

    ...initialData
  });

  const [errors, setErrors] = useState({});

  // Update form data when initialData changes (after PDF upload)
  useEffect(() => {
    if (initialData && Object.keys(initialData).length > 0) {
      console.log('IndividualCustomerForm: Updating form data with extracted data:', initialData);
      setFormData(prevFormData => ({
        ...prevFormData,
        ...initialData
      }));
    }
  }, [initialData]);

  // Notify parent of initial step
  useEffect(() => {
    onStepChange?.(step);
  }, [step, onStepChange]);

  // Field visibility based on compliance risk level
  const getVisibleFields = (riskLevel) => {
    const baseFields = ['first_name', 'last_name', 'email', 'phone', 'address_line1', 'city', 'postal_code', 'country', 'trading_experience', 'occupation', 'employment_status'];

    if (riskLevel === 'medium') {
      return [...baseFields, 'middle_name', 'date_of_birth', 'nationality', 'phone_secondary', 'address_line2', 'marketing_consent', 'price_alerts', 'storage_preferences', 'expected_trading_frequency'];
    }

    if (riskLevel === 'high') {
      return [...baseFields, 'middle_name', 'date_of_birth', 'gender', 'nationality', 'place_of_birth', 'phone_secondary', 'address_line2', 'marketing_consent', 'price_alerts', 'storage_preferences', 'expected_trading_frequency', 'annual_trading_limit', 'single_transaction_limit', 'employer_name', 'annual_income', 'source_of_funds', 'politically_exposed'];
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
      // For other documents (proof of name/address), just store the file
      handleDocumentUpload(file, documentType);
    }
  };

  const validateStep = (currentStep) => {
    const newErrors = {};

    switch (currentStep) {
      case 1: // Setup already handled by parent
        break;

      case 2: // Personal Information
        // No required fields
        break;

      case 3: // Contact Information
        if (!formData.email.trim()) newErrors.email = 'Email is required';
        break;

      case 4: // Address
        // No required fields
        break;

      case 5: // Trading
        // No required fields
        break;

      case 6: // Employment - all optional for demo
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
      console.log('🔥 STEP 0 - IndividualCustomerForm is sending this data to parent:', submitData);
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
                  value={complianceRiskLevel}
                  onChange={(e) => {
                    setComplianceRiskLevel(e.target.value);
                    setFormData({ ...formData, compliance_risk_level: e.target.value });
                  }}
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
                  onClick={() => generateTestData('individual')}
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
                  <span className="document-title">PDF Application Form</span>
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

      {/* STEP 2: Personal Information */}
      {step === 2 && (
        <div className="form-step">
          <h3>Personal Information</h3>

          {isFieldVisible('first_name') && (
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

              {isFieldVisible('last_name') && (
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
                <label htmlFor="date_of_birth">Date of Birth *</label>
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
                    <option value="">Select Gender</option>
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
                <label htmlFor="nationality">Nationality *</label>
                <select
                  id="nationality"
                  name="nationality"
                  value={formData.nationality}
                  onChange={handleInputChange}
                  className={errors.nationality ? 'error' : ''}
                >
                  <option value="">Select Nationality</option>
                  <option value="GBR">British</option>
                  <option value="USA">American</option>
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

          <div className="document-section">
            <h4>📄 Identity Documents</h4>

            <div className="document-cards">
              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">🆔</span>
                  <span className="document-title">Proof of Name</span>
                  {documentUploads.proof_of_name && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Passport or driving licence</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'proof_of_name')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="proof_of_name-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('proof_of_name-input').click()}
                  disabled={loading}
                >
                  {documentUploads.proof_of_name ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.proof_of_name && (
                  <small className="filename">{documentUploads.proof_of_name.name}</small>
                )}
              </div>

              <div className="document-card">
                <div className="document-header">
                  <span className="document-icon">🏠</span>
                  <span className="document-title">Proof of Address</span>
                  {documentUploads.proof_of_address && <span className="document-status uploaded">✓</span>}
                </div>
                <p className="document-description">Utility bill or bank statement (under 3 months old)</p>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => handleDocumentUploadInternal(e, 'proof_of_address')}
                  disabled={loading}
                  style={{ display: 'none' }}
                  id="proof_of_address-input"
                />
                <button
                  className="document-upload-btn"
                  onClick={() => document.getElementById('proof_of_address-input').click()}
                  disabled={loading}
                >
                  {documentUploads.proof_of_address ? 'Replace File' : 'Upload File'}
                </button>
                {documentUploads.proof_of_address && (
                  <small className="filename">{documentUploads.proof_of_address.name}</small>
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
          <ContactInfoStep
            formData={formData}
            handleInputChange={handleInputChange}
            errors={errors}
            isFieldVisible={isFieldVisible}
          />
        </div>
      )}

      {/* STEP 4: Address */}
      {step === 4 && (
        <div className="form-step">
          <h3>Address Information</h3>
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

      {/* STEP 6: Employment */}
      {step === 6 && (
        <div className="form-step">
          <h3>Employment Information</h3>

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
                    <option value="">Select Status</option>
                    <option value="employed">Employed</option>
                    <option value="self_employed">Self-employed</option>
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
              <label htmlFor="annual_income">Annual Income</label>
              <select
                id="annual_income"
                name="annual_income"
                value={formData.annual_income}
                onChange={handleInputChange}
              >
                <option value="">Select Income Range</option>
                <option value="under_25k">Under £25,000</option>
                <option value="25k_50k">£25,000 - £50,000</option>
                <option value="50k_100k">£50,000 - £100,000</option>
                <option value="100k_250k">£100,000 - £250,000</option>
                <option value="over_250k">£250,000+</option>
              </select>
            </div>
          )}

          {isFieldVisible('source_of_funds') && (
            <div className="form-group">
              <label htmlFor="source_of_funds">Source of Funds</label>
              <textarea
                id="source_of_funds"
                name="source_of_funds"
                value={formData.source_of_funds}
                onChange={handleInputChange}
                placeholder="Describe the source of funds for investment"
                rows="3"
              />
            </div>
          )}

          {isFieldVisible('politically_exposed') && (
            <div className="checkbox-section">
              <label htmlFor="politically_exposed">
                <input
                  type="checkbox"
                  id="politically_exposed"
                  name="politically_exposed"
                  checked={formData.politically_exposed}
                  onChange={handleInputChange}
                />
                <span className="checkbox-text">
                  I am a politically exposed person (PEP) or related to one
                </span>
              </label>
            </div>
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
                  value="👤 Individual Customer"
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
                <label>Full Name</label>
                <input
                  type="text"
                  value={`${formData.first_name} ${formData.middle_name} ${formData.last_name}`.replace(/\s+/g, ' ').trim()}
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
            {isFieldVisible('date_of_birth') && (
              <div className="form-row">
                <div className="form-group readonly">
                  <label>Date of Birth</label>
                  <input
                    type="text"
                    value={formData.date_of_birth || 'Not provided'}
                    disabled
                    className="readonly-field"
                  />
                </div>

                <div className="form-group readonly">
                  <label>Nationality</label>
                  <input
                    type="text"
                    value={formData.nationality || 'Not specified'}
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

export default IndividualCustomerForm;