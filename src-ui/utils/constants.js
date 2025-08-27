// UI Constants and Configuration

export const AGENT_TYPES = {
  NEWS: {
    COMPREHENSIVE: 'comprehensive',
    LINKEDIN_SHORT: 'linkedin_short',
    LINKEDIN_LONG: 'linkedin_long'
  },
  KYC: {
    COMPLIANCE_QUERY: 'compliance_query',
    CUSTOMER_ONBOARDING: 'customer_onboarding',
    SALES_MONITORING: 'sales_monitoring',
    INVESTIGATIONS: 'investigations'
  }
};

export const VIEW_STATES = {
  HOME: 'home',
  NEWS: 'news',
  KYC: 'kyc'
};

export const MESSAGE_TYPES = {
  USER: 'user',
  ASSISTANT: 'assistant',
  SYSTEM: 'system'
};

export const WORKFLOW_STATES = {
  PENDING: 'pending',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  FAILED: 'failed'
};

export const STYLE_OPTIONS = {
  PROFESSIONAL: 'professional',
  CASUAL: 'casual',
  ENGAGING: 'engaging',
  THOUGHT_LEADERSHIP: 'thought-leadership',
  EDUCATIONAL: 'educational',
  ANALYTICAL: 'analytical'
};

export const TIME_PERIODS = {
  ONE_DAY: 1,
  TWO_DAYS: 2,
  ONE_WEEK: 7,
  TWO_WEEKS: 14,
  ONE_MONTH: 30,
  THREE_MONTHS: 90
};

export const QUICK_SUGGESTIONS = {
  NEWS: {
    COMPREHENSIVE: [
      "gold market trends",
      "silver price analysis", 
      "precious metals outlook",
      "market volatility",
      "central bank policy",
      "inflation impact"
    ],
    LINKEDIN_SHORT: [
      "gold prices today",
      "silver investment", 
      "market volatility",
      "inflation hedge",
      "precious metals",
      "economic outlook"
    ],
    LINKEDIN_LONG: [
      "precious metals investment strategy",
      "gold market 2024 outlook", 
      "inflation hedging techniques",
      "central bank monetary policy",
      "portfolio diversification",
      "economic uncertainty planning"
    ]
  },
  KYC: {
    COMPLIANCE: [
      "customer due diligence requirements",
      "PEP screening procedures", 
      "enhanced due diligence thresholds",
      "suspicious activity reporting",
      "record keeping obligations",
      "sanctions screening process"
    ],
    ONBOARDING: [
      "create new customer",
      "onboarding process overview", 
      "document requirements",
      "risk assessment process",
      "PEP screening",
      "compliance checklist"
    ]
  }
};

export const API_ENDPOINTS = {
  AGENTS_NEWS: '/api/agents/news',
  AGENTS_KYC: '/api/agents/kyc',
  CUSTOMERS_CREATE: '/api/customers/create',
  SALES_CREATE: '/api/sales/create',
  SALES_GENERATE: '/api/dev/kyc/generate-sale',
  SEARCH: '/api/dev/testing/search'
};

export const UI_CONSTANTS = {
  CHARACTER_LIMITS: {
    LINKEDIN_SHORT: 300,
    LINKEDIN_LONG: 3000
  },
  TYPING_DELAY: 1000,
  AUTO_SCROLL_DELAY: 100,
  MESSAGE_FADE_DURATION: 300
};

export const ERROR_MESSAGES = {
  NETWORK_ERROR: 'Network connection failed. Please check your connection and try again.',
  AGENT_UNAVAILABLE: 'This agent is currently unavailable. Please try again later.',
  INVALID_INPUT: 'Please provide a valid input for processing.',
  CUSTOMER_CREATION_FAILED: 'Failed to create customer profile. Please check the information and try again.',
  GENERIC_ERROR: 'An unexpected error occurred. Please try again or contact support.'
};