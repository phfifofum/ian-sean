import React, { useState } from 'react';

const JSONTab = ({ data, onRefresh, isLoading }) => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [showPreview, setShowPreview] = useState(false);

  if (isLoading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        Loading JSON files...
      </div>
    );
  }

  const files = data?.files || [];
  const stats = data?.stats || {};

  const handleFileClick = (file) => {
    setSelectedFile(file);
    setShowPreview(true);
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return 'Unknown';
    const kb = bytes / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    const mb = kb / 1024;
    return `${mb.toFixed(1)} MB`;
  };

  const getFileTypeIcon = (filename) => {
    if (filename.includes('.pdf')) return '📄';
    if (filename.includes('youtube') || filename.includes('video')) return '🎥';
    if (filename.includes('image') || filename.includes('.jpg') || filename.includes('.png')) return '🖼️';
    return '📰';
  };

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>{stats.total_files || files.length}</h3>
          <p>JSON Files</p>
        </div>
        <div className="stat-card">
          <h3>{stats.total_size || 'N/A'}</h3>
          <p>Total Size</p>
        </div>
        <div className="stat-card">
          <h3>{stats.avg_quality || 'N/A'}</h3>
          <p>Avg Quality</p>
        </div>
        <div className="stat-card">
          <h3>{stats.latest_file || 'N/A'}</h3>
          <p>Latest File</p>
        </div>
      </div>

      <button className="refresh-btn" onClick={onRefresh} disabled={isLoading}>
        {isLoading ? <div className="spinner"></div> : '🔄 Refresh JSON Files'}
      </button>

      {files.length > 0 ? (
        <div>
          <table className="data-table">
            <thead>
              <tr>
                <th>File</th>
                <th>Title</th>
                <th>Source</th>
                <th>Type</th>
                <th>Quality</th>
                <th>Size</th>
                <th>Modified</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {files.map((file, index) => (
                <tr key={file.filename || index}>
                  <td>
                    {getFileTypeIcon(file.filename)} {file.filename}
                    {file.url?.includes('.pdf') && <span className="pdf-indicator">PDF</span>}
                    {file.images && file.images.length > 0 && <span className="image-indicator">IMG</span>}
                    {file.video_analysis && <span className="video-indicator">VIDEO</span>}
                  </td>
                  <td className="article-title">{file.title || 'Untitled'}</td>
                  <td>{file.source || 'Unknown'}</td>
                  <td>{file.article_type || 'news'}</td>
                  <td>
                    <span style={{
                      color: (file.content_quality || 0) > 70 ? '#4CAF50' : 
                             (file.content_quality || 0) > 40 ? '#FF9800' : '#f44336'
                    }}>
                      {file.content_quality || 0}/100
                    </span>
                  </td>
                  <td>{formatFileSize(file.size)}</td>
                  <td>{file.modified ? new Date(file.modified).toLocaleDateString() : 'Unknown'}</td>
                  <td>
                    <button 
                      onClick={() => handleFileClick(file)}
                      style={{
                        background: '#667eea',
                        color: 'white',
                        border: 'none',
                        padding: '6px 12px',
                        borderRadius: '4px',
                        cursor: 'pointer',
                        fontSize: '12px'
                      }}
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {showPreview && selectedFile && (
            <div style={{
              position: 'fixed',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              background: 'rgba(0,0,0,0.8)',
              zIndex: 1000,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <div style={{
                background: 'white',
                padding: '20px',
                borderRadius: '8px',
                maxWidth: '90%',
                maxHeight: '90%',
                overflow: 'auto'
              }}>
                <div style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3>{selectedFile.title || selectedFile.filename}</h3>
                  <button 
                    onClick={() => setShowPreview(false)}
                    style={{
                      background: '#f44336',
                      color: 'white',
                      border: 'none',
                      padding: '8px 16px',
                      borderRadius: '4px',
                      cursor: 'pointer'
                    }}
                  >
                    Close
                  </button>
                </div>
                
                <div className="json-preview">
                  {JSON.stringify(selectedFile, null, 2)}
                </div>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
          <h3>No JSON Files Found</h3>
          <p>No JSON article files found in the data directory.</p>
        </div>
      )}
    </div>
  );
};

export default JSONTab;