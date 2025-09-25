import React, { useState } from 'react';
import axios from 'axios';
import CustomerWizardSteps from './CustomerWizardSteps';
import IndividualCustomerForm from './IndividualCustomerForm';
import CorporateCustomerForm from './CorporateCustomerForm';

const CustomerRegistrationModal = ({ isOpen, onClose, onCustomerCreated }) => {
  const [customerType, setCustomerType] = useState('individual');
  const [complianceRiskLevel, setComplianceRiskLevel] = useState('low');
  const [showTypeSelection, setShowTypeSelection] = useState(true);
  const [loading, setLoading] = useState(false);
  const [pdfUploading, setPdfUploading] = useState(false);
  const [documentUploads, setDocumentUploads] = useState({});
  const [extractedFormData, setExtractedFormData] = useState({});
  const [currentStep, setCurrentStep] = useState(1);

  const handleTypeSelection = (type) => {
    setCustomerType(type);
    setShowTypeSelection(false);
  };

  const handleBack = () => {
    setShowTypeSelection(true);
    setCustomerType('individual');
    setComplianceRiskLevel('low');
    setCurrentStep(1);
  };

  const generateTestData = async (type) => {
    setLoading(true);
    try {
      const response = await axios.post('http://localhost:8000/customers/generate-test-data', {
        customer_type: type,
        compliance_risk_level: complianceRiskLevel
      });

      if (response.data.success) {
        // The test data is generated on the server, user can continue with form
        console.log('✅ Test data generated successfully!');
      }
    } catch (error) {
      console.error('Failed to generate test data:', error);
      console.error('❌ Failed to generate test data. Please try again or fill in manually.');
    }
    setLoading(false);
  };

  const handlePDFUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setPdfUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('customer_type', customerType);

    try {
      const response = await axios.post('http://localhost:8000/api/customers/extract-pdf', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      if (response.data.success) {
        const extractedData = response.data.mapped_fields || response.data.extracted_data || {};

        // Debug: Log the extracted data
        console.log('PDF extraction successful. Full response:', response.data);
        console.log('PDF extraction successful. Extracted data:', extractedData);

        setDocumentUploads({
          ...documentUploads,
          pdf_form: { name: file.name, data: extractedData }
        });

        // Set the extracted data to be passed to child forms
        setExtractedFormData(extractedData);
      }
    } catch (error) {
      console.error('PDF upload failed:', error);
      console.error('❌ PDF processing failed. Please try again or fill in manually.');
    }
    setPdfUploading(false);
  };

  const handleDocumentUpload = (file, documentType) => {
    console.log(`Document uploaded: ${documentType}`, file.name);
    setDocumentUploads({
      ...documentUploads,
      [documentType]: { name: file.name, file: file }
    });
  };

  const handleCustomerSubmit = async (formData) => {
    setLoading(true);
    try {
      // Create multipart form data
      const multipartData = new FormData();

      // Add customer data as JSON string
      const customerData = { ...formData };
      delete customerData.documents; // Remove documents from customer data

      // Convert empty strings to null for numeric fields to avoid validation errors
      if (customerData.expected_trading_frequency === '') customerData.expected_trading_frequency = null;
      if (customerData.annual_trading_limit === '') customerData.annual_trading_limit = null;
      if (customerData.single_transaction_limit === '') customerData.single_transaction_limit = null;
      if (customerData.initial_deposit === '') customerData.initial_deposit = null;
      if (customerData.annual_income === '') customerData.annual_income = null;
      if (customerData.annual_revenue === '') customerData.annual_revenue = null;

      multipartData.append('customer_data', JSON.stringify(customerData));

      // Add document files
      const documents = formData.documents || {};
      if (documents.proof_of_name?.file) {
        multipartData.append('proof_of_name', documents.proof_of_name.file);
      }
      if (documents.proof_of_address?.file) {
        multipartData.append('proof_of_address', documents.proof_of_address.file);
      }
      if (documents.pdf_form?.file) {
        multipartData.append('pdf_form', documents.pdf_form.file);
      }

      console.log('🔥 STEP 1 - Parent received this data from child form:', formData);
      console.log('🔥 STEP 2 - After processing, sending this to backend:', customerData);

      const response = await axios.post('http://localhost:8000/api/customers/create', multipartData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      if (response.data.success) {
        console.log('🔥 BACKEND RESPONSE - Full response from server:', response.data);

        onCustomerCreated(response.data); // Pass the complete response data including workflow results
        onClose();

        // Show success message
        console.log(`✅ ${customerType === 'individual' ? 'Individual' : 'Corporate'} customer "${formData.first_name || formData.company_name}" created successfully!`);
      }
    } catch (error) {
      console.error('Customer creation failed:', error);

      const errorMessage = error.response?.data?.detail ||
                          error.response?.data?.message ||
                          'Failed to create customer. Please try again.';

      console.error(`❌ ${errorMessage}`);
    }

    setLoading(false);
  };

  const handleClose = () => {
    setShowTypeSelection(true);
    setCustomerType('individual');
    setComplianceRiskLevel('low');
    setDocumentUploads({});
    setCurrentStep(1);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <>
      <div className="modal-overlay">
        <div className="modal-content">
          <div className="modal-header">
            <h2>📝 New Customer Registration{!showTypeSelection && ` - ${customerType === 'individual' ? 'Individual' : 'Corporate'}`}</h2>
            <button className="close-btn" onClick={handleClose} disabled={loading}>✕</button>
          </div>

          {showTypeSelection ? (
            /* Customer Type Selection */
            <div className="type-selection-step">
              <h3>Select Customer Type</h3>

              <div className="customer-type-options">
                <div
                  className={`customer-type-card ${customerType === 'individual' ? 'selected' : ''}`}
                  onClick={() => setCustomerType('individual')}
                >
                  <div className="type-icon">👤</div>
                  <h4>Individual Customer</h4>
                  <p>Personal account for individual investors</p>
                </div>

                <div
                  className={`customer-type-card ${customerType === 'corporate' ? 'selected' : ''}`}
                  onClick={() => setCustomerType('corporate')}
                >
                  <div className="type-icon">🏢</div>
                  <h4>Corporate Customer</h4>
                  <p>Business account for companies and institutions</p>
                </div>
              </div>


              <div className="form-navigation">
                <button
                  type="button"
                  onClick={() => handleTypeSelection(customerType)}
                  className="btn-primary"
                  disabled={loading}
                >
                  Continue with {customerType === 'individual' ? 'Individual' : 'Corporate'} Registration →
                </button>
              </div>
            </div>
          ) : (
            /* Customer Form */
            <>
              {/* Progress Steps */}
              <CustomerWizardSteps step={currentStep} customerType={customerType} />

              {/* Form Container */}
              <form onSubmit={(e) => e.preventDefault()}>

                {/* Dynamic Form Component */}
                {customerType === 'individual' ? (
                  <IndividualCustomerForm
                    complianceRiskLevel={complianceRiskLevel}
                    setComplianceRiskLevel={setComplianceRiskLevel}
                    onSubmit={handleCustomerSubmit}
                    onClose={handleClose}
                    loading={loading}
                    generateTestData={generateTestData}
                    handlePDFUpload={handlePDFUpload}
                    handleDocumentUpload={handleDocumentUpload}
                    pdfUploading={pdfUploading}
                    documentUploads={documentUploads}
                    onBackToTypeSelection={handleBack}
                    initialData={extractedFormData}
                    onStepChange={setCurrentStep}
                  />
                ) : (
                  <CorporateCustomerForm
                    complianceRiskLevel={complianceRiskLevel}
                    setComplianceRiskLevel={setComplianceRiskLevel}
                    onSubmit={handleCustomerSubmit}
                    onClose={handleClose}
                    loading={loading}
                    generateTestData={generateTestData}
                    handlePDFUpload={handlePDFUpload}
                    handleDocumentUpload={handleDocumentUpload}
                    pdfUploading={pdfUploading}
                    documentUploads={documentUploads}
                    onBackToTypeSelection={handleBack}
                    initialData={extractedFormData}
                    onStepChange={setCurrentStep}
                  />
                )}
              </form>
            </>
          )}
        </div>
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
          align-items: flex-start;
          z-index: 1000;
          padding: 80px 20px 20px 20px;
        }

        .modal-content {
          background: white;
          border-radius: 12px;
          width: 100%;
          max-width: 800px;
          max-height: 90vh;
          display: flex;
          flex-direction: column;
          box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
        }

        .modal-header {
          padding: 24px 32px 16px;
          border-bottom: 1px solid #e5e7eb;
          display: flex;
          justify-content: space-between;
          align-items: center;
          position: sticky;
          top: 0;
          background: white;
          z-index: 10;
        }

        .modal-header h2 {
          margin: 0;
          color: #1f2937;
          font-size: 24px;
          font-weight: 700;
        }

        .close-btn {
          background: #f3f4f6;
          border: none;
          border-radius: 8px;
          width: 32px;
          height: 32px;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          font-size: 18px;
          color: #6b7280;
          transition: all 0.2s ease;
        }

        .close-btn:hover {
          background: #e5e7eb;
          color: #374151;
        }

        .close-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        /* Type Selection Styles */
        .type-selection-step {
          padding: 32px;
        }

        .type-selection-step h3 {
          margin: 0 0 24px 0;
          text-align: center;
          color: #1f2937;
          font-size: 20px;
        }

        .customer-type-options {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 20px;
          margin-bottom: 32px;
        }

        .customer-type-card {
          border: 2px solid #e5e7eb;
          border-radius: 12px;
          padding: 24px;
          cursor: pointer;
          transition: all 0.3s ease;
          text-align: center;
          background: #fafafa;
        }

        .customer-type-card:hover {
          border-color: #dc2626;
          box-shadow: 0 8px 25px rgba(220, 38, 38, 0.15);
          transform: translateY(-2px);
        }

        .customer-type-card.selected {
          border-color: #dc2626;
          background: #fef2f2;
          box-shadow: 0 8px 25px rgba(220, 38, 38, 0.15);
        }

        .type-icon {
          font-size: 48px;
          margin-bottom: 12px;
        }

        .customer-type-card h4 {
          margin: 0 0 8px 0;
          color: #1f2937;
          font-size: 18px;
          font-weight: 600;
        }

        .customer-type-card p {
          margin: 0 0 16px 0;
          color: #6b7280;
          font-size: 14px;
        }

        .customer-type-card ul {
          list-style: none;
          padding: 0;
          margin: 0;
          text-align: left;
        }

        .customer-type-card li {
          padding: 4px 0;
          color: #4b5563;
          font-size: 13px;
          position: relative;
          padding-left: 16px;
        }

        .customer-type-card li::before {
          content: "✓";
          position: absolute;
          left: 0;
          color: #10b981;
          font-weight: 600;
        }

        /* Form Header */
        .form-header {
          display: flex;
          justify-content: center;
          align-items: center;
          padding: 16px 32px;
          border-bottom: 1px solid #e5e7eb;
          background: #f9fafb;
        }

        /* New Section Styles */
        .compliance-section,
        .document-section {
          background: #f8fafc;
          border: 1px solid #e2e8f0;
          border-radius: 8px;
          padding: 20px;
          margin: 5px 0 20px 0;
        }

        .compliance-section h4,
        .document-section h4 {
          margin: 0 0 16px 0;
          color: #1e293b;
          font-size: 16px;
          font-weight: 600;
        }

        .document-cards {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
          gap: 16px;
          margin-top: 16px;
        }

        .document-card {
          border: 1px solid #e2e8f0;
          border-radius: 8px;
          padding: 16px;
          background: white;
          transition: all 0.2s ease;
        }

        .document-card:hover {
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
          border-color: #cbd5e1;
        }

        .document-header {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 8px;
        }

        .document-icon {
          font-size: 20px;
        }

        .document-title {
          font-weight: 600;
          color: #1e293b;
          flex: 1;
        }

        .document-status.uploaded {
          color: #059669;
          font-weight: 600;
          font-size: 16px;
        }

        .document-description {
          color: #64748b;
          font-size: 0.875rem;
          margin: 0 0 12px 0;
          line-height: 1.4;
        }

        .document-upload-btn {
          background: #dc2626;
          color: white;
          border: none;
          border-radius: 6px;
          padding: 8px 16px;
          font-size: 0.875rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s ease;
          width: 100%;
        }

        .document-upload-btn:hover:not(:disabled) {
          background: #b91c1c;
          transform: translateY(-1px);
        }

        .document-upload-btn:disabled {
          background: #9ca3af;
          cursor: not-allowed;
          transform: none;
        }

        .filename {
          display: block;
          color: #059669;
          font-size: 0.75rem;
          margin-top: 8px;
          font-weight: 500;
          word-break: break-all;
        }

        .test-data-section {
          margin-top: 16px;
          text-align: center;
        }

        .document-upload-actions {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 8px;
        }

        .btn-back {
          background: #6b7280;
          color: white;
          border: none;
          padding: 8px 16px;
          border-radius: 6px;
          font-size: 14px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .btn-back:hover {
          background: #4b5563;
        }

        .btn-back:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .customer-type-indicator {
          font-weight: 600;
          color: #1f2937;
          font-size: 16px;
        }

        /* Form Styles */
        form {
          padding: 0;
          display: flex;
          flex-direction: column;
          flex: 1;
          min-height: 0;
        }

        .modal-body {
          flex: 1;
          overflow-y: auto;
          padding: 20px 0;
        }

        .form-step {
          padding: 10px 32px 32px 32px;
          margin-bottom: 0;
        }

        .form-step h3 {
          margin: 0 0 20px 0;
          color: #1f2937;
          font-size: 1.125rem;
          font-weight: 600;
          padding-bottom: 8px;
          border-bottom: 2px solid #dc2626;
        }

        .form-step h4 {
          margin: 24px 0 16px 0;
          color: #374151;
          font-size: 16px;
          font-weight: 600;
        }

        .form-group {
          margin-bottom: 20px;
        }

        .form-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 20px;
          margin-bottom: 20px;
        }

        .form-group label {
          display: block;
          margin-bottom: 6px;
          font-weight: 500;
          color: #374151;
          font-size: 14px;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
          width: 100%;
          padding: 10px 12px;
          border: 1px solid #d1d5db;
          border-radius: 6px;
          font-size: 14px;
          transition: border-color 0.2s ease;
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
        }

        .error-text {
          color: #ef4444;
          font-size: 12px;
          margin-top: 4px;
          display: block;
        }

        .field-help {
          display: block;
          font-size: 12px;
          color: #6b7280;
          margin-top: 4px;
        }

        .checkbox-section {
          margin: 16px 0;
        }

        .checkbox-section label {
          display: flex;
          align-items: center;
          gap: 8px;
          cursor: pointer;
          font-weight: normal;
        }

        .checkbox-section input[type="checkbox"] {
          width: auto;
          margin: 0;
        }

        .checkbox-text {
          font-size: 14px;
          color: #374151;
        }

        .readonly-field {
          background: #f9fafb !important;
          color: #6b7280 !important;
          cursor: not-allowed;
        }

        /* Quick Actions */
        .quick-actions-section {
          background: #f8fafc;
          border: 1px solid #e2e8f0;
          border-radius: 8px;
          padding: 20px;
          margin: 20px 0;
        }

        .quick-actions-section h4 {
          margin: 0 0 16px 0;
          color: #1e293b;
          font-size: 16px;
          font-weight: 600;
        }

        .generate-data-section {
          display: flex;
          gap: 12px;
          align-items: center;
          flex-wrap: wrap;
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

        /* Navigation */
        .form-navigation {
          display: flex;
          justify-content: space-between;
          padding: 24px 32px;
          border-top: 1px solid #e5e7eb;
          margin-top: 0;
          background: white;
          border-radius: 0 0 12px 12px;
        }

        .btn-primary {
          background: #dc2626;
          color: white;
          border: none;
          padding: 10px 20px;
          border-radius: 6px;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          display: flex;
          align-items: center;
          gap: 8px;
          transition: all 0.2s ease;
        }

        .btn-primary:hover:not(:disabled) {
          background: #b91c1c;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(220, 38, 38, 0.4);
        }

        .btn-primary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .btn-secondary {
          background: #6b7280;
          color: white;
          border: none;
          padding: 12px 24px;
          border-radius: 8px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .btn-secondary:hover {
          background: #4b5563;
        }

        .btn-secondary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .btn-next {
          background: #16a34a;
          color: white;
          border: none;
          padding: 10px 20px;
          border-radius: 6px;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          display: flex;
          align-items: center;
          gap: 8px;
          transition: all 0.2s ease;
        }

        .btn-next:hover:not(:disabled) {
          background: #15803d;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(22, 163, 74, 0.4);
        }

        .btn-next:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }

        .loading-spinner {
          width: 16px;
          height: 16px;
          border: 2px solid #ffffff;
          border-top: 2px solid transparent;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }

        /* Responsive */
        @media (max-width: 768px) {
          .modal-content {
            margin: 10px;
            max-width: none;
            max-height: 95vh;
          }

          .customer-type-options {
            grid-template-columns: 1fr;
          }

          .form-row {
            grid-template-columns: 1fr;
            gap: 16px;
          }

          .form-header {
            flex-direction: column;
            gap: 12px;
            text-align: center;
          }

          .form-navigation {
            flex-direction: column;
            gap: 12px;
          }
        }
      `}</style>
    </>
  );
};

export default CustomerRegistrationModal;