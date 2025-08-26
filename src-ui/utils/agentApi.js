// API utilities for agent interactions

export const runNewsAgent = async (agentType, query, options = {}) => {
  const { daysBack = 2, style = 'professional' } = options;
  
  try {
    const response = await fetch(`/api/agents/news?query=${encodeURIComponent(query)}&agent_type=${agentType}&days_back=${daysBack}&style=${style}`, {
      method: 'POST'
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'Agent execution failed');
    }

    return { success: true, result: data.result };
  } catch (error) {
    console.error(`News agent (${agentType}) error:`, error);
    return { success: false, error: error.message };
  }
};

export const runKYCAgent = async (triggerType, userQuery, customerData = {}) => {
  try {
    const response = await fetch('/api/agents/kyc', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        request_type: triggerType,
        user_query: userQuery,
        customer_id: customerData?.customer_number,
        customer_data: customerData
      })
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'KYC agent execution failed');
    }

    return { success: true, result: data.result };
  } catch (error) {
    console.error('KYC agent error:', error);
    return { success: false, error: error.message };
  }
};

export const createCustomer = async (customerData) => {
  try {
    const response = await fetch('/api/customers/create', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(customerData)
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'Customer creation failed');
    }

    return { success: true, customer: data.customer };
  } catch (error) {
    console.error('Customer creation error:', error);
    return { success: false, error: error.message };
  }
};

// Format response helpers
export const formatNewsResponse = (result, agentType) => {
  switch (agentType) {
    case 'comprehensive':
      return formatComprehensiveReport(result);
    case 'linkedin_short':
      return formatLinkedInPost(result);
    case 'linkedin_long':
      return formatLinkedInArticle(result);
    default:
      return result.toString();
  }
};

const formatComprehensiveReport = (result) => {
  if (!result.report_content) return result.toString();

  let formatted = `📊 **Comprehensive Market Analysis Report**\n\n`;
  formatted += `**Query:** ${result.query || 'Market Analysis'}\n\n`;
  formatted += `---\n\n`;
  formatted += result.report_content;

  if (result.source_articles && result.source_articles.length > 0) {
    formatted += `\n\n📚 **Sources Referenced:**\n`;
    result.source_articles.slice(0, 5).forEach((article, index) => {
      formatted += `${index + 1}. [${article.title}](${article.url}) - ${article.source}\n`;
    });
  }

  if (result.confidence_score) {
    formatted += `\n\n📈 **Analysis Confidence:** ${Math.round(result.confidence_score * 100)}%`;
  }

  return formatted;
};

const formatLinkedInPost = (result) => {
  if (!result.post_content) return result.toString();

  let formatted = `📱 **Your LinkedIn Post is Ready!**\n\n`;
  formatted += `---\n\n`;
  formatted += `"${result.post_content}"\n\n`;
  formatted += `---\n\n`;
  
  formatted += `📊 **Post Analytics:**\n`;
  formatted += `• Character Count: ${result.character_count || 'N/A'}/300\n`;
  formatted += `• Engagement Score: ${result.engagement_score || 'N/A'}/10\n\n`;

  if (result.hashtags && result.hashtags.length > 0) {
    formatted += `🏷️ **Hashtags:** ${result.hashtags.join(' ')}\n\n`;
  }

  if (result.source_article) {
    formatted += `📚 **Source:** [${result.source_article.title}](${result.source_article.url})\n`;
  }

  return formatted;
};

const formatLinkedInArticle = (result) => {
  if (!result.content) return result.toString();

  let formatted = `📄 **Your LinkedIn Article is Ready!**\n\n`;
  
  if (result.title) {
    formatted += `**Title:** "${result.title}"\n\n`;
  }
  
  formatted += `---\n\n`;
  formatted += result.content;
  formatted += `\n\n---\n\n`;
  
  formatted += `📊 **Article Analytics:**\n`;
  formatted += `• Word Count: ${result.word_count || 'N/A'} words\n`;
  formatted += `• Reading Time: ${result.reading_time || 'N/A'} minutes\n\n`;
  
  // Format sections properly if they exist
  if (result.sections && result.sections.length > 0) {
    formatted += `📋 **Article Structure:**\n`;
    result.sections.forEach((section, index) => {
      formatted += `${index + 1}. **${section.title}**\n`;
      if (section.content) {
        const preview = section.content.trim().substring(0, 100);
        formatted += `   ${preview}${section.content.length > 100 ? '...' : ''}\n`;
      }
    });
    formatted += `\n`;
  }

  return formatted;
};

export const formatKYCResponse = (result) => {
  if (!result.compliance_response) return result.toString();

  const compliance = result.compliance_response;
  
  // If the backend sends a pre-formatted response, use it directly
  if (compliance.response) {
    return compliance.response;
  }
  
  // Otherwise, build formatted response from individual fields
  let formatted = `⚖️ **Compliance Guidance**\n\n`;
  
  if (compliance.primary_answer) {
    formatted += `**Answer:**\n${compliance.primary_answer}\n\n`;
  }

  if (compliance.key_requirements && compliance.key_requirements.length > 0) {
    formatted += `📋 **Key Requirements:**\n`;
    compliance.key_requirements.forEach((req, index) => {
      formatted += `${index + 1}. ${req}\n`;
    });
    formatted += `\n`;
  }

  if (compliance.confidence_score) {
    formatted += `📊 **Confidence Score:** ${Math.round(compliance.confidence_score * 100)}%`;
  }

  return formatted;
};