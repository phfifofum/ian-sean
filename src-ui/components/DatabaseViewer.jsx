import React, { useState, useEffect } from 'react';
import axios from 'axios';
import SearchResults from './SearchResults';
import SQLiteTab from './SQLiteTab';
import GraphTab from './GraphTab';
import AgentWindow from './AgentWindow';

const DatabaseViewer = () => {
  const [activeTab, setActiveTab] = useState('newsagent');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [sqliteData, setSqliteData] = useState([]);
  const [graphData, setGraphData] = useState(null);
  const [error, setError] = useState(null);

  const performSearch = async () => {
    if (!searchQuery.trim()) return;
    
    setIsLoading(true);
    setError(null);
    try {
      const response = await axios.get(`/api/search?q=${encodeURIComponent(searchQuery)}`);
      setSearchResults(response.data);
      setActiveTab('search');
    } catch (error) {
      console.error('Search failed:', error);
      setError(`Search failed: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };
  
  const loadElasticsearchData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axios.get('/api/elasticsearch-articles');
      setSqliteData(response.data);
    } catch (error) {
      console.error('Failed to load Elasticsearch data:', error);
      setError(`Failed to load Elasticsearch data: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };
  
  
  const loadGraphData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axios.get('/api/neo4j-graph');
      setGraphData(response.data);
    } catch (error) {
      console.error('Failed to load graph data:', error);
      setError(`Failed to load graph data: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };
  
  useEffect(() => {
    loadElasticsearchData();
  }, []);

  // Load graph data when Graph tab is accessed
  useEffect(() => {
    if (activeTab === 'graph' && !graphData) {
      loadGraphData();
    }
  }, [activeTab]);
  
  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      performSearch();
    }
  };
  
  const highlightText = (text, query) => {
    if (!query || !text) return text;
    const regex = new RegExp(`(${query})`, 'gi');
    return text.replace(regex, '<span class="highlight">$1</span>');
  };
  
  return (
    <div className="app-container">
      <div className="header">
        <h1>🤖 Bullion Agents Dashboard</h1>
        <p className="header-text">Intelligent AI agents for comprehensive news analysis and LinkedIn content creation</p>
        <p className="header-text">✨ Enhanced with multi-source search, Graph RAG, and professional content generation</p>
      </div>
      
      
      <div className="container">
        <div className="tabs">
          <button 
            className={`tab-button ${activeTab === 'newsagent' ? 'active' : ''}`}
            onClick={() => setActiveTab('newsagent')}
          >
            🤖 AI Agents
          </button>
          <button 
            className={`tab-button ${activeTab === 'sqlite' ? 'active' : ''}`}
            onClick={() => setActiveTab('sqlite')}
          >
            ⚡ Elasticsearch Articles
          </button>
          <button 
            className={`tab-button ${activeTab === 'graph' ? 'active' : ''}`}
            onClick={() => setActiveTab('graph')}
          >
            🕸️ Neo4j Graph
          </button>
          <button 
            className={`tab-button ${activeTab === 'search' ? 'active' : ''}`}
            onClick={() => setActiveTab('search')}
          >
            🔍 Search Results
          </button>
        </div>
        
        {activeTab === 'newsagent' ? (
          // News Agent gets full-width layout outside the container
          <div className="news-agent-container" style={{ 
            width: '100%', 
            maxWidth: 'none', 
            margin: '20px 0', 
            padding: '0 20px' 
          }}>
            <AgentWindow />
          </div>
        ) : (
          // Other tabs use the standard 6-column layout
          <div className="tab-content">
            {activeTab === 'search' && (
              <>
                {error && <div className="error">{error}</div>}
                <SearchResults 
                  results={searchResults} 
                  query={searchQuery}
                  highlightText={highlightText}
                  searchQuery={searchQuery}
                  setSearchQuery={setSearchQuery}
                  performSearch={performSearch}
                  isLoading={isLoading}
                  handleKeyPress={handleKeyPress}
                />
              </>
            )}
            
            {activeTab === 'sqlite' && (
              <SQLiteTab 
                data={sqliteData} 
                onRefresh={loadElasticsearchData}
                isLoading={isLoading}
              />
            )}
            
            {activeTab === 'graph' && (
              <GraphTab 
                data={graphData} 
                onRefresh={loadGraphData}
                isLoading={isLoading}
              />
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default DatabaseViewer;