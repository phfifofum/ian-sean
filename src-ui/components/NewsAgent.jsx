import React, { useState } from 'react';
import axios from 'axios';

const NewsAgent = () => {
  const [query, setQuery] = useState('');
  const [agentType, setAgentType] = useState('comprehensive');
  const [daysBack, setDaysBack] = useState(2);
  const [style, setStyle] = useState('professional');
  const [isLoading, setIsLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);

  // Example prompts for different agent types
  const examplePrompts = {
    comprehensive: [
      'Gold prices in the last 2 days',
      'Federal Reserve policy changes this week',
      'Bitcoin market trends today',
      'Inflation impact on precious metals',
      'Central bank digital currency developments'
    ],
    linkedin_short: [
      'Latest gold market surge',
      'Fed interest rate decision',
      'Cryptocurrency adoption news',
      'Silver investment trends',
      'Economic inflation concerns'
    ],
    linkedin_long: [
      'Future of digital currencies and traditional banking',
      'Precious metals as inflation hedge strategy',
      'Central bank policies impact on markets',
      'ESG investing trends in commodities sector',
      'Geopolitical tensions affecting gold prices'
    ]
  };

  const generateReport = async () => {
    if (!query.trim()) {
      setError('Please enter a search query');
      return;
    }

    setIsLoading(true);
    setError(null);
    setReport(null);

    try {
      const response = await axios.post('/api/agents/run', null, {
        params: { 
          query: query.trim(),
          agent_type: agentType,
          days_back: daysBack,
          style: style
        }
      });

      if (response.data.success) {
        setReport(response.data);
      } else {
        setError(response.data.result?.error || response.data.error || 'Failed to generate report');
      }
    } catch (error) {
      console.error('Agent execution error:', error);
      setError(`Failed to generate report: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleExampleClick = (exampleQuery) => {
    setQuery(exampleQuery);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !isLoading) {
      generateReport();
    }
  };

  // Convert markdown to HTML for display
  const formatMarkdown = (text) => {
    if (!text) return '';
    
    return text
      // Headers
      .replace(/^### (.*$)/gm, '<h3>$1</h3>')
      .replace(/^## (.*$)/gm, '<h2>$1</h2>')
      .replace(/^# (.*$)/gm, '<h1>$1</h1>')
      // Links
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="report-link">$1</a>')
      // Bold text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      // Italic text
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      // Line breaks
      .replace(/\n\n/g, '</p><p>')
      .replace(/\n/g, '<br/>');
  };

  return (
    <div className="news-agent-wrapper">
      <div className="news-agent-header">
        <h2>🤖 AI Agents</h2>
        <p>Generate content using different AI agents with intelligent search capabilities</p>
        
        {/* Agent Selection and Configuration */}
        <div className="agent-config">
          <div className="config-row">
            <div className="config-group">
              <label htmlFor="agent-select">Agent Type:</label>
              <select 
                id="agent-select"
                className="agent-select"
                value={agentType}
                onChange={(e) => setAgentType(e.target.value)}
                disabled={isLoading}
              >
                <option value="comprehensive">📰 Comprehensive News</option>
                <option value="linkedin_short">📝 LinkedIn Short Post</option>
                <option value="linkedin_long">📄 LinkedIn Article</option>
              </select>
            </div>
            
            <div className="config-group">
              <label htmlFor="days-select">Days Back:</label>
              <select 
                id="days-select"
                className="days-select"
                value={daysBack}
                onChange={(e) => setDaysBack(parseInt(e.target.value))}
                disabled={isLoading}
              >
                <option value={1}>1 day</option>
                <option value={2}>2 days</option>
                <option value={3}>3 days</option>
                <option value={7}>1 week</option>
                <option value={14}>2 weeks</option>
                <option value={30}>1 month</option>
              </select>
            </div>
            
            {(agentType === 'linkedin_short' || agentType === 'linkedin_long') && (
              <div className="config-group">
                <label htmlFor="style-select">Style:</label>
                <select 
                  id="style-select"
                  className="style-select"
                  value={style}
                  onChange={(e) => setStyle(e.target.value)}
                  disabled={isLoading}
                >
                  <option value="professional">Professional</option>
                  <option value="thought_leader">Thought Leader</option>
                  <option value="data_driven">Data Driven</option>
                  <option value="conversational">Conversational</option>
                </select>
              </div>
            )}
          </div>
        </div>
        
        {/* Search Input */}
        <div className="news-input-container">
          <input
            type="text"
            className="news-input"
            placeholder="Enter your query (e.g. 'gold prices', 'Apple stock', 'Biden policy')..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={isLoading}
          />
          <button 
            className={`news-generate-btn ${(isLoading || !query.trim()) ? 'disabled' : ''}`}
            onClick={generateReport} 
            disabled={isLoading || !query.trim()}
          >
            {isLoading ? (
              <>
                <div className="spinner inline-spinner"></div>
                Generating...
              </>
            ) : (
              '🚀 Run Agent'
            )}
          </button>
        </div>
        
        {/* Example Prompts */}
        <div className="example-prompts">
          <h4>Example Prompts:</h4>
          <div className="prompt-buttons">
            {examplePrompts[agentType].map((prompt, index) => (
              <button
                key={index}
                className="prompt-btn"
                onClick={() => handleExampleClick(prompt)}
                disabled={isLoading}
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      </div>

      {error && (
        <div className="error" style={{ marginBottom: '20px' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {isLoading && (
        <div className="loading" style={{ textAlign: 'center', padding: '40px' }}>
          <div className="spinner"></div>
          <p>AI agent is analyzing articles and generating your report...</p>
          <p style={{ fontSize: '12px', color: '#666' }}>This may take 30-60 seconds</p>
        </div>
      )}

      {report && (
        <div className="report-container">
          <div className="report-header">
            <h3>
              {agentType === 'comprehensive' && '📊 Comprehensive News Report'}
              {agentType === 'linkedin_short' && '📝 LinkedIn Short Post'}
              {agentType === 'linkedin_long' && '📄 LinkedIn Article'}
            </h3>
            <div className="report-stats">
              <span className="stat-item">🤖 Agent: {report.agent_type}</span>
              <span className="stat-item">🎯 Query: "{report.query}"</span>
              <span className="stat-item">📅 Days: {report.days_back || daysBack}</span>
              {(report.agent_type === 'linkedin_short' || report.agent_type === 'linkedin_long') && (
                <span className="stat-item">🎨 Style: {report.style || style}</span>
              )}
              {report.result?.articles_found && (
                <span className="stat-item">📰 Articles: {report.result.articles_found}</span>
              )}
            </div>
          </div>

          <div className="report-content">
            <div 
              className="report-text"
              dangerouslySetInnerHTML={{ 
                __html: `<div>${formatMarkdown(report.result?.report || report.result?.post_content || report.result?.article_content || report.report || 'No content generated')}</div>` 
              }}
            />
            
            {/* Show additional LinkedIn agent data */}
            {report.result && (report.agent_type === 'linkedin_short' || report.agent_type === 'linkedin_long') && (
              <div className="linkedin-extras">
                {report.result.hashtags && report.result.hashtags.length > 0 && (
                  <div className="hashtags-section">
                    <h4>Hashtags:</h4>
                    <div className="hashtags">
                      {report.result.hashtags.map((tag, index) => (
                        <span key={index} className="hashtag">{tag}</span>
                      ))}
                    </div>
                  </div>
                )}
                
                {report.result.engagement_score && (
                  <div className="engagement-score">
                    <h4>Engagement Score: {report.result.engagement_score}/10</h4>
                  </div>
                )}
                
                {report.result.target_audience && (
                  <div className="target-audience">
                    <h4>Target Audience:</h4>
                    <ul>
                      {report.result.target_audience.map((audience, index) => (
                        <li key={index}>{audience}</li>
                      ))}
                    </ul>
                  </div>
                )}
                
                {report.result.best_posting_times && (
                  <div className="posting-times">
                    <h4>Best Posting Times:</h4>
                    <div className="times">
                      {report.result.best_posting_times.map((time, index) => (
                        <span key={index} className="time-badge">{time}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {(report.processing_log || report.result?.processing_log) && (
            <div className="processing-log">
              <details>
                <summary className="log-summary">
                  🔍 Processing Log ({(report.processing_log || report.result?.processing_log || []).length} steps)
                </summary>
                <div className="log-content">
                  {(report.processing_log || report.result?.processing_log || []).map((log, index) => (
                    <div key={index} className="log-entry">
                      {log}
                    </div>
                  ))}
                </div>
              </details>
            </div>
          )}
        </div>
      )}

      <style jsx>{`
        .news-agent-wrapper {
          max-width: 1200px;
          margin: 0 auto;
        }
        
        .news-agent-header {
          margin-bottom: 30px;
        }
        
        .agent-config {
          margin-bottom: 25px;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 8px;
          border: 1px solid #e9ecef;
        }
        
        .config-row {
          display: flex;
          gap: 20px;
          flex-wrap: wrap;
        }
        
        .config-group {
          display: flex;
          flex-direction: column;
          gap: 8px;
          min-width: 150px;
        }
        
        .config-group label {
          font-weight: 600;
          color: #495057;
          font-size: 14px;
        }
        
        .agent-select, .days-select, .style-select {
          padding: 10px 12px;
          border: 2px solid #ddd;
          border-radius: 6px;
          font-size: 14px;
          background: white;
          cursor: pointer;
          transition: border-color 0.3s ease;
        }
        
        .agent-select:focus, .days-select:focus, .style-select:focus {
          outline: none;
          border-color: #667eea;
        }
        
        .agent-select:disabled, .days-select:disabled, .style-select:disabled {
          background: #f5f5f5;
          cursor: not-allowed;
        }
        
        .example-prompts {
          margin-top: 20px;
        }
        
        .example-prompts h4 {
          margin-bottom: 15px;
          color: #495057;
          font-size: 16px;
          font-weight: 600;
        }
        
        .prompt-buttons {
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
        }
        
        .prompt-btn {
          padding: 8px 16px;
          background: #e9ecef;
          border: 1px solid #dee2e6;
          border-radius: 20px;
          font-size: 13px;
          cursor: pointer;
          transition: all 0.3s ease;
          color: #495057;
        }
        
        .prompt-btn:hover:not(:disabled) {
          background: #667eea;
          color: white;
          border-color: #667eea;
        }
        
        .prompt-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
        
        .linkedin-extras {
          margin-top: 25px;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 8px;
          border-top: 1px solid #e9ecef;
        }
        
        .hashtags-section, .engagement-score, .target-audience, .posting-times {
          margin-bottom: 20px;
        }
        
        .hashtags {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-top: 10px;
        }
        
        .hashtag {
          background: #667eea;
          color: white;
          padding: 4px 12px;
          border-radius: 12px;
          font-size: 12px;
          font-weight: 500;
        }
        
        .times {
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          margin-top: 10px;
        }
        
        .time-badge {
          background: #28a745;
          color: white;
          padding: 6px 12px;
          border-radius: 6px;
          font-size: 12px;
          font-weight: 500;
        }
        
        .target-audience ul {
          margin: 10px 0;
          padding-left: 20px;
        }
        
        .target-audience li {
          margin-bottom: 5px;
          color: #495057;
        }
        
        .engagement-score h4 {
          color: #28a745;
          margin-bottom: 5px;
        }
        
        .news-agent-header h2 {
          margin-bottom: 10px;
          color: #333;
          font-size: 24px;
        }
        
        .news-agent-header p {
          color: #666;
          margin-bottom: 20px;
          font-size: 16px;
        }
        
        .news-input-container {
          display: flex;
          gap: 12px;
          margin-bottom: 30px;
          align-items: stretch;
        }
        
        .news-input {
          flex: 1;
          padding: 14px 16px;
          font-size: 16px;
          border: 2px solid #ddd;
          border-radius: 8px;
          outline: none;
          transition: border-color 0.3s ease;
        }
        
        .news-input:focus {
          border-color: #667eea;
        }
        
        .news-input:disabled {
          background-color: #f5f5f5;
          cursor: not-allowed;
        }
        
        .news-generate-btn {
          padding: 14px 24px;
          font-size: 16px;
          font-weight: bold;
          border: none;
          border-radius: 8px;
          background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
          color: white;
          cursor: pointer;
          transition: all 0.3s ease;
          white-space: nowrap;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .news-generate-btn:hover:not(.disabled) {
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(40, 167, 69, 0.4);
        }
        
        .news-generate-btn.disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
        
        .inline-spinner {
          display: inline-block;
          margin: 0;
        }
        
        .report-container {
          margin-top: 30px;
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          background: white;
          box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .report-header {
          background: #ffffff;
          border-bottom: 2px solid #667eea;
          padding: 20px;
          border-radius: 8px 8px 0 0;
        }
        
        .report-header h3 {
          margin: 0 0 15px 0;
          color: #333;
          font-size: 20px;
          font-weight: 600;
        }
        
        .report-stats {
          display: flex;
          gap: 25px;
          flex-wrap: wrap;
        }
        
        .stat-item {
          background: #f8f9fa;
          padding: 8px 12px;
          border-radius: 6px;
          font-size: 14px;
          color: #495057;
          border: 1px solid #e9ecef;
          font-weight: 500;
        }
        
        .report-content {
          padding: 25px;
          max-height: 800px;
          overflow-y: auto;
          background: white;
        }
        
        .report-text {
          line-height: 1.7;
          font-size: 15px;
          color: #333;
        }
        
        .processing-log {
          margin: 20px;
          margin-top: 0;
          padding-top: 20px;
          border-top: 1px solid #e9ecef;
        }
        
        .log-summary {
          cursor: pointer;
          font-weight: 600;
          margin-bottom: 15px;
          color: #495057;
          font-size: 14px;
        }
        
        .log-summary:hover {
          color: #667eea;
        }
        
        .log-content {
          background: #f8f9fa;
          border: 1px solid #e9ecef;
          border-radius: 6px;
          padding: 15px;
          font-size: 13px;
          font-family: 'Courier New', monospace;
          color: #495057;
        }
        
        .log-entry {
          margin-bottom: 6px;
          padding: 2px 0;
        }
        
        .log-entry:last-child {
          margin-bottom: 0;
        }
        
        .report-link {
          color: #2196F3;
          text-decoration: none;
          font-weight: 500;
        }
        
        .report-link:hover {
          text-decoration: underline;
        }
        
        .report-content h1 {
          color: #333;
          border-bottom: 2px solid #667eea;
          padding-bottom: 10px;
          margin-bottom: 20px;
        }
        
        .report-content h2 {
          color: #444;
          margin-top: 25px;
          margin-bottom: 15px;
          padding-left: 10px;
          border-left: 4px solid #667eea;
        }
        
        .report-content h3 {
          color: #555;
          margin-top: 20px;
          margin-bottom: 10px;
        }
        
        .report-content p {
          margin-bottom: 15px;
        }
        
        .report-content strong {
          color: #333;
        }
      `}</style>
    </div>
  );
};

export default NewsAgent;