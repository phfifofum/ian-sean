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

export const formatNewsResponse = (result) => {
  console.log('🎯 Formatting news response:', result);
  
  // If the backend sends a pre-formatted response, use it directly
  if (result.response) {
    return result.response;
  }
  
  // Handle different response structures
  if (result.news_response) {
    return formatNewsContent(result.news_response);
  }
  
  if (result.result) {
    return formatNewsContent(result.result);
  }
  
  // Fallback to basic formatting
  return formatNewsContent(result);
};

const formatNewsContent = (content) => {
  if (typeof content === 'string') {
    return content;
  }
  
  let formatted = `📰 **News Intelligence Report**\n\n`;
  
  // Handle comprehensive news response
  if (content.report_content || content.analysis) {
    formatted += (content.report_content || content.analysis);
    
    // Add sources if available
    if (content.sources && content.sources.length > 0) {
      formatted += `\n\n📚 **Sources Referenced:**\n`;
      content.sources.slice(0, 8).forEach((source, index) => {
        if (source.url) {
          formatted += `${index + 1}. [${source.title || 'Article'}](${source.url})`;
          if (source.source || source.domain) {
            formatted += ` - ${source.source || source.domain}`;
          }
          formatted += `\n`;
        } else {
          formatted += `${index + 1}. ${source.title || source}\n`;
        }
      });
    }
    
    // Add confidence score if available
    if (content.confidence_score) {
      formatted += `\n📊 **Analysis Confidence:** ${Math.round(content.confidence_score * 100)}%`;
    }
    
    return formatted;
  }
  
  // Handle LinkedIn article response
  if (content.article_content || content.content) {
    formatted = `📝 **LinkedIn Article Ready!**\n\n`;
    formatted += `---\n\n`;
    formatted += (content.article_content || content.content);
    formatted += `\n\n---\n\n`;
    
    if (content.word_count) {
      formatted += `📊 **Word Count:** ${content.word_count}\n`;
    }
    if (content.reading_time) {
      formatted += `⏱️ **Reading Time:** ${content.reading_time} minutes\n`;
    }
    
    return formatted;
  }
  
  // Handle short form response
  if (content.summary || content.short_content) {
    formatted = `⚡ **Quick Summary**\n\n`;
    formatted += (content.summary || content.short_content);
    
    if (content.key_points && content.key_points.length > 0) {
      formatted += `\n\n**Key Points:**\n`;
      content.key_points.forEach((point, index) => {
        formatted += `• ${point}\n`;
      });
    }
    
    return formatted;
  }
  
  // Fallback - return as string
  return JSON.stringify(content, null, 2);
};