import React, { useState, useEffect } from 'react';
import axios from 'axios';

const CustomerServiceScenarioModal = ({ isOpen, onClose, onScenarioSubmitted, initialScenarioType }) => {
  const [scenarioData, setScenarioData] = useState({
    inquiry_text: '',
    customer_name: '',
    customer_id: ''
  });
  const [generatingData, setGeneratingData] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  // Reset and auto-generate when modal opens
  useEffect(() => {
    if (isOpen && initialScenarioType) {
      console.log('🎯 CustomerServiceModal: Auto-generating scenario for:', initialScenarioType);
      setScenarioData({ inquiry_text: '', customer_name: '', customer_id: '' });
      setError('');
      setSuccess(false);
      handleGenerateScenario(initialScenarioType);
    }
  }, [isOpen, initialScenarioType]);

  const handleGenerateScenario = async (scenarioType) => {
    if (generatingData) return;
    
    setGeneratingData(true);
    setError('');
    
    try {
      const requestData = {
        scenario_type: scenarioType,
        complexity: 'standard',
        customer_preference: 'any'
      };
      
      console.log('🎲 CustomerServiceModal: Generating scenario:', requestData);
      
      const response = await axios.post('http://localhost:8000/api/dev/operations/generate-scenario', requestData);
      
      if (response.data.success && response.data.scenario) {
        const scenario = response.data.scenario;
        setScenarioData({
          inquiry_text: scenario.inquiry_text || scenario.query_text || '',
          customer_name: scenario.customer_name || '',
          customer_id: scenario.customer_id || ''
        });
        console.log('✅ CustomerServiceModal: Scenario generated successfully');
      } else {
        console.error('❌ CustomerServiceModal: API returned error:', response.data.error);
        throw new Error(response.data.error || 'Failed to generate scenario');
      }
      
    } catch (error) {
      console.error('💥 CustomerServiceModal: Failed to generate scenario:', error);
      setError(error.response?.data?.error || error.message || 'Failed to generate scenario. Please try again.');
    } finally {
      setGeneratingData(false);
    }
  };

  const handleSubmit = () => {
    if (!scenarioData.inquiry_text.trim()) {
      setError('No query text available to submit');
      return;
    }
    
    console.log('🚀 CustomerServiceModal: Submitting query to operations agent');
    
    setSuccess(true);
    
    if (onScenarioSubmitted) {
      onScenarioSubmitted({
        query: scenarioData.inquiry_text,
        context: {
          trigger_type: "customer_service_scenario",
          scenario_type: initialScenarioType,
          customer_id: scenarioData.customer_id,
          customer_name: scenarioData.customer_name
        }
      });
    }
    
    setTimeout(() => {
      handleClose();
    }, 1500);
  };

  const handleClose = () => {
    console.log('🚪 CustomerServiceModal: Closing modal');
    setScenarioData({ inquiry_text: '', customer_name: '', customer_id: '' });
    setError('');
    setGeneratingData(false);
    setSuccess(false);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={handleClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>🎯 Customer Service Scenario</h2>
          <div className="header-buttons">
            <button 
              type="button"
              className="generate-data-btn" 
              onClick={() => handleGenerateScenario(initialScenarioType)}
              disabled={generatingData}
            >
              {generatingData ? (
                <>
                  <span className="spinner"></span>
                  Generating...
                </>
              ) : (
                '🔄 Regenerate Scenario'
              )}
            </button>
            <button type="button" className="close-btn" onClick={handleClose} disabled={generatingData}>✕</button>
          </div>
        </div>

        {success && (
          <div className="success-message">
            <div className="success-icon">✅</div>
            <h3>Scenario Submitted Successfully!</h3>
            <p>The customer service scenario has been sent to the operations agent.</p>
          </div>
        )}

        {!success && (
          <form onSubmit={(e) => { e.preventDefault(); handleSubmit(); }} className="modal-form">
            {generatingData && (
              <div style={{ 
                textAlign: 'center', 
                padding: '60px 40px',
                color: '#4a5568'
              }}>
                <div style={{ 
                  fontSize: '3rem', 
                  marginBottom: '20px',
                  animation: 'spin 1s linear infinite'
                }}>
                  ⚙️
                </div>
                <p style={{ margin: 0, fontSize: '1.2rem', fontWeight: '500' }}>
                  Generating customer service scenario...
                </p>
              </div>
            )}

            {scenarioData.inquiry_text && !generatingData && (
              <div className="form-step">
                <h3>📋 Generated Customer Query</h3>
                
                <div className="form-group">
                  <label htmlFor="query_text">Customer Inquiry *</label>
                  <textarea
                    id="query_text"
                    name="query_text"
                    value={scenarioData.inquiry_text}
                    readOnly
                    rows="6"
                    style={{
                      background: '#f7fafc',
                      border: '2px solid #e2e8f0',
                      borderRadius: '8px',
                      fontSize: '0.95rem',
                      lineHeight: '1.6',
                      color: '#2d3748'
                    }}
                  />
                </div>

                {scenarioData.customer_name && (
                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="customer_name">Customer Name</label>
                      <input
                        type="text"
                        id="customer_name"
                        name="customer_name"
                        value={scenarioData.customer_name}
                        readOnly
                        style={{ background: '#f8f9fa', color: '#6c757d' }}
                      />
                    </div>

                    <div className="form-group">
                      <label htmlFor="customer_id">Customer ID</label>
                      <input
                        type="text"
                        id="customer_id"
                        name="customer_id"
                        value={scenarioData.customer_id}
                        readOnly
                        style={{ background: '#f8f9fa', color: '#6c757d' }}
                      />
                    </div>
                  </div>
                )}
              </div>
            )}

            {error && (
              <div className="error-message">
                <strong>Error:</strong> {error}
              </div>
            )}

            {scenarioData.inquiry_text && !generatingData && (
              <div className="modal-footer">
                <button 
                  type="button"
                  onClick={handleClose}
                  className="cancel-btn"
                >
                  Cancel
                </button>
                <button 
                  type="submit" 
                  className="submit-btn"
                >
                  🚀 Submit to Operations Agent
                </button>
              </div>
            )}
          </form>
        )}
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

        .success-message {
          text-align: center;
          padding: 60px 40px;
          background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        }

        .success-icon {
          font-size: 64px;
          margin-bottom: 20px;
        }

        .success-message h3 {
          color: #28a745;
          font-size: 28px;
          font-weight: 600;
          margin-bottom: 12px;
        }

        .success-message p {
          color: #6c757d;
          font-size: 16px;
          line-height: 1.6;
          margin-bottom: 0;
        }

        .modal-form {
          padding: 24px;
        }

        .form-step h3 {
          color: #333;
          font-size: 20px;
          font-weight: 600;
          margin-bottom: 20px;
          display: flex;
          align-items: center;
          gap: 8px;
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
          margin-bottom: 8px;
          font-weight: 600;
          color: #333;
          font-size: 14px;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
          width: 100%;
          padding: 12px 16px;
          border: 2px solid #e9ecef;
          border-radius: 8px;
          font-size: 14px;
          transition: all 0.3s ease;
          background: white;
          box-sizing: border-box;
        }

        .form-group input:focus,
        .form-group select:focus,
        .form-group textarea:focus {
          outline: none;
          border-color: #990F3D;
          box-shadow: 0 0 0 3px rgba(153, 15, 61, 0.1);
        }

        .form-group textarea {
          resize: vertical;
          min-height: 100px;
        }

        .error-message {
          background: #f8d7da;
          color: #721c24;
          padding: 12px 16px;
          border-radius: 6px;
          margin-bottom: 16px;
          border: 1px solid #f5c6cb;
        }

        .modal-footer {
          display: flex;
          justify-content: flex-end;
          align-items: center;
          gap: 16px;
          padding: 24px;
          border-top: 1px solid #e9ecef;
          background: #f8f9fa;
          border-radius: 0 0 12px 12px;
        }

        .cancel-btn {
          background: #6c757d;
          color: white;
          border: none;
          padding: 12px 24px;
          border-radius: 6px;
          cursor: pointer;
          font-size: 14px;
          font-weight: 600;
          transition: all 0.3s ease;
        }

        .cancel-btn:hover {
          background: #5a6268;
          transform: translateY(-1px);
        }

        .submit-btn {
          background: #990F3D;
          color: white;
          border: none;
          padding: 12px 24px;
          border-radius: 6px;
          cursor: pointer;
          font-size: 14px;
          font-weight: 600;
          transition: all 0.3s ease;
          display: flex;
          align-items: center;
          gap: 8px;
          min-width: 200px;
          justify-content: center;
        }

        .submit-btn:hover {
          background: #7a0c31;
          transform: translateY(-1px);
        }

        .spinner {
          width: 16px;
          height: 16px;
          border: 2px solid transparent;
          border-top: 2px solid currentColor;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          to { transform: rotate(360deg); }
        }

        /* Mobile Responsiveness */
        @media (max-width: 768px) {
          .modal-overlay {
            padding: 10px;
          }

          .modal-content {
            margin: 10px;
            max-height: calc(100vh - 20px);
          }

          .form-row {
            grid-template-columns: 1fr;
          }

          .modal-header {
            flex-direction: column;
            gap: 12px;
            align-items: flex-start;
          }

          .header-buttons {
            width: 100%;
            justify-content: space-between;
          }

          .modal-footer {
            flex-direction: column;
            gap: 12px;
          }

          .cancel-btn,
          .submit-btn {
            width: 100%;
            justify-content: center;
          }
        }
      `}</style>
    </div>
  );
};

export default CustomerServiceScenarioModal;