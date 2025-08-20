import React, { useState } from 'react';
import axios from 'axios';

const NewsAgent = () => {
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);

  const generateReport = async () => {
    if (!query.trim()) {
      setError('Please enter a search query');
      return;
    }

    setIsLoading(true);
    setError(null);
    setReport(null);

    try {
      const response = await axios.post('/api/news-report', null, {
        params: { query: query.trim() }
      });

      if (response.data.success) {
        setReport(response.data);
      } else {
        setError(response.data.error || 'Failed to generate report');
      }
    } catch (error) {
      console.error('News agent error:', error);
      setError(`Failed to generate report: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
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
        <h2>📰 AI News Agent</h2>
        <p>Generate comprehensive broadcast-style news reports with AI analysis</p>
        
        <div className="news-input-container">
          <input
            type="text"
            className="news-input"
            placeholder="Enter news topic (e.g. 'gold prices', 'Apple stock', 'Biden policy')..."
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
              '🤖 Generate Report'
            )}
          </button>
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
            <h3>📊 News Analysis Report</h3>
            <div className="report-stats">
              <span className="stat-item">📰 Articles: {report.statistics?.total_articles || 0}</span>
              <span className="stat-item">🏢 Sources: {report.statistics?.sources_analyzed || 0}</span>
              <span className="stat-item">🎯 Query: "{report.query}"</span>
            </div>
          </div>

          <div className="report-content">
            <div 
              className="report-text"
              dangerouslySetInnerHTML={{ 
                __html: `<div>${formatMarkdown(report.report)}</div>` 
              }}
            />
          </div>

          {report.processing_log && report.processing_log.length > 0 && (
            <div className="processing-log">
              <details>
                <summary className="log-summary">
                  🔍 Processing Log ({report.processing_log.length} steps)
                </summary>
                <div className="log-content">
                  {report.processing_log.map((log, index) => (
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
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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
          box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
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