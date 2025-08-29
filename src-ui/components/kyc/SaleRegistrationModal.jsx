import React, { useState, useEffect } from 'react';
import axios from 'axios';

const SaleRegistrationModal = ({ isOpen, onClose, onSaleCreated }) => {
  const [formData, setFormData] = useState({
    // Required Fields
    sale_reference: '',
    customer_id: '',
    product_id: '',
    
    // Sale Details
    sale_date: new Date().toISOString().split('T')[0], // Default to today
    sale_type: 'standard_sale',
    sale_status: 'pending',
    
    // Quantity and Pricing
    quantity: 1,
    unit_price_usd: 0,
    total_product_value: 0,
    
    // Spot Price Context
    spot_price_at_sale: 0,
    premium_percentage: 0,
    premium_amount: 0,
    
    // Additional Costs
    shipping_cost: 0,
    insurance_cost: 0,
    handling_fee: 0,
    storage_fee: 0,
    other_fees: 0,
    
    // Total Transaction
    subtotal: 0,
    tax_amount: 0,
    total_amount: 0,
    currency: 'USD',
    
    // Payment Information
    payment_method: 'bank_transfer',
    payment_status: 'pending',
    payment_reference: '',
    
    // Delivery Information
    delivery_method: 'vault_storage',
    delivery_address: '',
    storage_location: '',
    vault_account_reference: '',
    
    // Shipping Details
    shipping_carrier: '',
    tracking_number: '',
    shipped_date: null,
    delivery_date: null,
    delivery_confirmation: '',
    
    // Payment Dates
    payment_date: null,
    payment_cleared_date: null,
    
    // Risk and Compliance
    aml_check_required: false,
    aml_check_completed: false,
    source_of_funds_verified: false,
    large_transaction_reported: false,
    
    // Notes
    customer_notes: '',
    internal_notes: '',
    special_instructions: '',
    
    // References
    external_order_id: '',
    crm_reference: '',
    accounting_reference: '',
    
    // Audit Fields
    created_by: 'system',
    updated_by: 'system'
  });

  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [step, setStep] = useState(1);
  const [generatingData, setGeneratingData] = useState(false);
  const [selectedRiskTier, setSelectedRiskTier] = useState('medium');
  const [showRiskSelector, setShowRiskSelector] = useState(false);
  const [success, setSuccess] = useState(false);
  const [customers, setCustomers] = useState([]);
  const [products, setProducts] = useState([]);

  // Options for dropdowns
  const saleTypeOptions = [
    { value: 'standard_sale', label: 'Standard Sale' },
    { value: 'spot_sale', label: 'Spot Sale' },
    { value: 'forward_sale', label: 'Forward Sale' },
    { value: 'layaway', label: 'Layaway' }
  ];

  const riskTierOptions = [
    { value: 'low', label: 'Low Risk', description: 'Standard transactions, UK/EU countries, £1K-£8K' },
    { value: 'medium', label: 'Medium Risk', description: 'International transactions, £8K-£25K' },
    { value: 'high', label: 'High Risk', description: 'High-risk countries, crypto, £25K+' }
  ];

  const saleStatusOptions = [
    { value: 'pending', label: 'Pending' },
    { value: 'confirmed', label: 'Confirmed' },
    { value: 'allocated', label: 'Allocated' },
    { value: 'shipped', label: 'Shipped' },
    { value: 'delivered', label: 'Delivered' },
    { value: 'cancelled', label: 'Cancelled' }
  ];

  const paymentMethodOptions = [
    { value: 'bank_transfer', label: 'Bank Transfer' },
    { value: 'wire_transfer', label: 'Wire Transfer' },
    { value: 'check', label: 'Check' },
    { value: 'cash', label: 'Cash' },
    { value: 'crypto', label: 'Cryptocurrency' },
    { value: 'credit_card', label: 'Credit Card' }
  ];

  const deliveryMethodOptions = [
    { value: 'vault_storage', label: 'Vault Storage' },
    { value: 'allocated_storage', label: 'Allocated Storage' },
    { value: 'home_delivery', label: 'Home Delivery' },
    { value: 'pickup', label: 'Pickup' }
  ];

  // Load customers on mount
  useEffect(() => {
    if (isOpen) {
      console.log('🏁 SaleModal: Modal opened - initializing');
      console.log('📋 SaleModal: Current form data state:');
      console.log(JSON.stringify(formData, null, 2));
      loadCustomers();
      loadProducts();
    }
  }, [isOpen]);

  const loadCustomers = async () => {
    try {
      console.log('🔍 Loading customers from API...');
      const response = await axios.get('/api/customers');
      if (response.data.success) {
        setCustomers(response.data.customers);
        console.log(`✅ Loaded ${response.data.customers.length} customers`);
      } else {
        console.error('Failed to load customers:', response.data);
      }
    } catch (error) {
      console.error('Failed to load customers:', error);
      // Fallback to mock data if API fails
      setCustomers([
        { id: 'customer-1', display_name: 'John Smith', customer_number: 'CUST-001' },
        { id: 'customer-2', display_name: 'Jane Doe', customer_number: 'CUST-002' }
      ]);
    }
  };

  const loadProducts = async () => {
    try {
      console.log('🔍 Loading products from API...');
      const response = await axios.get('/api/products');
      if (response.data.success) {
        setProducts(response.data.products);
        console.log(`✅ Loaded ${response.data.products.length} products`);
      } else {
        console.error('Failed to load products:', response.data);
      }
    } catch (error) {
      console.error('Failed to load products:', error);
      // Fallback to mock data if API fails
      setProducts([
        { id: 'product-1', product_name: '1 oz Gold Bar', product_code: 'GOLD-BAR-1OZ', metal_type: 'gold' },
        { id: 'product-2', product_name: '1 oz Silver Coin', product_code: 'SILVER-COIN-ASE', metal_type: 'silver' }
      ]);
    }
  };

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    const newValue = type === 'checkbox' ? checked : 
                    type === 'number' ? parseFloat(value) || 0 : value;
    
    setFormData({ ...formData, [name]: newValue });
    
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors({ ...errors, [name]: '' });
    }
  };

  const validateStep = (stepNumber) => {
    const newErrors = {};
    
    if (stepNumber === 1) {
      if (!formData.sale_reference.trim()) newErrors.sale_reference = 'Sale reference is required';
      if (!formData.customer_id) newErrors.customer_id = 'Customer is required';
      if (!formData.product_id.trim()) newErrors.product_id = 'Product ID is required';
      if (formData.quantity <= 0) newErrors.quantity = 'Quantity must be greater than 0';
      if (formData.unit_price_usd <= 0) newErrors.unit_price_usd = 'Unit price must be greater than 0';
    }
    
    if (stepNumber === 2) {
      if (!formData.payment_method) newErrors.payment_method = 'Payment method is required';
      if (!formData.delivery_method) newErrors.delivery_method = 'Delivery method is required';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // Helper function to generate proper UUID format
  const generateUUID = () => {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
      const r = Math.random() * 16 | 0;
      const v = c == 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
  };

  const handleGenerateTestData = async (riskLevel = selectedRiskTier) => {
    if (generatingData) return;
    
    setGeneratingData(true);
    setErrors({});
    
    try {
      // Use customer ID from form or generate a proper UUID
      const customerId = formData.customer_id || generateUUID();

      const requestData = {
        customer_id: customerId,
        sale_type: formData.sale_type,
        risk_profile: riskLevel,
        amount_range: 'medium',
        metal_type: 'gold'
      };
      
      console.log('🎲 SaleModal: === GENERATE TEST DATA START ===');
      console.log('📤 SaleModal: Request data for generation:');
      console.log(JSON.stringify(requestData, null, 2));
      console.log('🌐 SaleModal: Making POST request to http://localhost:8000/api/dev/kyc/generate-sale');
      
      const generateStartTime = performance.now();
      const response = await axios.post('http://localhost:8000/api/dev/kyc/generate-sale', requestData);
      const generateEndTime = performance.now();
      
      console.log(`⏱️ SaleModal: Generate request completed in ${(generateEndTime - generateStartTime).toFixed(2)}ms`);
      console.log('📥 SaleModal: Generate response status:', response.status);
      console.log('📥 SaleModal: Generate response data:');
      console.log(JSON.stringify(response.data, null, 2));
      
      if (response.data.success && response.data.sale_data) {
        const saleData = response.data.sale_data;
        console.log('✅ SaleModal: Generation successful, populating form data');
        console.log('📝 SaleModal: Generated sale data fields:');
        console.log('  - sale_reference:', saleData.sale_reference);
        console.log('  - customer_id:', saleData.customer_id);
        console.log('  - product_id:', saleData.product_id);
        console.log('  - total_amount:', saleData.total_amount);
        console.log('  - sale_date (raw):', saleData.sale_date);
        
        // Date conversion logging
        const convertedDate = saleData.sale_date ? 
          (saleData.sale_date.includes('T') ? saleData.sale_date.split('T')[0] : saleData.sale_date.slice(0, 10)) : 
          formData.sale_date;
        console.log('  - sale_date (converted for date picker):', convertedDate);
        
        // Map ALL generated data to form structure - COMPLETE MAPPING
        const newFormData = {
          ...formData,
          sale_reference: saleData.sale_reference || formData.sale_reference,
          customer_id: saleData.customer_id || formData.customer_id,
          product_id: saleData.product_id || formData.product_id,
          sale_date: saleData.sale_date ? 
            (saleData.sale_date.includes('T') ? saleData.sale_date.split('T')[0] : saleData.sale_date.slice(0, 10)) : 
            formData.sale_date,
          sale_type: saleData.sale_type || formData.sale_type,
          sale_status: saleData.sale_status || formData.sale_status,
          quantity: saleData.quantity || formData.quantity,
          unit_price_usd: saleData.unit_price_usd || formData.unit_price_usd,
          total_product_value: saleData.total_product_value || formData.total_product_value,
          spot_price_at_sale: saleData.spot_price_at_sale || formData.spot_price_at_sale,
          premium_percentage: saleData.premium_percentage || formData.premium_percentage,
          premium_amount: saleData.premium_amount || formData.premium_amount,
          shipping_cost: saleData.shipping_cost || formData.shipping_cost,
          insurance_cost: saleData.insurance_cost || formData.insurance_cost,
          handling_fee: saleData.handling_fee || formData.handling_fee,
          storage_fee: saleData.storage_fee || formData.storage_fee,
          other_fees: saleData.other_fees || formData.other_fees,
          subtotal: saleData.subtotal || formData.subtotal,
          tax_amount: saleData.tax_amount || formData.tax_amount,
          total_amount: saleData.total_amount || formData.total_amount,
          currency: saleData.currency || formData.currency,
          payment_method: saleData.payment_method || formData.payment_method,
          payment_status: saleData.payment_status || formData.payment_status,
          payment_reference: saleData.payment_reference || formData.payment_reference,
          delivery_method: saleData.delivery_method || formData.delivery_method,
          delivery_address: saleData.delivery_address || formData.delivery_address,
          storage_location: saleData.storage_location || formData.storage_location,
          vault_account_reference: saleData.vault_account_reference || formData.vault_account_reference,
          shipping_carrier: saleData.shipping_carrier || formData.shipping_carrier,
          tracking_number: saleData.tracking_number || formData.tracking_number,
          aml_check_required: saleData.aml_check_required || formData.aml_check_required,
          aml_check_completed: saleData.aml_check_completed || formData.aml_check_completed,
          source_of_funds_verified: saleData.source_of_funds_verified || formData.source_of_funds_verified,
          large_transaction_reported: saleData.large_transaction_reported || formData.large_transaction_reported,
          customer_notes: saleData.customer_notes || formData.customer_notes,
          internal_notes: saleData.internal_notes || formData.internal_notes,
          special_instructions: saleData.special_instructions || formData.special_instructions,
          external_order_id: saleData.external_order_id || formData.external_order_id,
          crm_reference: saleData.crm_reference || formData.crm_reference,
          accounting_reference: saleData.accounting_reference || formData.accounting_reference
        };
        
        setFormData(newFormData);
        
        console.log('✅ SaleModal: Successfully populated form with generated data');
        console.log('🎯 SaleModal: Form populated with fields:');
        console.log('  - Updated sale_reference:', newFormData.sale_reference);
        console.log('  - Updated customer_id:', newFormData.customer_id);
        console.log('  - Updated product_id:', newFormData.product_id);
        console.log('  - Updated total_amount:', newFormData.total_amount);
        console.log('🎲 SaleModal: === GENERATE TEST DATA COMPLETE ===');
      } else {
        throw new Error(response.data.error || 'Failed to generate sale data');
      }
      
    } catch (error) {
      console.error('💥 SaleModal: Failed to generate test data:', error);
      setErrors({
        ...errors,
        generate: 'Failed to generate test data. Please try again.'
      });
    } finally {
      setGeneratingData(false);
    }
  };


  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateStep(step)) {
      console.log('❌ SaleModal: Validation failed for step', step);
      return;
    }
    
    if (step < 3) {
      console.log(`➡️ SaleModal: Moving to step ${step + 1}`);
      setStep(step + 1);
      return;
    }
    
    console.log('🚀 SaleModal: Starting sale submission process...');
    console.log('📊 SaleModal: Form validation passed for all steps');
    console.log('🔍 SaleModal: Current form data before submission:');
    console.log(JSON.stringify(formData, null, 2));
    
    setLoading(true);
    setErrors({});
    
    try {
      console.log('📤 SaleModal: Making POST request to /api/sales/create');
      console.log('🌐 SaleModal: Request URL: http://localhost:8000/api/sales/create');
      console.log('📝 SaleModal: Request payload:');
      console.log(JSON.stringify(formData, null, 2));
      
      const startTime = performance.now();
      const response = await axios.post('http://localhost:8000/api/sales/create', formData);
      const endTime = performance.now();
      
      console.log(`⏱️ SaleModal: Request completed in ${(endTime - startTime).toFixed(2)}ms`);
      console.log('📥 SaleModal: Response status:', response.status);
      console.log('📥 SaleModal: Response headers:', response.headers);
      console.log('📥 SaleModal: Full response data:');
      console.log(JSON.stringify(response.data, null, 2));
      
      if (response.data.success) {
        console.log('✅ SaleModal: Sale created successfully!');
        console.log('🎯 SaleModal: Sale ID:', response.data.sale?.id);
        console.log('🎯 SaleModal: Sale Reference:', response.data.sale?.sale_reference);
        console.log('🔄 SaleModal: KYC workflow triggered:', response.data.kyc_workflow_result ? 'Yes' : 'No');
        
        setSuccess(true);
        
        if (onSaleCreated) {
          console.log('🔔 SaleModal: Calling onSaleCreated callback');
          onSaleCreated(response.data);
        }
        
        setTimeout(() => {
          console.log('🚪 SaleModal: Auto-closing modal after success');
          handleClose();
        }, 2000);
      } else {
        console.error('❌ SaleModal: Sale creation failed - success=false');
        console.error('❌ SaleModal: Error details:', response.data);
        throw new Error(response.data.error || 'Failed to create sale');
      }
      
    } catch (error) {
      console.error('💥 SaleModal: Sale creation failed with exception');
      console.error('💥 SaleModal: Error object:', error);
      console.error('💥 SaleModal: Error message:', error.message);
      console.error('💥 SaleModal: Response data:', error.response?.data);
      console.error('💥 SaleModal: Response status:', error.response?.status);
      console.error('💥 SaleModal: Response headers:', error.response?.headers);
      
      setErrors({
        submit: error.response?.data?.detail || error.response?.data?.error || error.message || 'Failed to create sale. Please try again.'
      });
    } finally {
      console.log('🏁 SaleModal: Sale submission process completed');
      setLoading(false);
    }
  };

  const handleRiskLevelSelect = async (riskLevel) => {
    console.log(`🎯 SaleModal: handleRiskLevelSelect called with riskLevel: ${riskLevel}`);
    setSelectedRiskTier(riskLevel);
    setShowRiskSelector(false);
    console.log('🎯 SaleModal: About to call handleGenerateTestData...');
    try {
      await handleGenerateTestData(riskLevel);
      console.log('✅ SaleModal: handleGenerateTestData completed successfully');
    } catch (error) {
      console.error('❌ SaleModal: handleGenerateTestData failed:', error);
    }
  };

  const handleClose = () => {
    console.log('🚪 SaleModal: Closing modal and resetting state');
    setStep(1);
    setErrors({});
    setLoading(false);
    setGeneratingData(false);
    setShowRiskSelector(false);
    setSelectedRiskTier('medium');
    setSuccess(false);
    onClose();
  };

  if (!isOpen) return null;

  console.log('🎨 SaleModal: Rendering modal - Step', step, 'Loading:', loading, 'GeneratingData:', generatingData);

  return (
    <div className="modal-overlay" onClick={handleClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>💰 Create New Sale</h2>
          <div className="header-buttons">
            <button 
              type="button"
              className="generate-data-btn" 
              onClick={() => setShowRiskSelector(true)}
              disabled={loading || generatingData}
            >
              {generatingData ? (
                <>
                  <span className="spinner"></span>
                  Generating...
                </>
              ) : (
                '🎲 Generate Test Data'
              )}
            </button>
            <button type="button" className="close-btn" onClick={handleClose} disabled={loading || generatingData}>✕</button>
          </div>
        </div>
        
        <div className="progress-bar">
          <div className="progress-step">
            <div className={`step-circle ${step >= 1 ? 'active' : ''}`}>1</div>
            <span>Basic Info</span>
          </div>
          <div className="progress-line"></div>
          <div className="progress-step">
            <div className={`step-circle ${step >= 2 ? 'active' : ''}`}>2</div>
            <span>Payment & Delivery</span>
          </div>
          <div className="progress-line"></div>
          <div className="progress-step">
            <div className={`step-circle ${step >= 3 ? 'active' : ''}`}>3</div>
            <span>Additional Details</span>
          </div>
        </div>

        {success && (
          <div className="success-message">
            <div className="success-icon">✅</div>
            <h3>Sale Created Successfully!</h3>
            <p>The sale has been created and KYC monitoring workflow has been triggered.</p>
          </div>
        )}

        {!success && (
          <form onSubmit={handleSubmit} className="modal-form">
            
            {/* Step 1: Basic Information */}
            {step === 1 && (
              <div className="form-step">
                <h3>📊 Basic Sale Information</h3>
                
                <div className="form-group">
                  <label htmlFor="sale_reference">Sale Reference *</label>
                  <input
                    type="text"
                    id="sale_reference"
                    name="sale_reference"
                    value={formData.sale_reference}
                    onChange={handleInputChange}
                    placeholder="TXN-20250827-00001"
                    required
                  />
                  {errors.sale_reference && <span className="error">{errors.sale_reference}</span>}
                </div>

                <div className="form-group">
                  <label htmlFor="customer_id">Customer ID *</label>
                  <input
                    type="text"
                    id="customer_id"
                    name="customer_id"
                    value={formData.customer_id}
                    onChange={handleInputChange}
                    placeholder="UUID or leave blank to auto-generate"
                    required
                  />
                  {errors.customer_id && <span className="error">{errors.customer_id}</span>}
                </div>

                <div className="form-group">
                  <label htmlFor="product_id">Product ID *</label>
                  <input
                    type="text"
                    id="product_id"
                    name="product_id"
                    value={formData.product_id}
                    onChange={handleInputChange}
                    placeholder="UUID or leave blank to auto-generate"
                    required
                  />
                  {errors.product_id && <span className="error">{errors.product_id}</span>}
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="sale_type">Sale Type</label>
                    <select
                      id="sale_type"
                      name="sale_type"
                      value={formData.sale_type}
                      onChange={handleInputChange}
                    >
                      {saleTypeOptions.map(option => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group">
                    <label htmlFor="sale_date">Sale Date</label>
                    <input
                      type="date"
                      id="sale_date"
                      name="sale_date"
                      value={formData.sale_date}
                      onChange={handleInputChange}
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="quantity">Quantity *</label>
                    <input
                      type="number"
                      id="quantity"
                      name="quantity"
                      value={formData.quantity}
                      onChange={handleInputChange}
                      min="1"
                      required
                    />
                    {errors.quantity && <span className="error">{errors.quantity}</span>}
                  </div>

                  <div className="form-group">
                    <label htmlFor="unit_price_usd">Unit Price (USD) *</label>
                    <input
                      type="number"
                      id="unit_price_usd"
                      name="unit_price_usd"
                      value={formData.unit_price_usd}
                      onChange={handleInputChange}
                      step="0.01"
                      min="0"
                      required
                    />
                    {errors.unit_price_usd && <span className="error">{errors.unit_price_usd}</span>}
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="spot_price_at_sale">Spot Price at Sale</label>
                    <input
                      type="number"
                      id="spot_price_at_sale"
                      name="spot_price_at_sale"
                      value={formData.spot_price_at_sale}
                      onChange={handleInputChange}
                      step="0.01"
                      min="0"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="premium_percentage">Premium %</label>
                    <input
                      type="number"
                      id="premium_percentage"
                      name="premium_percentage"
                      value={formData.premium_percentage}
                      onChange={handleInputChange}
                      step="0.01"
                      min="0"
                    />
                  </div>
                </div>

                <div className="form-group">
                  <label htmlFor="total_amount">Total Amount (USD)</label>
                  <input
                    type="number"
                    id="total_amount"
                    name="total_amount"
                    value={formData.total_amount}
                    onChange={handleInputChange}
                    step="0.01"
                    min="0"
                  />
                </div>
              </div>
            )}

            {/* Step 2: Payment & Delivery */}
            {step === 2 && (
              <div className="form-step">
                <h3>💳 Payment & Delivery</h3>
                
                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="payment_method">Payment Method *</label>
                    <select
                      id="payment_method"
                      name="payment_method"
                      value={formData.payment_method}
                      onChange={handleInputChange}
                      required
                    >
                      {paymentMethodOptions.map(option => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                    {errors.payment_method && <span className="error">{errors.payment_method}</span>}
                  </div>

                  <div className="form-group">
                    <label htmlFor="delivery_method">Delivery Method *</label>
                    <select
                      id="delivery_method"
                      name="delivery_method"
                      value={formData.delivery_method}
                      onChange={handleInputChange}
                      required
                    >
                      {deliveryMethodOptions.map(option => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                    {errors.delivery_method && <span className="error">{errors.delivery_method}</span>}
                  </div>
                </div>

                <div className="form-group">
                  <label htmlFor="delivery_address">Delivery Address</label>
                  <textarea
                    id="delivery_address"
                    name="delivery_address"
                    value={formData.delivery_address}
                    onChange={handleInputChange}
                    rows="3"
                    placeholder="Enter delivery address if applicable"
                  />
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="payment_reference">Payment Reference</label>
                    <input
                      type="text"
                      id="payment_reference"
                      name="payment_reference"
                      value={formData.payment_reference}
                      onChange={handleInputChange}
                      placeholder="Payment reference number"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="storage_location">Storage Location</label>
                    <input
                      type="text"
                      id="storage_location"
                      name="storage_location"
                      value={formData.storage_location}
                      onChange={handleInputChange}
                      placeholder="Vault or storage location"
                    />
                  </div>
                </div>

                <h4>📦 Additional Costs</h4>
                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="shipping_cost">Shipping Cost</label>
                    <input
                      type="number"
                      id="shipping_cost"
                      name="shipping_cost"
                      value={formData.shipping_cost}
                      onChange={handleInputChange}
                      step="0.01"
                      min="0"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="insurance_cost">Insurance Cost</label>
                    <input
                      type="number"
                      id="insurance_cost"
                      name="insurance_cost"
                      value={formData.insurance_cost}
                      onChange={handleInputChange}
                      step="0.01"
                      min="0"
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Step 3: Additional Details */}
            {step === 3 && (
              <div className="form-step">
                <h3>📋 Additional Details</h3>
                
                <div className="form-group">
                  <label htmlFor="customer_notes">Customer Notes</label>
                  <textarea
                    id="customer_notes"
                    name="customer_notes"
                    value={formData.customer_notes}
                    onChange={handleInputChange}
                    rows="3"
                    placeholder="Any notes from the customer"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="internal_notes">Internal Notes</label>
                  <textarea
                    id="internal_notes"
                    name="internal_notes"
                    value={formData.internal_notes}
                    onChange={handleInputChange}
                    rows="3"
                    placeholder="Internal notes for staff"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="special_instructions">Special Instructions</label>
                  <textarea
                    id="special_instructions"
                    name="special_instructions"
                    value={formData.special_instructions}
                    onChange={handleInputChange}
                    rows="3"
                    placeholder="Any special handling instructions"
                  />
                </div>

                <h4>🔒 Compliance Flags</h4>
                <div className="checkbox-group">
                  <label>
                    <input
                      type="checkbox"
                      name="aml_check_required"
                      checked={formData.aml_check_required}
                      onChange={handleInputChange}
                    />
                    AML Check Required
                  </label>
                  
                  <label>
                    <input
                      type="checkbox"
                      name="source_of_funds_verified"
                      checked={formData.source_of_funds_verified}
                      onChange={handleInputChange}
                    />
                    Source of Funds Verified
                  </label>
                  
                  <label>
                    <input
                      type="checkbox"
                      name="large_transaction_reported"
                      checked={formData.large_transaction_reported}
                      onChange={handleInputChange}
                    />
                    Large Transaction Reported
                  </label>
                </div>
              </div>
            )}

            {errors.submit && (
              <div className="error-message">
                <strong>Error:</strong> {errors.submit}
              </div>
            )}

            {errors.generate && (
              <div className="error-message">
                <strong>Generation Error:</strong> {errors.generate}
              </div>
            )}

            <div className="modal-footer">
              {step > 1 && (
                <button 
                  type="button" 
                  className="back-btn"
                  onClick={() => setStep(step - 1)}
                  disabled={loading}
                >
                  ← Back
                </button>
              )}
              <button 
                type="submit" 
                className="submit-btn"
                disabled={loading || generatingData}
              >
                {loading ? (
                  <>
                    <span className="spinner"></span>
                    {step === 3 ? 'Creating Sale...' : 'Processing...'}
                  </>
                ) : (
                  step === 3 ? 'Create Sale' : 'Next →'
                )}
              </button>
            </div>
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

        /* Risk Selector Popup Styles */
        .risk-selector-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.7);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 10000;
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
          width: 40px;
          height: 40px;
          cursor: pointer;
          font-size: 18px;
          font-weight: bold;
        }

        .risk-options {
          padding: 24px;
          display: flex;
          flex-direction: column;
          gap: 16px;
        }

        .risk-option {
          display: flex;
          align-items: center;
          padding: 20px;
          border: 2px solid #e9ecef;
          border-radius: 12px;
          cursor: pointer;
          transition: all 0.3s ease;
          background: white;
        }

        .risk-option:hover {
          border-color: #990F3D;
          background: #f8f9fa;
          transform: translateY(-2px);
          box-shadow: 0 4px 20px rgba(153, 15, 61, 0.15);
        }

        .risk-icon {
          font-size: 48px;
          margin-right: 20px;
          flex-shrink: 0;
        }

        .risk-details h4 {
          margin: 0 0 8px 0;
          color: #333;
          font-size: 18px;
          font-weight: 600;
        }

        .risk-details p {
          margin: 4px 0;
          color: #666;
          font-size: 14px;
        }

        .risk-details small {
          color: #999;
          font-size: 12px;
          font-style: italic;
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
          display: flex;
          justify-content: space-between;
          align-items: center;
          position: relative;
        }

        .progress-step {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 8px;
          flex: 1;
        }

        .step-circle {
          width: 40px;
          height: 40px;
          border-radius: 50%;
          background: #e9ecef;
          color: #6c757d;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 600;
          font-size: 16px;
          transition: all 0.3s ease;
        }

        .step-circle.active {
          background: #990F3D;
          color: white;
        }

        .progress-step span {
          font-size: 12px;
          color: #6c757d;
          font-weight: 500;
          text-align: center;
        }

        .progress-line {
          height: 2px;
          background: #e9ecef;
          flex: 1;
          margin: 0 10px;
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

        .form-step h4 {
          color: #495057;
          font-size: 16px;
          font-weight: 600;
          margin: 24px 0 16px 0;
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
          min-height: 80px;
        }

        .checkbox-group {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 12px;
          margin-top: 12px;
        }

        .checkbox-group label {
          display: flex;
          align-items: center;
          gap: 8px;
          font-weight: 500;
          cursor: pointer;
          padding: 8px;
          border-radius: 6px;
          transition: background-color 0.2s ease;
        }

        .checkbox-group label:hover {
          background-color: #f8f9fa;
        }

        .checkbox-group input[type="checkbox"] {
          width: auto;
          margin: 0;
        }

        .error {
          color: #dc3545;
          font-size: 12px;
          margin-top: 4px;
          display: block;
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
          justify-content: space-between;
          align-items: center;
          padding: 24px;
          border-top: 1px solid #e9ecef;
          background: #f8f9fa;
          border-radius: 0 0 12px 12px;
        }

        .back-btn {
          background: #6c757d;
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
        }

        .back-btn:hover:not(:disabled) {
          background: #5a6268;
          transform: translateY(-1px);
        }

        .back-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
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
          min-width: 140px;
          justify-content: center;
        }

        .submit-btn:hover:not(:disabled) {
          background: #7a0c31;
          transform: translateY(-1px);
        }

        .submit-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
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

          .checkbox-group {
            grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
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

          .progress-bar {
            padding: 15px;
          }

          .step-circle {
            width: 32px;
            height: 32px;
            font-size: 14px;
          }

          .progress-step span {
            font-size: 11px;
          }
        }
      `}</style>
      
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
                onClick={(e) => {
                  e.stopPropagation();
                  if (!generatingData) {
                    console.log('🟢 SaleModal: Low risk selected');
                    handleRiskLevelSelect('low');
                  }
                }}
              >
                <div className="risk-icon">🟢</div>
                <div className="risk-details">
                  <h4>Low Risk Sale</h4>
                  <p>Standard transactions, UK/EU regions</p>
                  <p>Amount range: £1,000 - £8,000</p>
                  <p>Standard payment methods</p>
                  <small>Legitimate businesses, established banks</small>
                </div>
              </div>
              
              <div 
                className="risk-option medium"
                onClick={(e) => {
                  e.stopPropagation();
                  if (!generatingData) {
                    console.log('🟡 SaleModal: Medium risk selected');
                    handleRiskLevelSelect('medium');
                  }
                }}
              >
                <div className="risk-icon">🟡</div>
                <div className="risk-details">
                  <h4>Medium Risk Sale</h4>
                  <p>International transactions, wire transfers</p>
                  <p>Amount range: £8,000 - £25,000</p>
                  <p>Some offshore involvement</p>
                  <small>Investment firms, international companies</small>
                </div>
              </div>
              
              <div 
                className="risk-option high"
                onClick={(e) => {
                  e.stopPropagation();
                  if (!generatingData) {
                    console.log('🔴 SaleModal: High risk selected');
                    handleRiskLevelSelect('high');
                  }
                }}
              >
                <div className="risk-icon">🔴</div>
                <div className="risk-details">
                  <h4>High Risk Sale</h4>
                  <p>High-risk countries, cryptocurrency</p>
                  <p>Amount range: £25,000+</p>
                  <p>Unusual payment methods</p>
                  <small>Sanctions jurisdictions, shell companies</small>
                </div>
              </div>
            </div>
            
            {generatingData && (
              <div className="generating-overlay">
                <div className="generating-message">
                  <span className="spinner-large"></span>
                  <p>Generating {selectedRiskTier} risk sale data...</p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default SaleRegistrationModal;