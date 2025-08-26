import React from 'react';

const Header = ({ currentView, onNavigate }) => {
  const navItems = [
    { id: 'home', label: '🤖 Bullion Agents', path: '/' },
    { id: 'news', label: '📰 News Agents', path: '/news' },
    { id: 'kyc', label: '⚖️ KYC Agents', path: '/kyc' }
  ];

  return (
    <header className="app-header">
      <div className="header-content">
        <div className="header-title">
          <h1>🤖 Bullion Agents</h1>
          <p>Intelligent AI agents for financial services</p>
        </div>
        
        <nav className="main-navigation">
          {navItems.map(item => (
            <button
              key={item.id}
              className={`nav-button ${currentView === item.id ? 'active' : ''}`}
              onClick={() => onNavigate(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </div>
    </header>
  );
};

export default Header;