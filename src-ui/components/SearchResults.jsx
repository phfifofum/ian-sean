import React from 'react';

const SearchResults = ({ results, query, highlightText, searchQuery, setSearchQuery, performSearch, isLoading, handleKeyPress }) => {
  return (
    <div>
      {/* Search Bar */}
      <div className="search-container" style={{ marginBottom: '20px' }}>
        <div className="search-box">
          <input
            type="text"
            className="search-input"
            placeholder="Search across all databases..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={handleKeyPress}
          />
          <button 
            className="search-button" 
            onClick={performSearch} 
            disabled={isLoading}
          >
            {isLoading ? <div className="spinner"></div> : '🔍'}
          </button>
        </div>
      </div>

      {/* Search Results Content */}
      {!results ? (
        <div className="loading">
          <div className="spinner"></div>
          Enter a search query to find articles across all databases
        </div>
      ) : results.error ? (
        <div className="error">Search Error: {results.error}</div>
      ) : (
        renderSearchResults()
      )}
    </div>
  );

  function renderSearchResults() {

  // Combine all results into one array with type labels
  const allResults = [];
  
  // Add SQLite results
  if (results.results?.sqlite_articles) {
    results.results.sqlite_articles.forEach(article => {
      const parsedAnalysis = typeof article.llm_analysis === 'string' 
        ? JSON.parse(article.llm_analysis) 
        : article.llm_analysis;
      
      allResults.push({
        ...article,
        summary: parsedAnalysis?.summary || article.content_summary || article.summary || '',
        searchType: 'sqlite',
        searchLabel: '📊 SQLite'
      });
    });
  }
  
  // Add Neo4j results
  if (results.results?.neo4j_results?.nodes) {
    results.results.neo4j_results.nodes
      .filter(node => node.labels && node.labels.includes('Article'))
      .forEach(node => {
        allResults.push({
          title: node.props?.title || 'No title',
          source: node.props?.source || 'Unknown',
          published_date: node.props?.published_date || 'Unknown',
          summary: node.props?.summary || '',
          url: node.props?.url || '',
          searchType: 'neo4j',
          searchLabel: '🕸️ Graph',
          sentiment: node.props?.sentiment,
          connections: node.relationship_count || 0
        });
      });
  }

  const totalResults = allResults.length;

  return (
    <div>
      <div className="search-results-summary">
        <h3>🔍 Search Results for "{query}"</h3>
        <p>Found {totalResults} articles across all databases</p>
      </div>

      {totalResults > 0 ? (
        <div className="data-table">
          <table>
            <thead>
              <tr>
                <th>Type</th>
                <th>Title</th>
                <th>Source</th>
                <th>Date</th>
                <th>Summary</th>
                <th>URL</th>
              </tr>
            </thead>
            <tbody>
              {allResults.map((result, index) => (
                <tr key={index}>
                  <td>
                    <span style={{
                      background: result.searchType === 'sqlite' ? '#4CAF50' : '#2196F3',
                      color: 'white',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      fontSize: '12px',
                      fontWeight: 'bold'
                    }}>
                      {result.searchLabel}
                    </span>
                  </td>
                  <td className="article-title" 
                      dangerouslySetInnerHTML={{__html: highlightText(result.title, query)}} />
                  <td>{result.source}</td>
                  <td>{result.published_date}</td>
                  <td className="article-summary" 
                      dangerouslySetInnerHTML={{__html: highlightText(result.summary || '', query)}} />
                  <td>{result.url && <a href={result.url} target="_blank" rel="noopener noreferrer" className="url-link">{result.url}</a>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {totalResults === 0 && (
        <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
          <h3>No results found for "{query}"</h3>
          <p>Try different search terms or check your spelling.</p>
        </div>
      )}
    </div>
  );
  }
};

export default SearchResults;