import React from 'react';

const SQLiteTab = ({ data, onRefresh, isLoading }) => {
  if (isLoading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        Loading SQLite articles...
      </div>
    );
  }

  const articles = Array.isArray(data) ? data : data?.articles || [];
  const stats = data?.stats || {};

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>{stats.total_articles || articles.length}</h3>
          <p>Total Articles</p>
        </div>
        <div className="stat-card">
          <h3>{stats.sources_count || 0}</h3>
          <p>News Sources</p>
        </div>
        <div className="stat-card">
          <h3>{stats.avg_quality || 'N/A'}</h3>
          <p>Avg Quality Score</p>
        </div>
        <div className="stat-card">
          <h3>{stats.latest_article || 'N/A'}</h3>
          <p>Latest Article</p>
        </div>
      </div>

      <button className="refresh-btn" onClick={onRefresh} disabled={isLoading}>
        {isLoading ? <div className="spinner"></div> : '🔄 Refresh SQLite Data'}
      </button>

      {articles.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Title</th>
              <th>Source</th>
              <th>Published</th>
              <th>Quality</th>
              <th>Sentiment</th>
              <th>URL</th>
            </tr>
          </thead>
          <tbody>
            {articles.map((article, index) => (
              <tr key={article.id || index}>
                <td>{article.id}</td>
                <td className="article-title">{article.title || 'Untitled'}</td>
                <td>{article.source || 'Unknown'}</td>
                <td>{article.published_date || 'Unknown'}</td>
                <td>
                  <span style={{
                    color: (article.content_quality || 0) > 70 ? '#4CAF50' : 
                           (article.content_quality || 0) > 40 ? '#FF9800' : '#f44336'
                  }}>
                    {article.content_quality || 0}/100
                  </span>
                </td>
                <td>
                  <span style={{
                    color: (article.sentiment || 0) > 0.1 ? '#4CAF50' : 
                           (article.sentiment || 0) < -0.1 ? '#f44336' : '#666'
                  }}>
                    {article.sentiment ? article.sentiment.toFixed(2) : '0.00'}
                  </span>
                </td>
                <td>
                  <a href={article.url} target="_blank" rel="noopener noreferrer" className="url-link">
                    {article.url ? article.url.substring(0, 50) + '...' : 'No URL'}
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
          <h3>No Articles Found</h3>
          <p>No articles found in the SQLite database.</p>
        </div>
      )}
    </div>
  );
};

export default SQLiteTab;