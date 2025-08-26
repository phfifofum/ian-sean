import React, { useEffect, useRef, useState } from 'react';
import {
  CpuChipIcon,
  ChartBarIcon,
  ShoppingCartIcon,
  CogIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  ChevronDownIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';

const HomePage = ({ onNavigate }) => {
  const [activeSection, setActiveSection] = useState(0);
  const [isLoaded, setIsLoaded] = useState(false);
  const sectionsRef = useRef([]);

  useEffect(() => {
    // Initial load animation
    setIsLoaded(true);

    // Intersection Observer for scroll animations
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const sectionIndex = parseInt(entry.target.dataset.section);
            setActiveSection(sectionIndex);
            entry.target.classList.add('in-view');
            
            // Trigger section-specific animations
            if (sectionIndex === 1) {
              // Tier 1 - Service cards animation
              const cards = entry.target.querySelectorAll('.service-card');
              cards.forEach((card, index) => {
                setTimeout(() => {
                  card.style.opacity = '1';
                  card.style.transform = 'translateY(0)';
                }, index * 150);
              });
            } else if (sectionIndex === 2) {
              // Tier 2 - Platform assembly animation
              const platformElements = entry.target.querySelectorAll('.platform-element');
              platformElements.forEach((element, index) => {
                setTimeout(() => {
                  element.style.opacity = '1';
                  element.style.transform = 'translateY(0) scale(1)';
                }, index * 200);
              });
            } else if (sectionIndex === 3) {
              // Tier 3 - Network connection animation
              const nodes = entry.target.querySelectorAll('.network-node');
              const connections = entry.target.querySelectorAll('.connection-line');
              
              nodes.forEach((node, index) => {
                setTimeout(() => {
                  node.classList.add('active');
                }, index * 100);
              });
              
              setTimeout(() => {
                connections.forEach((connection, index) => {
                  setTimeout(() => {
                    connection.classList.add('active');
                  }, index * 300);
                });
              }, 800);
            }
          }
        });
      },
      { threshold: 0.3 }
    );

    // Observe all sections
    sectionsRef.current.forEach((section) => {
      if (section) observer.observe(section);
    });

    return () => observer.disconnect();
  }, []);

  const scrollToSection = (index) => {
    sectionsRef.current[index]?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToNextSection = () => {
    const nextSection = activeSection + 1;
    if (nextSection <= 3) {
      scrollToSection(nextSection);
    }
  };

  return (
    <div className="homepage-container">

      {/* Progress Timeline with Integrated Navigation */}
      <div className="timeline-progress">
        
        <div className="timeline-line">
          <div 
            className="progress-fill" 
            style={{ height: `${(activeSection / 3) * 100}%` }}
          />
        </div>
        <div className="timeline-labels">
          <span 
            className={activeSection >= 0 ? 'active' : ''}
            onClick={() => scrollToSection(0)}
          >
            Start
          </span>
          <span 
            className={activeSection >= 1 ? 'active' : ''}
            onClick={() => scrollToSection(1)}
          >
            Foundation
          </span>
          <span 
            className={activeSection >= 2 ? 'active' : ''}
            onClick={() => scrollToSection(2)}
          >
            Platform
          </span>
          <span 
            className={activeSection >= 3 ? 'active' : ''}
            onClick={() => scrollToSection(3)}
          >
            Vision
          </span>
        </div>
      </div>

      {/* Particle Background */}
      <div className="particle-background">
        {[...Array(20)].map((_, i) => (
          <div key={i} className="particle" style={{
            left: `${Math.random() * 100}%`,
            animationDelay: `${Math.random() * 5}s`,
            animationDuration: `${3 + Math.random() * 4}s`
          }} />
        ))}
      </div>

      {/* Section 0: Hero Intro */}
      <section 
        ref={el => sectionsRef.current[0] = el}
        data-section="0"
        className={`hero-section ${isLoaded ? 'loaded' : ''}`}
      >
        <div className="hero-content">
          <div className="company-logo">
            <h1><SparklesIcon className="network-icon" /> Bullion Agents Network</h1>
            <div className="tagline">Powered by Proprietary AI Agent Platform</div>
          </div>
          <div className="hero-description">
            <p>A three-tier evolution from professional services to intelligent agent network</p>
          </div>
          <div className="scroll-indicator" onClick={scrollToNextSection}>
            <div className="scroll-arrow">
              <ChevronDownIcon className="icon-svg" />
            </div>
            <span>Discover Our Journey</span>
          </div>
        </div>
      </section>

      {/* Section 1: Tier 1 - Service Business */}
      <section 
        ref={el => sectionsRef.current[1] = el}
        data-section="1"
        className="tier-section tier-1"
      >
        <div className="tier-content">
          <div className="tier-header">
            <div className="tier-badge validated">✅ Validated & Operating</div>
            <h2>Technical Services Partnership</h2>
            <p>We become your technology partner, not just a vendor</p>
          </div>

          <div className="services-grid">
            {[
              { IconComponent: CpuChipIcon, title: 'AI/ML & Data Modeling', desc: 'Custom machine learning solutions' },
              { IconComponent: ChartBarIcon, title: 'Analytics & Dashboard Design', desc: 'Business intelligence with Power BI and data warehousing solutions' },
              { IconComponent: ShoppingCartIcon, title: 'E-commerce Systems', desc: 'Complete online trading platforms' },
              { IconComponent: CogIcon, title: 'Business Management Systems', desc: 'Operations & workflow automation' },
              { IconComponent: ArrowPathIcon, title: 'Digital Transformation', desc: 'Legacy system modernization' },
              { IconComponent: DocumentTextIcon, title: 'Management & Change Consultancy', desc: 'Strategic guidance & implementation' }
            ].map((service, index) => (
              <div key={index} className="service-card" style={{ opacity: 0, transform: 'translateY(50px)' }}>
                <div className="service-icon">
                  <service.IconComponent className="icon-svg" />
                </div>
                <h3>{service.title}</h3>
                <p>{service.desc}</p>
              </div>
            ))}
          </div>

          {/* Navigation Arrow */}
          {activeSection < 3 && (
            <div className="section-nav-arrow" onClick={scrollToNextSection}>
              <ChevronDownIcon className="nav-arrow-icon" />
              <span className="nav-arrow-text">
                {activeSection === 0 && "See Our Services"}
                {activeSection === 1 && "Explore Platform"}
                {activeSection === 2 && "Future Vision"}
              </span>
            </div>
          )}

        </div>
      </section>

      {/* Section 2: Tier 2 - SaaS Platform */}
      <section 
        ref={el => sectionsRef.current[2] = el}
        data-section="2"
        className="tier-section tier-2"
      >
        <div className="tier-content">
          <div className="tier-header">
            <div className="tier-badge pilot">Pilot & Beta - Join Early Adopters</div>
            <h2>Purpose-Built for Bullion</h2>
            <p>Industry-specific agents and automation</p>
          </div>

          <div className="platform-showcase">
            <div className="platform-ui">
              {[
                { 
                  id: 'kyc', 
                  title: 'KYC Agent', 
                  desc: 'Onboarding & staff assistant',
                  color: '#990F3D',
                  features: ['Customer onboarding', 'Compliance screening', 'Staff assistance']
                },
                { 
                  id: 'news', 
                  title: 'News & Content Intelligence', 
                  desc: 'Crawler, LinkedIn agents, Teams integration',
                  color: '#889CE7',
                  features: ['Market analysis', 'Content creation', 'Social media automation']
                },
                { 
                  id: 'logistics', 
                  title: 'Logistics & Operations', 
                  desc: 'Tooling for precious metals operations',
                  color: '#990F3D',
                  features: ['Inventory management', 'Trade processing', 'Supply chain tracking']
                }
              ].map((platform, index) => (
                <div 
                  key={platform.id} 
                  className="platform-element"
                  style={{ 
                    opacity: 0, 
                    transform: 'translateY(30px) scale(0.9)',
                    borderColor: platform.color 
                  }}
                >
                  <div className="platform-header">
                    <h3>{platform.title}</h3>
                    <p>{platform.desc}</p>
                  </div>
                  <div className="platform-features">
                    {platform.features.map((feature, idx) => (
                      <div key={idx} className="feature-item">
                        <div className="feature-dot" style={{ backgroundColor: platform.color }} />
                        {feature}
                      </div>
                    ))}
                  </div>
                  <button 
                    className="platform-launch"
                    onClick={() => onNavigate(platform.id)}
                    style={{ backgroundColor: platform.color }}
                  >
                    Launch Agent
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Navigation Arrow */}
          {activeSection < 3 && (
            <div className="section-nav-arrow" onClick={scrollToNextSection}>
              <ChevronDownIcon className="nav-arrow-icon" />
              <span className="nav-arrow-text">
                {activeSection === 0 && "See Our Services"}
                {activeSection === 1 && "Explore Platform"}
                {activeSection === 2 && "Future Vision"}
              </span>
            </div>
          )}

        </div>
      </section>

      {/* Section 3: Tier 3 - Network Vision */}
      <section 
        ref={el => sectionsRef.current[3] = el}
        data-section="3"
        className="tier-section tier-3"
      >
        <div className="tier-content">
          <div className="tier-header">
            <div className="tier-badge vision">Vision 2025+</div>
            <h2>The Future: Connected Ecosystem</h2>
            <p>Autonomous precious metals network with blockchain-powered services</p>
          </div>

          <div className="network-visualization">
            <svg className="network-svg" viewBox="0 0 800 650">
              {/* Connection Lines - Hub and spoke pattern from center */}
              <g className="connections">
                {/* Center to all nodes */}
                <line className="connection-line" x1="400" y1="260" x2="160" y2="162" />
                <line className="connection-line" x1="400" y1="260" x2="640" y2="162" />
                <line className="connection-line" x1="400" y1="260" x2="120" y2="422" />
                <line className="connection-line" x1="400" y1="260" x2="680" y2="422" />
                <line className="connection-line" x1="400" y1="260" x2="400" y2="65" />
                <line className="connection-line" x1="400" y1="260" x2="80" y2="260" />
                <line className="connection-line" x1="400" y1="260" x2="720" y2="260" />
                {/* Inter-node connections */}
                <line className="connection-line" x1="160" y1="162" x2="640" y2="162" />
                <line className="connection-line" x1="120" y1="422" x2="680" y2="422" />
                <line className="connection-line" x1="80" y1="260" x2="720" y2="260" />
              </g>
            </svg>

            {/* Network Nodes */}
            <div className="network-nodes">
              {[
                { id: 'center', title: 'Bullion Network Core', x: '50%', y: '40%', size: 'large' },
                { id: 'agents', title: 'Agent-to-Agent Communication', x: '20%', y: '25%' },
                { id: 'compliance', title: 'Automated Compliance Reporting', x: '80%', y: '25%' },
                { id: 'intelligence', title: 'Zero-Knowledge Market Intelligence', x: '15%', y: '65%' },
                { id: 'payments', title: 'Programmable Money and Payments', x: '85%', y: '65%' },
                { id: 'insurance', title: 'On Chain Insurance', x: '50%', y: '10%' },
                { id: 'legals', title: 'Smart Contract Legals', x: '10%', y: '40%' },
                { id: 'tokenized', title: 'Prospect Tokenization & Trading', x: '90%', y: '40%' }
              ].map((node) => (
                <div
                  key={node.id}
                  className={`network-node ${node.size || 'medium'}`}
                  style={{ left: node.x, top: node.y }}
                >
                  <div className="node-pulse" />
                  <div className="node-content">
                    <div className="node-title">{node.title}</div>
                  </div>
                </div>
              ))}
            </div>

          </div>

        </div>
      </section>

      <style jsx>{`
        .homepage-container {
          position: relative;
          width: 100%;
          min-height: 100vh;
          overflow-x: hidden;
          background: #F8ECE4;
          scroll-behavior: smooth;
        }

        .homepage-container::before {
          content: '';
          position: fixed;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: linear-gradient(90deg, #54463B 0%, rgba(84, 70, 59, 0.95) 1%, rgba(84, 70, 59, 0.9) 2%, rgba(84, 70, 59, 0.8) 4%, rgba(84, 70, 59, 0.6) 7%, rgba(84, 70, 59, 0.4) 10%, rgba(84, 70, 59, 0.2) 13%, transparent 16%);
          pointer-events: none;
          z-index: 1;
        }


        /* Integrated Navigation Dots */
        .nav-dots {
          position: absolute;
          left: -15px;
          top: 20px;
          display: flex;
          flex-direction: column;
          gap: 15px;
        }

        .nav-dot {
          width: 10px;
          height: 10px;
          border-radius: 50%;
          background: rgba(255, 255, 255, 0.4);
          border: 2px solid rgba(255, 255, 255, 0.6);
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .nav-dot.active {
          background: #990F3D;
          border-color: #990F3D;
          transform: scale(1.2);
          box-shadow: 0 0 15px rgba(153, 15, 61, 0.6);
        }

        /* Timeline Progress */
        .timeline-progress {
          position: fixed;
          left: 30px;
          top: 20%;
          height: 60%;
          z-index: 1000;
          display: flex;
          align-items: stretch;
        }

        .timeline-line {
          width: 3px;
          background: rgba(255, 255, 255, 0.2);
          border-radius: 3px;
          position: relative;
          margin-right: 15px;
        }

        .progress-fill {
          width: 100%;
          background: linear-gradient(to bottom, #FFD700, #FFA500, #FF8C00);
          border-radius: 3px;
          transition: height 0.5s ease;
          box-shadow: 0 0 25px rgba(255, 215, 0, 0.8);
        }

        .timeline-labels {
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          align-items: flex-start;
          position: relative;
        }

        .timeline-labels span {
          font-size: 0.9rem;
          color: white;
          transition: all 0.3s ease;
          font-weight: 500;
          cursor: pointer;
          padding: 8px 12px;
          position: relative;
          min-width: 80px;
        }

        .timeline-labels span.active {
          color: white;
          font-weight: 600;
        }

        .timeline-labels span:hover {
          color: white;
          transform: translateX(5px);
        }

        /* Particle Background */
        .particle-background {
          position: fixed;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
          z-index: 1;
        }

        .particle {
          position: absolute;
          width: 4px;
          height: 4px;
          background: rgba(255, 255, 255, 0.3);
          border-radius: 50%;
          animation: float infinite ease-in-out;
        }

        @keyframes float {
          0%, 100% { transform: translateY(0px) rotate(0deg); opacity: 0.3; }
          50% { transform: translateY(-20px) rotate(180deg); opacity: 0.8; }
        }

        /* Sections */
        section {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 80px 40px;
          position: relative;
          z-index: 10;
          opacity: 0;
          transform: translateY(50px);
          transition: all 0.8s ease;
        }

        section.in-view {
          opacity: 1;
          transform: translateY(0);
        }

        .tier-content {
          max-width: 1200px;
          width: 100%;
          text-align: center;
          margin-left: 120px;
          margin-right: 60px;
        }

        /* Hero Section */
        .hero-section {
          opacity: 1;
          transform: translateY(0);
        }

        .hero-section.loaded .company-logo {
          animation: heroEntrance 1.2s ease-out;
        }

        @keyframes heroEntrance {
          0% { opacity: 0; transform: translateY(50px) scale(0.9); }
          100% { opacity: 1; transform: translateY(0) scale(1); }
        }

        .company-logo h1 {
          font-size: 3.5rem;
          font-weight: 700;
          color: #000000;
          text-shadow: none;
          margin-bottom: 20px;
        }

        .tagline {
          font-size: 1.4rem;
          color: #000000;
          font-weight: 300;
          margin-bottom: 40px;
        }

        .hero-description p {
          font-size: 1.2rem;
          color: #000000;
          margin-bottom: 60px;
          line-height: 1.6;
        }

        .scroll-indicator {
          display: flex;
          flex-direction: column;
          align-items: center;
          animation: bounce 2s infinite;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .scroll-indicator:hover {
          transform: translateY(-5px);
        }

        .scroll-indicator:hover .scroll-arrow .icon-svg {
          transform: scale(1.1);
        }

        .scroll-arrow {
          font-size: 2rem;
          color: #000000;
          margin-bottom: 10px;
        }

        .scroll-indicator span {
          color: #000000;
          font-size: 0.9rem;
        }

        @keyframes bounce {
          0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
          40% { transform: translateY(-10px); }
          60% { transform: translateY(-5px); }
        }

        /* Tier Sections */
        .hero-section { 
          background: transparent;
        }
        .tier-1 { 
          background: transparent;
        }
        .tier-2 { 
          background: transparent;
        }
        .tier-3 { 
          background: transparent;
        }

        .tier-header {
          margin-bottom: 60px;
        }

        .tier-badge {
          display: inline-block;
          padding: 8px 20px;
          border-radius: 25px;
          font-size: 0.9rem;
          font-weight: 600;
          margin-bottom: 30px;
        }

        .tier-badge.validated {
          background: #990F3D;
          color: white;
          border: 2px solid #990F3D;
        }

        .tier-badge.pilot {
          background: #889CE7;
          color: white;
          border: 2px solid #889CE7;
        }

        .tier-badge.vision {
          background: #990F3D;
          color: white;
          border: 2px solid #990F3D;
        }

        .tier-header h2 {
          font-size: 2.8rem;
          font-weight: 700;
          color: #000000;
          margin-bottom: 20px;
          text-shadow: none;
        }

        .tier-header p {
          font-size: 1.3rem;
          color: #000000;
          margin-bottom: 0;
        }

        /* Service Cards */
        .services-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
          gap: 30px;
          margin-bottom: 50px;
        }

        .service-card {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 1px solid rgba(255, 255, 255, 0.2);
          border-radius: 20px;
          padding: 30px;
          transition: all 0.5s ease;
        }

        .service-card:hover {
          transform: translateY(-10px);
          background: rgba(255, 255, 255, 0.15);
          box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
        }

        .service-icon {
          margin-bottom: 20px;
          filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3));
        }

        .service-icon .icon-svg {
          width: 3rem;
          height: 3rem;
          color: #000000;
        }

        .network-icon {
          width: 2rem;
          height: 2rem;
          color: #000000;
          display: inline-block;
          margin-right: 0.5rem;
        }

        .scroll-arrow .icon-svg {
          width: 2rem;
          height: 2rem;
          color: #000000;
        }

        /* Section Navigation Arrows */
        .section-nav-arrow {
          position: absolute;
          bottom: 30px;
          left: 50%;
          transform: translateX(-50%);
          cursor: pointer;
          transition: all 0.3s ease;
          animation: bounce 2s infinite;
          z-index: 100;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 8px;
        }

        .section-nav-arrow:hover {
          transform: translateX(-50%) translateY(-5px);
        }

        .nav-arrow-icon {
          width: 2.5rem;
          height: 2.5rem;
          color: #000000;
          transition: all 0.3s ease;
        }

        .section-nav-arrow:hover .nav-arrow-icon {
          transform: scale(1.1);
          color: #990F3D;
        }

        .nav-arrow-text {
          font-size: 0.9rem;
          font-weight: 500;
          color: #000000;
          text-align: center;
          transition: all 0.3s ease;
          opacity: 0.8;
        }

        .section-nav-arrow:hover .nav-arrow-text {
          color: #990F3D;
          opacity: 1;
          font-weight: 600;
        }

        .service-card h3 {
          font-size: 1.4rem;
          font-weight: 600;
          color: #000000;
          margin-bottom: 15px;
        }

        .service-card p {
          color: #000000;
          line-height: 1.6;
        }

        /* Platform Showcase */
        .platform-ui {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
          gap: 40px;
          margin-bottom: 50px;
        }

        .platform-element {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 2px solid;
          border-radius: 20px;
          padding: 30px;
          transition: all 0.6s ease;
        }

        .platform-element:hover {
          transform: translateY(-5px) scale(1.02);
        }

        .platform-header h3 {
          font-size: 1.6rem;
          font-weight: 600;
          color: #000000;
          margin-bottom: 10px;
        }

        .platform-header p {
          color: #000000;
          margin-bottom: 25px;
        }

        .platform-features {
          margin-bottom: 25px;
        }

        .feature-item {
          display: flex;
          align-items: center;
          gap: 12px;
          color: #000000;
          margin-bottom: 10px;
          font-size: 0.95rem;
        }

        .feature-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
        }

        .platform-launch {
          width: 100%;
          padding: 12px 24px;
          border: none;
          border-radius: 10px;
          color: white;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .platform-launch:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 25px rgba(0, 0, 0, 0.3);
        }

        /* Network Visualization */
        .network-visualization {
          position: relative;
          height: 650px;
          margin-bottom: 30px;
        }

        .network-svg {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
        }

        .connection-line {
          stroke: #990F3D;
          stroke-width: 3;
          opacity: 0;
          transition: all 0.8s ease;
        }

        .connection-line.active {
          opacity: 0.8;
          stroke: #990F3D;
          stroke-dasharray: 8, 4;
          animation: connectionPulse 2s infinite;
        }

        @keyframes connectionPulse {
          0%, 100% { stroke-opacity: 0.3; }
          50% { stroke-opacity: 1; }
        }

        .network-nodes {
          position: relative;
          height: 100%;
        }

        .network-node {
          position: absolute;
          transform: translate(-50%, -50%);
          opacity: 0.6;
          transition: all 0.6s ease;
        }

        .network-node.active {
          opacity: 1;
          animation: nodeGlow 2s infinite alternate;
        }

        .network-node.large .node-pulse {
          width: 80px;
          height: 80px;
        }

        .network-node.medium .node-pulse {
          width: 60px;
          height: 60px;
        }

        .node-pulse {
          background: radial-gradient(circle, rgba(153, 15, 61, 0.9) 0%, rgba(153, 15, 61, 0.2) 70%);
          border-radius: 50%;
          position: relative;
          border: 3px solid #990F3D;
        }

        .network-node.active .node-pulse::before {
          content: '';
          position: absolute;
          top: -10px;
          left: -10px;
          right: -10px;
          bottom: -10px;
          background: radial-gradient(circle, rgba(153, 15, 61, 0.4) 0%, transparent 70%);
          border-radius: 50%;
          animation: pulse 2s infinite;
        }

        @keyframes pulse {
          0% { transform: scale(0.8); opacity: 1; }
          100% { transform: scale(1.3); opacity: 0; }
        }

        @keyframes nodeGlow {
          0% { box-shadow: 0 0 20px rgba(153, 15, 61, 0.6); }
          100% { box-shadow: 0 0 40px rgba(153, 15, 61, 0.9); }
        }

        .node-content {
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          white-space: nowrap;
        }

        .node-title {
          font-size: 0.9rem;
          font-weight: 700;
          color: white;
          text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.8);
        }

        .network-features {
          position: absolute;
          bottom: 10px;
          left: 50%;
          transform: translateX(-50%);
          display: flex;
          flex-wrap: wrap;
          gap: 12px;
          justify-content: center;
          max-width: 90%;
        }

        .network-feature {
          display: flex;
          align-items: center;
          gap: 8px;
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(10px);
          padding: 8px 16px;
          border-radius: 20px;
          font-size: 0.8rem;
          color: #54463B;
          border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .feature-pulse {
          width: 10px;
          height: 10px;
          background: #990F3D;
          border-radius: 50%;
          animation: featurePulse 1.5s infinite;
          box-shadow: 0 0 8px rgba(153, 15, 61, 0.6);
        }

        @keyframes featurePulse {
          0%, 100% { opacity: 0.5; transform: scale(1); }
          50% { opacity: 1; transform: scale(1.2); }
        }

        /* CTA Buttons */
        .tier-cta {
          margin-top: 50px;
        }

        .cta-button {
          padding: 15px 40px;
          border: none;
          border-radius: 50px;
          font-size: 1.1rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
          text-transform: none;
          position: relative;
          overflow: hidden;
        }

        .cta-button::before {
          content: '';
          position: absolute;
          top: 0;
          left: -100%;
          width: 100%;
          height: 100%;
          background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
          transition: left 0.6s ease;
        }

        .cta-button:hover::before {
          left: 100%;
        }

        .cta-button.primary {
          background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
          color: white;
          box-shadow: 0 8px 25px rgba(72, 187, 120, 0.3);
        }

        .cta-button.secondary {
          background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);
          color: white;
          box-shadow: 0 8px 25px rgba(66, 153, 225, 0.3);
        }

        .cta-button.vision {
          background: linear-gradient(135deg, #9f7aea 0%, #805ad5 100%);
          color: white;
          box-shadow: 0 8px 25px rgba(159, 122, 234, 0.3);
        }

        .cta-button:hover {
          transform: translateY(-3px);
          box-shadow: 0 15px 35px rgba(0, 0, 0, 0.2);
        }

        /* Responsive Design */
        @media (max-width: 768px) {
          .homepage-container {
            padding: 0 20px;
          }

          .floating-nav {
            right: 20px;
          }

          .timeline-progress {
            left: 20px;
          }

          .tier-content {
            margin-left: 60px;
            margin-right: 20px;
          }

          .company-logo h1 {
            font-size: 2.5rem;
          }

          .tier-header h2 {
            font-size: 2.2rem;
          }

          .services-grid {
            grid-template-columns: 1fr;
            gap: 20px;
          }

          .platform-ui {
            grid-template-columns: 1fr;
            gap: 25px;
          }

          .network-visualization {
            height: 400px;
          }

          .network-features {
            bottom: 10px;
          }

          .network-feature {
            font-size: 0.7rem;
            padding: 6px 12px;
          }
        }
      `}</style>
    </div>
  );
};

export default HomePage;