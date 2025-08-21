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
  
  // Add Elasticsearch direct text matches
  if (results.local_results) {
    results.local_results.forEach(article => {
      const parsedAnalysis = typeof article.llm_analysis === 'string' 
        ? JSON.parse(article.llm_analysis) 
        : article.llm_analysis;
      
      allResults.push({
        ...article,
        summary: parsedAnalysis?.summary || article.content_summary || article.summary || '',
        searchType: 'direct_match',
        searchLabel: article.match_type_label || '🎯 Elastic',
        searchDescription: article.match_fields && article.match_fields.length > 0 ? 
          `${article.match_fields.join(', ')}` : 
          'Content',
        matchColor: '#4CAF50'
      });
    });
  }
  
  // Add Neo4j relationship-based matches (entities & topics only)
  if (results.graph_results) {
    results.graph_results.forEach(node => {
        allResults.push({
          title: node.title || 'No title',
          source: node.source || 'Unknown', 
          published_date: node.published_date || 'Unknown',
          summary: node.summary || '',
          url: node.url || '',
          searchType: 'relationship_match',
          searchLabel: '🔗 Neo',
          searchDescription: node.match_types ? node.match_types.join(', ') : 'Entities, Topics',
          matchColor: '#2196F3',
          sentiment: node.sentiment,
          connections: node.total_connections || 0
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
                <th>Match Type</th>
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
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
                      <span style={{
                        background: result.matchColor || '#666',
                        color: 'white',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        fontSize: '12px',
                        fontWeight: 'bold',
                        whiteSpace: 'nowrap'
                      }}>
                        {result.searchLabel}
                      </span>
                      <span style={{
                        fontSize: '10px',
                        color: '#666',
                        textAlign: 'center',
                        maxWidth: '120px',
                        lineHeight: '1.2'
                      }}>
                        {result.searchDescription}
                      </span>
                    </div>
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