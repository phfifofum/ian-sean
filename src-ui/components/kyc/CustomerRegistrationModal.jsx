import React, { useState } from 'react';
import axios from 'axios';

const CustomerRegistrationModal = ({ isOpen, onClose, onCustomerCreated }) => {
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    middle_name: '',
    email: '',
    phone: '',
    date_of_birth: '',
    address_line1: '',
    address_line2: '',
    city: '',
    postal_code: '',
    country: '',
    nationality: '',
    trading_experience: 'novice',
    expected_monthly_volume: '',
    preferred_metals: [],
    investment_objectives: '',
    occupation: '',
    employer_name: '',
    employment_status: 'employed',
    annual_income_range: '',
    source_of_wealth: '',
    is_pep: false
  });

  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [step, setStep] = useState(1);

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

  const annualIncomeOptions = [
    { value: '0-25000', label: '£0 - £25,000' },
    { value: '25000-50000', label: '£25,001 - £50,000' },
    { value: '50000-100000', label: '£50,001 - £100,000' },
    { value: '100000-250000', label: '£100,001 - £250,000' },
    { value: '250000+', label: '£250,000+' }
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
    if (validateStep(step)) {
      setStep(step + 1);
    }
  };

  const handlePrevious = () => {
    setStep(step - 1);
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
        expected_monthly_volume: formData.expected_monthly_volume ? parseFloat(formData.expected_monthly_volume) : null
      };
      
      const response = await axios.post('/api/customers/create', apiData);
      
      if (response.data.success) {
        // Notify parent component that customer was created
        onCustomerCreated({
          customer_id: response.data.customer_id,
          customer_number: response.data.customer_number,
          name: `${formData.first_name} ${formData.last_name}`,
          email: formData.email,
          workflow_triggered: response.data.kyc_workflow_triggered
        });
        
        // Reset form and close modal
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
      }
    } catch (error) {
      console.error('Customer creation failed:', error);
      setErrors({
        submit: error.response?.data?.detail || 'Failed to create customer. Please try again.'
      });
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      onClose();
      setErrors({});
      setStep(1);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h2>📝 New Customer Registration</h2>
          <button className="close-btn" onClick={handleClose} disabled={loading}>✕</button>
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
          {step === 1 && (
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

          {step === 2 && (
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

          {step === 3 && (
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
                        checked={formData.preferred_metals.includes(metal)}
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

          {step === 4 && (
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
                  <select
                    id="annual_income_range"
                    name="annual_income_range"
                    value={formData.annual_income_range}
                    onChange={handleInputChange}
                  >
                    <option value="">Select income range</option>
                    {annualIncomeOptions.map(option => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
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
            
            {step < 4 ? (
              <button
                type="button"
                className="btn-primary"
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
  );
};

export default CustomerRegistrationModal;