import React from 'react';

const SourcesTab = ({ data, onRefresh }) => {
  const sources = data?.sources || [];
  const stats = data?.stats || {};

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>{stats.total_sources || sources.length}</h3>
          <p>Total Sources</p>
        </div>
        <div className="stat-card">
          <h3>{stats.rss_sources || 0}</h3>
          <p>RSS Sources</p>
        </div>
        <div className="stat-card">
          <h3>{stats.avg_authority || 'N/A'}</h3>
          <p>Avg Authority</p>
        </div>
        <div className="stat-card">
          <h3>{stats.active_sources || 0}</h3>
          <p>Active Sources</p>
        </div>
      </div>

      <button className="refresh-btn" onClick={onRefresh}>
        🔄 Refresh Sources
      </button>

      {sources.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Domain</th>
              <th>Name</th>
              <th>Category</th>
              <th>Authority</th>
              <th>RSS Feeds</th>
              <th>Language</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {sources.map((source, index) => (
              <tr key={source.domain || index}>
                <td>
                  <a href={`https://${source.domain}`} target="_blank" rel="noopener noreferrer" className="url-link">
                    {source.domain}
                  </a>
                </td>
                <td>{source.name || 'Unknown'}</td>
                <td>
                  <span style={{
                    background: source.category === 'finance' ? '#4CAF50' :
                               source.category === 'news' ? '#2196F3' :
                               source.category === 'metals' ? '#FF9800' : '#9E9E9E',
                    color: 'white',
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '12px'
                  }}>
                    {source.category || 'general'}
                  </span>
                </td>
                <td>
                  <span style={{
                    color: (source.authority_score || 0) > 80 ? '#4CAF50' : 
                           (source.authority_score || 0) > 60 ? '#FF9800' : '#f44336'
                  }}>
                    {source.authority_score || 0}/100
                  </span>
                </td>
                <td>{source.rss_feeds ? source.rss_feeds.length : 0} feeds</td>
                <td>{source.language || 'en'}</td>
                <td>
                  <span style={{
                    color: source.status === 'active' ? '#4CAF50' : '#f44336'
                  }}>
                    {source.status || 'unknown'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
          <h3>No Sources Found</h3>
          <p>No news sources found in the database.</p>
        </div>
      )}
    </div>
  );
};

export default SourcesTab;