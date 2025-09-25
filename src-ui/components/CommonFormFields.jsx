import React from 'react';

export const ContactInfoStep = ({ formData, handleInputChange, errors, isFieldVisible }) => (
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
        <label htmlFor="phone">Phone Number *</label>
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

    {isFieldVisible('marketing_consent') && (
      <div className="checkbox-section">
        <label htmlFor="marketing_consent">
          <input
            type="checkbox"
            id="marketing_consent"
            name="marketing_consent"
            checked={formData.marketing_consent}
            onChange={handleInputChange}
          />
          <span className="checkbox-text">I consent to receive marketing communications</span>
        </label>
      </div>
    )}

    {isFieldVisible('price_alerts') && (
      <div className="checkbox-section">
        <label htmlFor="price_alerts">
          <input
            type="checkbox"
            id="price_alerts"
            name="price_alerts"
            checked={formData.price_alerts}
            onChange={handleInputChange}
          />
          <span className="checkbox-text">I want to receive price alerts and market updates</span>
        </label>
      </div>
    )}
  </>
);

export const AddressStep = ({ formData, handleInputChange, errors, isFieldVisible }) => (
  <>
    <div className="form-group">
      <label htmlFor="address_line1">Street Address *</label>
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
        <label htmlFor="postal_code">Postal Code *</label>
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
      <label htmlFor="country">Country *</label>
      <select
        id="country"
        name="country"
        value={formData.country}
        onChange={handleInputChange}
        className={errors.country ? 'error' : ''}
      >
        <option value="">Select Country</option>
        <option value="GBR">🇬🇧 United Kingdom</option>
        <option value="USA">🇺🇸 United States</option>
        <option value="CAN">🇨🇦 Canada</option>
        <option value="AUS">🇦🇺 Australia</option>
        <option value="CHE">🇨🇭 Switzerland</option>
        <option value="DEU">🇩🇪 Germany</option>
        <option value="FRA">🇫🇷 France</option>
        <option value="ITA">🇮🇹 Italy</option>
        <option value="ESP">🇪🇸 Spain</option>
        <option value="NLD">🇳🇱 Netherlands</option>
        <option value="BEL">🇧🇪 Belgium</option>
        <option value="AUT">🇦🇹 Austria</option>
        <option value="SWE">🇸🇪 Sweden</option>
        <option value="NOR">🇳🇴 Norway</option>
        <option value="DNK">🇩🇰 Denmark</option>
        <option value="FIN">🇫🇮 Finland</option>
        <option value="JPN">🇯🇵 Japan</option>
        <option value="SGP">🇸🇬 Singapore</option>
        <option value="HKG">🇭🇰 Hong Kong</option>
        <option value="AUS">🇦🇺 Australia</option>
      </select>
      {errors.country && <span className="error-text">{errors.country}</span>}
    </div>

    <div className="checkbox-section">
      <label htmlFor="mailing_same_as_primary">
        <input
          type="checkbox"
          id="mailing_same_as_primary"
          name="mailing_same_as_primary"
          checked={formData.mailing_same_as_primary}
          onChange={handleInputChange}
        />
        <span className="checkbox-text">Mailing address is the same as primary address</span>
      </label>
    </div>

    {!formData.mailing_same_as_primary && (
      <div className="mailing-address-section">
        <h4>📮 Mailing Address</h4>

        <div className="form-group">
          <label htmlFor="mailing_address_line1">Mailing Street Address</label>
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
            <option value="">Select Country</option>
            <option value="GBR">🇬🇧 United Kingdom</option>
            <option value="USA">🇺🇸 United States</option>
            <option value="CAN">🇨🇦 Canada</option>
            <option value="AUS">🇦🇺 Australia</option>
          </select>
        </div>
      </div>
    )}
  </>
);

export const TradingPreferencesStep = ({ formData, handleInputChange, errors, isFieldVisible }) => (
  <>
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
          <option value="">Select Experience Level</option>
          <option value="beginner">🔰 Beginner (0-1 years)</option>
          <option value="intermediate">📈 Intermediate (1-5 years)</option>
          <option value="advanced">🎯 Advanced (5+ years)</option>
          <option value="expert">💎 Expert (Professional)</option>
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
            <option value="">Select Storage Option</option>
            <option value="allocated">🏦 Allocated Storage</option>
            <option value="pooled">🏢 Pooled Storage</option>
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
        <label htmlFor="initial_deposit">Initial Deposit (GBP)</label>
        <input
          type="number"
          id="initial_deposit"
          name="initial_deposit"
          value={formData.initial_deposit}
          onChange={handleInputChange}
          placeholder="0"
          min="0"
          step="100"
        />
      </div>

      {isFieldVisible('expected_trading_frequency') && (
        <div className="form-group">
          <label htmlFor="expected_trading_frequency">Expected Monthly Transactions</label>
          <input
            type="number"
            id="expected_trading_frequency"
            name="expected_trading_frequency"
            value={formData.expected_trading_frequency}
            onChange={handleInputChange}
            placeholder="0"
            min="0"
            step="1"
          />
        </div>
      )}
    </div>

    {isFieldVisible('annual_trading_limit') && (
      <div className="form-row">
        <div className="form-group">
          <label htmlFor="annual_trading_limit">Annual Trading Limit (GBP)</label>
          <input
            type="number"
            id="annual_trading_limit"
            name="annual_trading_limit"
            value={formData.annual_trading_limit}
            onChange={handleInputChange}
            placeholder="0"
            min="0"
            step="1000"
          />
        </div>

        {isFieldVisible('single_transaction_limit') && (
          <div className="form-group">
            <label htmlFor="single_transaction_limit">Single Transaction Limit (GBP)</label>
            <input
              type="number"
              id="single_transaction_limit"
              name="single_transaction_limit"
              value={formData.single_transaction_limit}
              onChange={handleInputChange}
              placeholder="0"
              min="0"
              step="1000"
            />
          </div>
        )}
      </div>
    )}
  </>
);