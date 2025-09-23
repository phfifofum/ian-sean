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

  // Add document sources from references array
  if (compliance.references && compliance.references.length > 0) {
    // Filter to only elasticsearch_direct sources (actual documents)
    const documentRefs = compliance.references.filter(ref =>
      ref.type === 'elasticsearch_direct' && ref.title
    );

    if (documentRefs.length > 0) {
      formatted += `📚 **Knowledge Base Results:** Found ${documentRefs.length} highly relevant documents covering risk assessment procedures:\n\n`;
      documentRefs.slice(0, 8).forEach((ref, index) => {
        formatted += `• **${ref.title}**`;
        if (ref.source && ref.source !== ref.title) {
          formatted += ` - ${ref.source}`;
        }
        formatted += `\n`;
      });
      formatted += `\nThese documents provide comprehensive coverage of risk assessment methodology and implementation.\n\n`;
    }
  }

  if (compliance.confidence_score) {
    formatted += `📊 **Confidence Score:** ${Math.round(compliance.confidence_score * 100)}%`;
  }

  return formatted;
};

export const formatNewsResponse = (apiResponse) => {
  console.log('🎯 Formatting news response:', apiResponse);
  
  // Handle the new simplified API structure: {success, query, result}
  if (apiResponse.result) {
    const workflowResult = apiResponse.result;
    
    // Check if workflow completed successfully with content
    if (workflowResult.workflow_status === "completed") {
      
      // If there are error details, show error message
      if (workflowResult.error_details) {
        return `❌ **Processing Failed**

The news intelligence system encountered technical issues while processing your query: "${apiResponse.query}"

**Error Details**: ${workflowResult.error_details}

**Agent Status**:
• Comprehensive Agent: ${workflowResult.comprehensive_agent_status || 'unknown'}
• LinkedIn Agent: ${workflowResult.linkedin_agent_status || 'unknown'}  
• Short Form Agent: ${workflowResult.short_form_agent_status || 'unknown'}
• Daily Crawl Agent: ${workflowResult.daily_crawl_agent_status || 'unknown'}

Please ensure the backend services are properly configured and try again.`;
      }
      
      // Check for successful content in different formats
      if (workflowResult.comprehensive_report && workflowResult.comprehensive_report.content) {
        return formatComprehensiveReport(workflowResult.comprehensive_report, workflowResult.sources_used);
      }
      
      if (workflowResult.linkedin_content && workflowResult.linkedin_content.content) {
        return formatLinkedInContent(workflowResult.linkedin_content, workflowResult.sources_used);
      }
      
      if (workflowResult.short_content && workflowResult.short_content.summary) {
        return formatShortContent(workflowResult.short_content, workflowResult.key_takeaways, workflowResult.sources_used);
      }
      
      // If workflow completed but no content found
      return `⚠️ **Processing Completed**

Your query "${apiResponse.query}" was processed successfully, but no content was generated.

**Workflow Status**: ${workflowResult.workflow_status}
**Assigned Agent**: ${workflowResult.assigned_agent || 'none'}

This might indicate that no relevant information was found or the content generation step didn't produce results. Please try rephrasing your query or check the service logs.`;
    }
  }
  
  // If the backend sends a pre-formatted response, use it directly
  if (apiResponse.response) {
    return apiResponse.response;
  }
  
  // Handle different response structures (legacy support)
  if (apiResponse.news_response) {
    return formatNewsContent(apiResponse.news_response);
  }
  
  // Fallback to basic formatting
  return formatNewsContent(apiResponse);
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

// Helper functions for formatting different content types
const formatComprehensiveReport = (report, sources_used) => {
  let formatted = `📊 **Comprehensive Market Analysis**\n\n`;
  
  formatted += report.content;
  
  // Add clickable source links at the bottom
  if (sources_used && sources_used.length > 0) {
    formatted += `\n\n---\n\n📚 **Sources**:\n\n`;
    sources_used.forEach((source, index) => {
      const title = source.title || 'Article';
      const url = source.url || '#';
      formatted += `${index + 1}. [${title}](${url})\n`;
    });
  } else if (report.sources_found && report.sources_found > 0) {
    formatted += `\n\n📚 **Sources Analyzed**: ${report.sources_found} articles`;
  }
  
  if (report.processing_time) {
    formatted += `\n⏱️ **Analysis Time**: ${report.processing_time}`;
  }
  
  return formatted;
};

const formatLinkedInContent = (content, sources_used) => {
  let formatted = `📝 **LinkedIn Article Ready!**\n\n`;
  formatted += `---\n\n`;
  formatted += content.content;
  formatted += `\n\n---\n\n`;
  
  if (content.word_count) {
    formatted += `📊 **Word Count**: ${content.word_count}\n`;
  }
  if (content.engagement_strategy) {
    formatted += `🎯 **Engagement**: ${content.engagement_strategy}\n`;
  }
  
  // Add clickable source links at the bottom
  if (sources_used && sources_used.length > 0) {
    formatted += `\n📚 **Sources**:\n\n`;
    sources_used.forEach((source, index) => {
      const title = source.title || 'Article';
      const url = source.url || '#';
      formatted += `${index + 1}. [${title}](${url})\n`;
    });
  }
  
  return formatted;
};

const formatShortContent = (shortContent, keyTakeaways, sources_used) => {
  // For short form content, just show the post and source - keep it simple
  const content = shortContent.summary || shortContent.content || '';
  
  let formatted = `💼 **LinkedIn Post**\n\n`;
  formatted += content;
  
  // Add "Read more here" link using sources_used from state
  if (sources_used && sources_used.length > 0) {
    const source = sources_used[0]; // Just show first source
    if (source.url) {
      formatted += `\n\nRead more here: ${source.url}`;
    }
  }
  
  return formatted;
};