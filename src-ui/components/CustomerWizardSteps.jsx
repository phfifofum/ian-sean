import React from 'react';

const CustomerWizardSteps = ({ step, customerType }) => {
  return (
    <div className="progress-steps">
      <div className="step-container">
        <div className={`step ${step >= 1 ? 'active' : ''}`}>
          <span className="step-number">1</span>
          <span className="step-label">Setup</span>
        </div>
        <div className={`step ${step >= 2 ? 'active' : ''}`}>
          <span className="step-number">2</span>
          <span className="step-label">{customerType === 'individual' ? 'Personal' : 'Company'}</span>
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
          <span className="step-label">{customerType === 'individual' ? 'Employment' : 'Business'}</span>
        </div>
        <div className={`step ${step >= 7 ? 'active' : ''}`}>
          <span className="step-number">7</span>
          <span className="step-label">KYC Status</span>
        </div>
      </div>

      <style jsx>{`
        .progress-steps {
          margin: 20px 0 30px 0;
          border-bottom: 1px solid #eee;
          padding-bottom: 20px;
        }

        .step-container {
          display: flex;
          justify-content: space-between;
          gap: 10px;
          flex-wrap: wrap;
        }

        .step {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 5px;
          flex: 1;
          min-width: 80px;
          opacity: 0.4;
          transition: opacity 0.3s ease;
        }

        .step.active {
          opacity: 1;
        }

        .step-number {
          width: 30px;
          height: 30px;
          border-radius: 50%;
          background: #e5e7eb;
          color: #6b7280;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 600;
          font-size: 12px;
        }

        .step.active .step-number {
          background: #dc2626;
          color: white;
        }

        .step-label {
          font-size: 11px;
          color: #6b7280;
          text-align: center;
          font-weight: 500;
        }

        .step.active .step-label {
          color: #dc2626;
          font-weight: 600;
        }

        @media (max-width: 768px) {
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
        }
      `}</style>
    </div>
  );
};

export default CustomerWizardSteps;