import React, { useEffect, useRef, useState } from 'react';
import bullionLogo from '../assets/bullionagentslogoreplace.png';
import {
  CpuChipIcon,
  ChartBarIcon,
  ShoppingCartIcon,
  CogIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  ChevronDownIcon,
  SparklesIcon,
  HandRaisedIcon,
  BuildingOfficeIcon,
  RocketLaunchIcon
} from '@heroicons/react/24/outline';

// Agent profile pictures
import rachelImage from '../assets/female_3.png';
import monicaImage from '../assets/female_1.png';
import davidImage from '../assets/male_2.png';
import danielImage from '../assets/male_4.png';

// Agent personas data
const agentProfiles = {
  kyc: { name: "Monica", role: "KYC and Compliance", image: monicaImage },
  content: { name: "Rachel", role: "News and Content", image: rachelImage },
  operations: { name: "David", role: "Operations and Logistics", image: davidImage },
  financial: { name: "Daniel", role: "Finance and Reporting", image: danielImage }
};

const HomePage = ({ onNavigate }) => {
  const [activeSection, setActiveSection] = useState(0);
  const [isLoaded, setIsLoaded] = useState(false);
  const [activeStage, setActiveStage] = useState(1);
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
              // Unique Offer section animation
              const boxes = entry.target.querySelectorAll('.services-new-box');
              boxes.forEach((box, index) => {
                setTimeout(() => {
                  box.style.opacity = '1';
                  box.classList.add('animate-in');
                }, index * 100);
              });
            } else if (sectionIndex === 3) {
              // Platform assembly animation
              const platformElements = entry.target.querySelectorAll('.platform-element');
              platformElements.forEach((element, index) => {
                setTimeout(() => {
                  element.style.opacity = '1';
                  element.style.transform = 'translateY(0) scale(1)';
                }, index * 200);
              });
            } else if (sectionIndex === 4) {
              // Tier 3 - Ecosystem connection animation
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
    if (nextSection <= 4) {
      scrollToSection(nextSection);
    }
  };


  return (
    <div className="homepage-container">

      {/* Progress Timeline with Integrated Navigation */}
      <div className="timeline-progress">
        <div className="timeline-container">
          <div className="timeline-line">
            <div 
              className="progress-fill" 
              style={{ height: `${(activeSection / 4) * 100}%` }}
            />
            <div className="progress-glow"
              style={{ height: `${(activeSection / 4) * 100}%` }}
            />
          </div>
          <div className="timeline-dots">
            {[0, 1, 2, 3, 4].map((index) => (
              <div
                key={index}
                className={`timeline-dot ${activeSection >= index ? 'active' : ''}`}
                onClick={() => scrollToSection(index)}
              />
            ))}
          </div>
        </div>
        <div className="timeline-labels">
          <span
            className={activeSection === 0 ? 'active' : ''}
            onClick={() => scrollToSection(0)}
          >
            <div className="label-text">Partner</div>
          </span>
          <span
            className={activeSection === 1 ? 'active' : ''}
            onClick={() => scrollToSection(1)}
          >
            <div className="label-text">Roadmap</div>
          </span>
          <span
            className={activeSection === 2 ? 'active' : ''}
            onClick={() => scrollToSection(2)}
          >
            <div className="label-text">Our Offer</div>
          </span>
          <span
            className={activeSection === 3 ? 'active' : ''}
            onClick={() => scrollToSection(3)}
          >
            <div className="label-text">Platform</div>
          </span>
          <span
            className={activeSection === 4 ? 'active' : ''}
            onClick={() => scrollToSection(4)}
          >
            <div className="label-text">Ecosystem</div>
          </span>
        </div>
      </div>

      {/* Background Logo */}
      <div className="background-logo">
        <img src={bullionLogo} alt="" />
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
            <h1>Bullion Agents</h1>
            <div className="tagline">Bullion specialists | AI Platform | Ecosystem</div>
          </div>
          <div className="hero-description">
            <p>Your AI and data partner in a physical industry</p>
          </div>
          <div className="scroll-indicator" onClick={scrollToNextSection}>
            <div className="scroll-arrow">
              <ChevronDownIcon className="icon-svg" />
            </div>
            <span>Discover More</span>
          </div>
        </div>
      </section>


      {/* Services_New Section: AI Strategy & Execution Services */}
      <section
        ref={el => sectionsRef.current[1] = el}
        data-section="1"
        className="tier-section services-new"
      >
        <div className="tier-content">
          <div className="tier-header">
            <h2>AI Strategy and Roadmap</h2>
            <p>One partner, complete solutions, built for precious metals</p>
            <div style={{
              marginTop: '15px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(153, 15, 61, 0.1)',
              color: '#990F3D',
              padding: '6px 12px',
              borderRadius: '20px',
              fontSize: '0.85rem',
              fontWeight: '600',
              border: '1px solid rgba(153, 15, 61, 0.2)'
            }}>
              <span style={{color: '#22c55e', fontSize: '0.9rem'}}>●</span>
              Strategic & Operational
            </div>
          </div>

          <div className="services-new-grid">
            <div className="services-new-header">
              <div className="engagement-options">
                <div className="engagement-box left-box">
                  <SparklesIcon className="w-3 h-3 mb-1" style={{color: '#889CE7', width: '60px', height: '60px'}} />
                  <h4>AI Roadmap</h4>
                  <div className="engagement-details">
                    <div className="engagement-item">• Business case & funding</div>
                    <div className="engagement-item">• Technical pilot development</div>
                    <div className="engagement-item">• Executive workshop engagement</div>
                    <div className="engagement-item">• Strategic AI assessment</div>
                    <div className="engagement-item">• Implementation roadmap</div>
                  </div>
                </div>

                <div className="engagement-arrow">→</div>

                <div className="engagement-box right-box">
                  <BuildingOfficeIcon className="w-3 h-3 mb-1" style={{color: '#990F3D', width: '60px', height: '60px'}} />
                  <h4>Agent Platform</h4>
                  <div className="engagement-details">
                    <div className="engagement-item">• Long-term partnership</div>
                    <div className="engagement-item">• Enterprise deployments</div>
                    <div className="engagement-item">• Production support & operations</div>
                    <div className="engagement-item">• Ongoing platform development</div>
                    <div className="engagement-item">• Continuous optimization</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Navigation Arrow */}
          <div className="scroll-indicator" onClick={scrollToNextSection}>
            <div className="scroll-arrow">
              <ChevronDownIcon className="icon-svg" />
            </div>
            <span>Discover More</span>
          </div>
        </div>
      </section>

      {/* Section 2: Unique Offer */}
      <section
        ref={el => sectionsRef.current[2] = el}
        data-section="2"
        className="tier-section services-new"
      >
        <div className="tier-content">
          <div className="tier-header">
            <h2>Our Offer</h2>
            <p>One partner, complete solutions, built for precious metals</p>
            <div style={{
              marginTop: '15px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(153, 15, 61, 0.1)',
              color: '#990F3D',
              padding: '6px 12px',
              borderRadius: '20px',
              fontSize: '0.85rem',
              fontWeight: '600',
              border: '1px solid rgba(153, 15, 61, 0.2)'
            }}>
              <span style={{color: '#22c55e', fontSize: '0.9rem'}}>●</span>
              Strategic & Operational
            </div>
          </div>

          <div className="services-new-usp">
            <div className="usp-card">
              <h4>One FTE, Multiple Specialties</h4>
              <p>No bottlenecks as our team can move across various disciplines, adding capacity and resource when projects require, enabling seamless work with executives, end users, technical and commercial teams to realize the vision.</p>
            </div>
          </div>

          <div className="services-new-boxes">
              <div className="services-new-box">
                <div className="box-icon"><HandRaisedIcon className="w-5 h-5" style={{width: '60px', height: '60px'}} /></div>
                <h4>Leadership and Project Design</h4>
                <div className="box-capabilities">
                  <div className="capability">• Domain expertise & delivery leadership</div>
                  <div className="capability">• Bullion & technical consultancy, agent use cases</div>
                  <div className="capability">• Executive collaboration on top-down initiatives</div>
                  <div className="capability">• Partnership facilitation and opportunity exploration</div>
                  <div className="capability">• AI strategy development & roadmap</div>
                  <div className="capability">• Project management & stakeholder engagement</div>
                  <div className="capability">• Change management support</div>
                </div>
              </div>

              <div className="services-new-box">
                <div className="box-icon"><CogIcon className="w-5 h-5" style={{width: '60px', height: '60px'}} /></div>
                <h4>Technical Capability and System Design</h4>
                <div className="box-capabilities">
                  <div className="capability">• AI application and agent design, context engineering, prompt engineering</div>
                  <div className="capability">• Software engineering, system and security design, DevOps, UI, backend</div>
                  <div className="capability">• Data pipeline design, warehousing, analytics infrastructure, query optimisation</div>
                  <div className="capability">• UX and graphic design</div>
                </div>
              </div>

              <div className="services-new-box">
                <div className="box-icon"><RocketLaunchIcon className="w-5 h-5" style={{width: '60px', height: '60px'}} /></div>
                <h4>PoC and Pilot Programmes</h4>
                <div className="box-capabilities">
                  <div className="capability">• Work with staff to identify new opportunities</div>
                  <div className="capability">• Identify route to high profile ROI use cases</div>
                  <div className="capability">• Rapid prototyping to de-risk projects</div>
                  <div className="capability">• Alignment and collaboration for feature sets</div>
                  <div className="capability">• Feature set development and continued PoC</div>
                  <div className="capability">• Release planning with ongoing feedback and iteration</div>
                </div>
              </div>

              <div className="services-new-box">
                <div className="box-icon"><BuildingOfficeIcon className="w-5 h-5" style={{width: '60px', height: '60px'}} /></div>
                <h4>Enterprise Platform and Solutions</h4>
                <div className="box-capabilities">
                  <div className="capability">• Production delivery and support</div>
                  <div className="capability">• Technical continuity: infrastructure and operations</div>
                  <div className="capability">• Knowledge continuity: AI and domain</div>
                  <div className="capability">• AI observability: LLM evaluations, cost management</div>
                  <div className="capability">• Infrastructure-as-code: automated environments</div>
                  <div className="capability">• Operations - alerting, monitoring and SLO</div>
                </div>
              </div>
            </div>

            {/* Navigation Arrow */}
            {activeSection < 4 && (
              <div className="section-nav-arrow" onClick={scrollToNextSection}>
                <ChevronDownIcon className="nav-arrow-icon" />
                <span className="nav-arrow-text">
                  {activeSection === 0 && "See AI Roadmap"}
                  {activeSection === 1 && "See Our Offer"}
                  {activeSection === 2 && "Explore Platform"}
                  {activeSection === 3 && "Future Vision"}
                </span>
              </div>
            )}
          </div>
      </section>

      {/* Section 3: Tier 2 - SaaS Platform */}
      <section
        ref={el => sectionsRef.current[3] = el}
        data-section="3"
        className="tier-section tier-2"
      >
        <div className="tier-content">
          <div className="tier-header">
            <h2>AI Agent Platform for Bullion</h2>
            <p>Ready-to-run agent platform, infinitely extendable with our software and data engineering expertise</p>
            <div style={{
              marginTop: '15px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(153, 15, 61, 0.1)',
              color: '#990F3D',
              padding: '6px 12px',
              borderRadius: '20px',
              fontSize: '0.85rem',
              fontWeight: '600',
              border: '1px solid rgba(153, 15, 61, 0.2)'
            }}>
              <span style={{color: '#fbbf24', fontSize: '0.9rem'}}>●</span>
              In Development
            </div>
          </div>

          <div className="platform-showcase">
            <div className="platform-ui">
              {[
                { 
                  id: 'kyc', 
                  title: 'Compliance co-pilot', 
                  desc: 'KYC and sales monitoring',
                  color: '#990F3D',
                  features: ['Suspicious activity detection and regulatory filing']
                },
                { 
                  id: 'content', 
                  title: 'Curating internal and external news sources', 
                  desc: 'Client-specific and user-specific market reports',
                  color: '#889CE7',
                  features: ['On-brand LinkedIn content and thought leadership']
                },
                { 
                  id: 'operations', 
                  title: 'End-to-end agent support for daily operations', 
                  desc: 'Customer service augmentation and inventory management',
                  color: '#54463B',
                  features: ['Operational reporting and dispatch planning coordination']
                },
                { 
                  id: 'financial', 
                  title: 'Verifying and validating human trading activity', 
                  desc: 'Managing hedge and lease positions across portfolios',
                  color: '#990F3D',
                  features: ['Financial reporting and analysis for teams and executives']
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
                  <div className="platform-content">
                    <div className="platform-header">
                      <div className="agent-profile">
                        <img 
                          src={agentProfiles[platform.id].image} 
                          alt={agentProfiles[platform.id].name}
                          className="agent-avatar"
                        />
                        <div className="agent-info">
                          <h4 className="agent-name">{agentProfiles[platform.id].name}</h4>
                          <p className="agent-role">{agentProfiles[platform.id].role}</p>
                        </div>
                      </div>
                    </div>
                    <div className="platform-features">
                      <div className="feature-item">
                        <div className="feature-dot" style={{ backgroundColor: platform.color }} />
                        {platform.title}
                      </div>
                      <div className="feature-item">
                        <div className="feature-dot" style={{ backgroundColor: platform.color }} />
                        {platform.desc}
                      </div>
                      {platform.features.map((feature, idx) => (
                        <div key={idx} className="feature-item">
                          <div className="feature-dot" style={{ backgroundColor: platform.color }} />
                          {feature}
                        </div>
                      ))}
                    </div>
                  </div>
                  <button 
                    className="platform-launch"
                    onClick={() => onNavigate(platform.id)}
                    style={{ backgroundColor: platform.color }}
                  >
                    Talk with {agentProfiles[platform.id].name}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Navigation Arrow */}
          {activeSection < 4 && (
            <div className="section-nav-arrow" onClick={scrollToNextSection}>
              <ChevronDownIcon className="nav-arrow-icon" />
              <span className="nav-arrow-text">
                {activeSection === 0 && "See AI Roadmap"}
                {activeSection === 1 && "See Our Offer"}
                {activeSection === 2 && "Explore Platform"}
                {activeSection === 3 && "Future Vision"}
              </span>
            </div>
          )}

          {/* Navigation Arrow */}
          <div className="scroll-indicator" onClick={scrollToNextSection}>
            <div className="scroll-arrow">
              <ChevronDownIcon className="icon-svg" />
            </div>
            <span>Discover More</span>
          </div>

        </div>
      </section>

      {/* Section 4: Tier 3 - Ecosystem Vision */}
      <section 
        ref={el => sectionsRef.current[4] = el}
        data-section="4"
        className="tier-section tier-3"
      >
        <div className="tier-content">
          <div className="tier-header">
            <h2>Bullion Agents Ecosystem</h2>
            <p>Our vision is a smart ecosystem of interconnected partners, automated compliance, shared intelligence, and exponential value</p>
            <div style={{
              marginTop: '15px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(153, 15, 61, 0.1)',
              color: '#990F3D',
              padding: '6px 12px',
              borderRadius: '20px',
              fontSize: '0.85rem',
              fontWeight: '600',
              border: '1px solid rgba(153, 15, 61, 0.2)'
            }}>
              <span style={{color: '#9333ea', fontSize: '0.9rem'}}>●</span>
              Philosophising...
            </div>
          </div>

          <div className="network-visualization">
              <svg className="network-svg" viewBox="0 0 800 650">
                <g className="connections">
                  {/* Central node to all outer nodes - curved lines that apex outward */}
                  {/* Top node */}
                  <path className="flow-path" d="M400,325 C400,200 450,150 400,65" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Top-right node */}
                  <path className="flow-path" d="M400,325 C500,275 600,225 640,130" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Right node */}
                  <path className="flow-path" d="M400,325 C550,325 650,350 760,325" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Bottom-right node */}
                  <path className="flow-path" d="M400,325 C500,400 600,500 640,520" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Bottom node */}
                  <path className="flow-path" d="M400,325 C400,450 350,500 400,585" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Bottom-left node */}
                  <path className="flow-path" d="M400,325 C300,400 200,500 160,520" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Left node */}
                  <path className="flow-path" d="M400,325 C250,325 150,350 40,325" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  {/* Top-left node */}
                  <path className="flow-path" d="M400,325 C300,275 200,225 160,130" fill="none" stroke="#990F3D" strokeWidth="2" opacity="0.6" />
                  
                  {/* Outer ring connections - clockwise with slight curves */}
                  <path className="flow-path" d="M400,65 C500,80 600,100 640,130" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M640,130 C700,200 750,250 760,325" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M760,325 C750,400 700,450 640,520" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M640,520 C550,550 450,575 400,585" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M400,585 C300,575 250,550 160,520" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M160,520 C100,450 50,400 40,325" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M40,325 C50,250 100,200 160,130" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  <path className="flow-path" d="M160,130 C250,100 300,80 400,65" fill="none" stroke="#889CE7" strokeWidth="1.5" opacity="0.5" />
                  
                  {/* Cross connections with elegant curves */}
                  <path className="flow-path" d="M400,65 C550,200 600,400 640,520" fill="none" stroke="#54463B" strokeWidth="1" opacity="0.4" />
                  <path className="flow-path" d="M760,325 C600,400 500,500 400,585" fill="none" stroke="#54463B" strokeWidth="1" opacity="0.4" />
                  <path className="flow-path" d="M640,520 C400,450 200,400 40,325" fill="none" stroke="#54463B" strokeWidth="1" opacity="0.4" />
                  <path className="flow-path" d="M400,585 C250,450 200,250 160,130" fill="none" stroke="#54463B" strokeWidth="1" opacity="0.4" />
                  {/* Removed diagonal connection between On-Chain Insurance and Zero-Knowledge Market */}
                  <path className="flow-path" d="M40,325 C200,250 300,150 400,65" fill="none" stroke="#54463B" strokeWidth="1" opacity="0.4" />
                </g>
              </svg>
              <div className="network-nodes mesh-layout">
                {/* Central node */}
                <div className="network-node-wrapper" style={{position: 'absolute', left: '50%', top: '50%', transform: 'translate(-50%, -50%)'}}>
                  <div className="node-pulse" style={{width: '140px', height: '140px'}} />
                  <div className="node-content">
                    <div className="node-title">Bullion Agents Core Infrastructure</div>
                  </div>
                </div>
                
                {/* Surrounding nodes - positioned at SVG path endpoints */}
                {[
                  // Top node - SVG endpoint (400,65) = 50%, 10%
                  { title: 'Agent-to-Agent Communication', x: '50%', y: '10%' },
                  // Top-left node - SVG endpoint (160,130) = 20%, 20%
                  { title: 'Automated Compliance Reporting', x: '20%', y: '20%' },
                  // Left node - SVG endpoint (40,325) = 5%, 50%
                  { title: 'On-Chain Banking and Leasing', x: '5%', y: '50%' },
                  // Bottom-left node - SVG endpoint (160,520) = 20%, 80%
                  { title: 'On-Chain Insurance', x: '20%', y: '80%' },
                  // Top-right node - SVG endpoint (640,130) = 80%, 20%
                  { title: 'Zero-Knowledge Market Intelligence', x: '80%', y: '20%' },
                  // Right node - SVG endpoint (760,325) = 95%, 50%
                  { title: 'Smart Contract Legals', x: '95%', y: '50%' },
                  // Bottom-right node - SVG endpoint (640,520) = 80%, 80%
                  { title: 'Anti-fraud Detection', x: '80%', y: '80%' },
                  // Bottom node - SVG endpoint (400,585) = 50%, 90%
                  { title: 'Gold and RWA Tokenization', x: '50%', y: '90%' }
                ].map((node, index) => (
                  <div key={index} className="network-node-wrapper" style={{
                    position: 'absolute',
                    left: node.x, 
                    top: node.y,
                    transform: 'translate(-50%, -50%)'
                  }}>
                    <div className="node-pulse" style={{
                      width: '130px', 
                      height: '130px',
                      background: 'radial-gradient(circle, rgba(153, 15, 61, 0.95) 0%, rgba(153, 15, 61, 0.6) 60%, transparent 90%)'
                    }} />
                    <div className="node-content">
                      <div className="node-title">{node.title}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>


        </div>
      </section>

      <style>{`
        html, body {
          background: #F8ECE4 !important;
          margin: 0;
          padding: 0;
        }
        
        .homepage-container {
          position: relative;
          width: 100%;
          min-height: 100vh;
          overflow-x: hidden;
          background: #F8ECE4;
          scroll-behavior: smooth;
          margin: 0;
          padding: 0;
          box-sizing: border-box;
        }


        /* Header Styles */
        .main-header {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          background: white;
          box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
          z-index: 1100;
          height: 70px;
        }

        .header-content {
          max-width: 1200px;
          margin: 0 auto;
          padding: 0 60px;
          height: 100%;
          display: flex;
          align-items: center;
          justify-content: space-between;
        }

        .header-logo h1 {
          color: #990F3D;
          font-size: 1.8rem;
          font-weight: 700;
          margin: 0;
        }

        .header-buttons {
          display: flex;
          align-items: center;
          gap: 20px;
        }

        .header-btn {
          background: transparent;
          border: 2px solid #990F3D;
          color: #990F3D;
          padding: 10px 20px;
          border-radius: 8px;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
          font-size: 0.9rem;
        }

        .header-btn:hover {
          background: #990F3D;
          color: white;
          transform: translateY(-2px);
        }

        .header-btn.active {
          background: #990F3D;
          color: white;
        }

        .header-btn.active:hover {
          background: #7a0c31;
          transform: translateY(-2px);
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
          top: 35%;
          height: 40%;
          z-index: 1000;
          display: flex;
          align-items: stretch;
          gap: 20px;
        }

        .timeline-container {
          position: relative;
          display: flex;
          align-items: stretch;
          gap: 15px;
        }

        .timeline-line {
          display: none;
        }

        .progress-fill {
          display: none;
        }

        .progress-glow {
          display: none;
        }

        .timeline-dots {
          position: absolute;
          left: -6px;
          top: 50%;
          transform: translateY(-50%);
          display: flex;
          flex-direction: column;
          gap: 12px;
          align-items: center;
        }

        .timeline-dot {
          width: 12px;
          height: 12px;
          border-radius: 50%;
          cursor: pointer;
          transition: all 0.3s ease;
          background: transparent;
          border: 2px solid #990F3D;
          opacity: 0.6;
        }

        .timeline-dot:hover {
          opacity: 0.8;
        }

        .timeline-dot.active {
          background: #990F3D;
          opacity: 1;
        }

        @keyframes dotPulseGlow {
          0% {
            transform: translate(-50%, -50%) scale(1);
            opacity: 0.8;
          }
          100% {
            transform: translate(-50%, -50%) scale(2);
            opacity: 0;
          }
        }

        .timeline-labels {
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          align-items: flex-start;
          position: relative;
        }

        .timeline-labels span {
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
          cursor: pointer;
          background: transparent;
          backdrop-filter: blur(10px);
          padding: 12px 16px;
          border-radius: 25px;
          margin: 4px 0;
          box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
          border: 2px solid rgba(84, 70, 59, 0.9);
          min-width: 100px;
        }

        .timeline-labels span:hover {
          transform: translateX(8px) scale(1.03);
          background: rgba(153, 15, 61, 0.9);
          box-shadow: 0 6px 25px rgba(153, 15, 61, 0.3);
        }

        .timeline-labels span.active {
          background: rgba(153, 15, 61, 0.95);
          transform: translateX(5px) scale(1.05);
          box-shadow: 0 6px 25px rgba(153, 15, 61, 0.4);
        }

        .timeline-labels span:hover .label-text,
        .timeline-labels span.active .label-text {
          color: white;
        }

        .label-text {
          font-size: 0.9rem;
          font-weight: 600;
          color: rgba(84, 70, 59, 0.9);
          text-shadow: none;
        }

        /* Background Logo */
        .background-logo {
          position: fixed;
          top: 7.5vh;
          left: 0;
          width: 100vw;
          height: 100vh;
          pointer-events: none;
          z-index: 0;
          opacity: 0.03;
          overflow: hidden;
        }

        .background-logo img {
          width: 100%;
          height: 100%;
          object-fit: cover;
          object-position: center;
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
          padding: 150px 40px 80px 40px;
          position: relative;
          z-index: 600;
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
          margin: 0 auto 80px auto;
          padding: 0 60px;
        }

        /* Hero Section */
        .hero-section {
          opacity: 1;
          transform: translateY(0);
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          position: relative;
        }

        .hero-content {
          text-align: center;
          margin-bottom: 80px;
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
          color: #990F3D;
          font-weight: 600;
          margin-bottom: 40px;
          letter-spacing: 2px;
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
          cursor: pointer;
          transition: all 0.3s ease;
          position: relative;
          margin-top: 40px;
        }

        .scroll-indicator:hover {
          transform: translateY(-8px);
        }

        .scroll-pulse-ring {
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          width: 80px;
          height: 80px;
          border: 3px solid rgba(153, 15, 61, 0.3);
          border-radius: 50%;
          animation: scrollPulse 2s infinite;
        }

        .scroll-pulse-ring.pulse-delay-1 {
          animation-delay: 0.3s;
          border-color: rgba(153, 15, 61, 0.2);
        }

        .scroll-pulse-ring.pulse-delay-2 {
          animation-delay: 0.6s;
          border-color: rgba(153, 15, 61, 0.1);
        }

        @keyframes scrollPulse {
          0% {
            transform: translate(-50%, -50%) scale(0.8);
            opacity: 1;
          }
          100% {
            transform: translate(-50%, -50%) scale(1.5);
            opacity: 0;
          }
        }

        .scroll-arrow {
          position: relative;
          z-index: 5;
          background: linear-gradient(135deg, #990F3D, #7a0c31);
          border-radius: 50%;
          width: 60px;
          height: 60px;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 25px rgba(153, 15, 61, 0.3);
          animation: float 3s ease-in-out infinite;
          margin-bottom: 15px;
          transition: all 0.3s ease;
        }

        .scroll-indicator:hover .scroll-arrow {
          transform: scale(1.1);
          box-shadow: 0 12px 35px rgba(153, 15, 61, 0.5);
        }

        .scroll-arrow .icon-svg {
          width: 24px;
          height: 24px;
          color: white !important;
          stroke: white;
          fill: none;
        }

        @keyframes float {
          0%, 100% { 
            transform: translateY(0px) rotate(0deg); 
          }
          33% { 
            transform: translateY(-10px) rotate(3deg); 
          }
          66% { 
            transform: translateY(-5px) rotate(-3deg); 
          }
        }

        .scroll-text {
          text-align: center;
          z-index: 5;
        }

        .scroll-text span {
          color: #000000;
          font-size: 1rem;
          font-weight: 600;
          display: block;
          margin-bottom: 8px;
          transition: all 0.3s ease;
        }

        .scroll-indicator:hover .scroll-text span {
          color: #990F3D;
          transform: scale(1.05);
        }

        .scroll-dots {
          display: flex;
          justify-content: center;
          gap: 6px;
        }

        .scroll-dots .dot {
          width: 8px;
          height: 8px;
          background: #990F3D;
          border-radius: 50%;
          animation: dotPulse 1.5s infinite;
          opacity: 0.6;
        }

        .scroll-dots .dot:nth-child(2) {
          animation-delay: 0.2s;
        }

        .scroll-dots .dot:nth-child(3) {
          animation-delay: 0.4s;
        }

        @keyframes dotPulse {
          0%, 60%, 100% {
            transform: scale(1);
            opacity: 0.6;
          }
          30% {
            transform: scale(1.4);
            opacity: 1;
          }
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
        .tier-1, .tier-2, .tier-3 { 
          background: transparent;
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          position: relative;
          min-height: 100vh;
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
          grid-template-columns: repeat(2, 1fr);
          gap: 30px;
          margin-bottom: 50px;
          max-width: 800px;
          margin-left: auto;
          margin-right: auto;
        }

        /* Services_New 4-Box Grid Styles */
        .services-new {
          background: transparent;
          overflow: visible;
          min-height: 100vh;
        }

        .services-new-grid {
          margin-bottom: 40px;
        }

        .services-new-header {
          text-align: center;
          margin-bottom: 40px;
        }

        .services-new-header h3 {
          font-size: 1.8rem;
          font-weight: 600;
          color: #000000;
          margin-bottom: 10px;
        }

        .services-new-header p {
          font-size: 1.1rem;
          color: #54463B;
          margin: 0;
        }

        .engagement-options {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 20px;
          margin: 30px auto;
          max-width: 800px;
        }

        .engagement-box {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 2px solid rgba(153, 15, 61, 0.3);
          border-radius: 15px;
          padding: 20px;
          text-align: center;
          flex: 1;
          transition: all 0.3s ease;
        }

        .engagement-box:hover {
          transform: translateY(-3px);
          box-shadow: 0 10px 25px rgba(153, 15, 61, 0.2);
          border-color: rgba(153, 15, 61, 0.5);
        }

        .engagement-badge {
          display: inline-block;
          color: white;
          padding: 6px 16px;
          border-radius: 20px;
          font-size: 0.85rem;
          font-weight: 600;
          margin-bottom: 15px;
        }

        .engagement-badge.low-commitment {
          background: #22c55e;
        }

        .engagement-badge.long-term {
          background: #990F3D;
        }

        .engagement-box h4 {
          font-size: 1.3rem;
          font-weight: 600;
          color: #000000;
          margin: 0 0 15px 0;
        }

        .engagement-details {
          text-align: left;
        }

        .engagement-item {
          font-size: 0.95rem;
          color: #54463B;
          margin-bottom: 8px;
          line-height: 1.4;
        }

        .engagement-arrow {
          font-size: 2rem;
          color: #990F3D;
          font-weight: bold;
          margin: 0 10px;
        }

        .capabilities-section {
          text-align: center;
          margin: 40px 0 30px 0;
        }

        .capabilities-section h3 {
          font-size: 2rem;
          font-weight: 600;
          color: #000000;
          margin: 0;
        }

        .services-new-boxes {
          display: grid;
          grid-template-columns: repeat(2, 1fr);
          gap: 30px;
          max-width: 1000px;
          margin: 0 auto;
          padding: 0 20px;
        }

        .services-new-box {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 2px solid rgba(153, 15, 61, 0.3);
          border-radius: 20px;
          padding: 25px;
          transition: all 0.3s ease;
          text-align: center;
          opacity: 1;
          transform: translateY(0);
          position: relative;
          width: 100%;
          box-sizing: border-box;
        }

        .services-new-box:hover {
          transform: translateY(-5px) scale(1.02);
          background: rgba(255, 255, 255, 0.15);
          box-shadow: 0 20px 40px rgba(153, 15, 61, 0.2);
          border-color: rgba(153, 15, 61, 0.5);
        }

        .services-new-box.animate-in {
          animation: fadeInUp 0.6s ease-out forwards;
        }

        @keyframes fadeInUp {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .box-icon {
          font-size: 3rem;
          margin-bottom: 5px;
          filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.2));
        }

        .services-new-box h4 {
          font-size: 1.2rem;
          font-weight: 600;
          color: #000000;
          margin-bottom: 20px;
          line-height: 1.4;
          min-height: 60px;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .box-capabilities {
          text-align: left;
        }

        .capability {
          font-size: 0.95rem;
          color: #54463B;
          margin-bottom: 8px;
          line-height: 1.4;
          padding-left: 0;
          text-indent: -12px;
          margin-left: 12px;
        }

        .specialty-header {
          font-size: 1rem;
          font-weight: 600;
          color: #990F3D;
          margin-bottom: 12px;
          margin-top: 5px;
        }

        .services-new-usp {
          display: flex;
          justify-content: center;
          margin-bottom: 30px;
        }

        .usp-card {
          background: rgba(153, 15, 61, 0.1);
          border: 2px solid rgba(153, 15, 61, 0.3);
          border-radius: 15px;
          padding: 25px 30px;
          max-width: 800px;
          text-align: center;
          backdrop-filter: blur(10px);
        }

        .usp-card h4 {
          font-size: 1.3rem;
          font-weight: 600;
          color: #990F3D;
          margin-bottom: 15px;
        }

        .usp-card p {
          font-size: 1rem;
          color: #000000;
          line-height: 1.6;
          margin: 0;
        }

        .specialty-grid {
          display: grid;
          grid-template-columns: repeat(2, 1fr);
          gap: 15px;
          margin: 20px 0;
        }

        .specialty-item {
          text-align: left;
          font-size: 0.95rem;
          line-height: 1.5;
          color: #000000;
        }

        .specialty-item strong {
          color: #990F3D;
          display: block;
          margin-bottom: 5px;
        }


        .service-card {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 1px solid rgba(255, 255, 255, 0.2);
          border-radius: 20px;
          padding: 30px;
          transition: all 0.5s ease;
          transform: translateY(-10px);
          box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
        }

        .service-card:hover {
          transform: translateY(-15px);
          background: rgba(255, 255, 255, 0.15);
          box-shadow: 0 25px 50px rgba(0, 0, 0, 0.4);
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
          position: relative;
          margin: 40px auto 0 auto;
          cursor: pointer;
          transition: all 0.3s ease;
          animation: bounce 2s infinite;
          z-index: 100;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 8px;
          width: fit-content;
          text-align: center;
        }

        .section-nav-arrow:hover {
          transform: translateY(-5px);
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

        .service-subtitle {
          margin-bottom: 20px;
          font-style: italic;
          opacity: 0.8;
        }

        .service-features {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-top: 15px;
        }

        .feature-tag {
          background: rgba(255, 255, 255, 0.2);
          padding: 4px 10px;
          border-radius: 12px;
          font-size: 0.8rem;
          color: #000000;
          border: 1px solid rgba(255, 255, 255, 0.3);
          transition: all 0.3s ease;
        }

        .feature-tag:hover {
          background: rgba(255, 255, 255, 0.3);
          transform: translateY(-1px);
        }

        /* Platform Showcase */
        .platform-ui {
          display: grid;
          grid-template-columns: repeat(2, 1fr);
          grid-template-rows: repeat(2, 1fr);
          gap: 40px;
          margin-bottom: 50px;
          max-width: 800px;
          margin-left: auto;
          margin-right: auto;
        }

        .platform-element {
          background: rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(20px);
          border: 2px solid;
          border-radius: 20px;
          padding: 30px;
          transition: all 0.6s ease;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
        }

        .platform-element:hover {
          transform: translateY(-5px) scale(1.02);
        }

        .platform-content {
          flex: 1;
          display: flex;
          flex-direction: column;
        }

        .agent-profile {
          display: flex;
          flex-direction: column;
          align-items: center;
          text-align: center;
          gap: 15px;
          margin-bottom: 8px;
          padding-bottom: 10px;
        }

        .agent-avatar {
          width: 80px;
          height: 80px;
          border-radius: 50%;
          object-fit: cover;
          border: 3px solid #e2e8f0;
        }

        .agent-info {
          display: flex;
          flex-direction: column;
          align-items: center;
        }

        .agent-name {
          font-size: 1.4rem;
          font-weight: 600;
          color: #000000;
          margin: 0;
        }

        .agent-role {
          font-size: 1rem;
          color: #4a5568;
          margin: 0;
          font-weight: 500;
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
          text-align: left;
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
          background: transparent;
          box-shadow: none;
          border: none;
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
          background-color: transparent !important;
          box-shadow: none !important;
          border: none !important;
          outline: none !important;
        }

        .network-node.active {
          opacity: 1;
        }

        .network-node.large .node-pulse {
          width: 140px;
          height: 140px;
          background-color: transparent;
        }

        .network-node.medium .node-pulse {
          width: 130px;
          height: 130px;
          background-color: transparent;
        }

                  .node-pulse {
          background: radial-gradient(circle, rgba(153, 15, 61, 0.9) 0%, rgba(153, 15, 61, 0.2) 60%, transparent 80%);
          border-radius: 50%;
          position: relative;
          border: 3px solid #990F3D;
          box-shadow: none;
          -webkit-box-shadow: none;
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
          white-space: normal;
          text-align: center;
          max-width: 110px;
          line-height: 1.2;
          background-color: transparent;
          z-index: 10;
        }

        .node-title {
          font-size: 0.8rem;
          font-weight: 700;
          color: white;
          text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.8);
          word-wrap: break-word;
          hyphens: auto;
        }

        /* ==================== MESH NETWORK TOPOLOGY ==================== */
        .flow-path {
          stroke: #990F3D;
          stroke-width: 2;
          opacity: 0.4;
          stroke-linecap: round;
          animation: meshFlow 4s infinite;
        }

        @keyframes meshFlow {
          0%, 100% { 
            stroke-dasharray: 15, 8;
            stroke-dashoffset: 0;
            opacity: 0.4;
          }
          25% { 
            stroke-dasharray: 15, 8;
            stroke-dashoffset: 23;
            opacity: 0.7;
          }
          50% { 
            stroke-dasharray: 15, 8;
            stroke-dashoffset: 46;
            opacity: 0.5;
          }
          75% { 
            stroke-dasharray: 15, 8;
            stroke-dashoffset: 23;
            opacity: 0.8;
          }
        }

        .mesh-layout .network-node {
          opacity: 0.8;
          transition: all 0.3s ease;
        }

        .mesh-layout .network-node:hover {
          opacity: 1;
          transform: translate(-50%, -50%) scale(1.1);
          z-index: 10;
        }

        .mesh-layout .network-node.large {
          z-index: 5;
          opacity: 1;
        }

        /* Enhanced mesh network connections */
        .mesh-layout .flow-path:nth-child(odd) {
          animation-delay: -1s;
        }

        .mesh-layout .flow-path:nth-child(even) {
          animation-delay: -2s;
        }

        /* Enhanced Node Interactions */
        .network-node {
          cursor: pointer;
        }

        .network-node:hover .node-pulse {
          background: radial-gradient(circle, rgba(153, 15, 61, 1) 0%, rgba(153, 15, 61, 0.3) 70%);
          box-shadow: 0 0 20px rgba(153, 15, 61, 0.6);
        }

        .network-node:hover .node-title {
          color: #F8ECE4;
          text-shadow: 2px 2px 6px rgba(0, 0, 0, 1);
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
            padding: 0 20px;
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

          .horizontal-carousel {
            height: 300px;
          }

          .carousel-card {
            min-width: 250px;
            height: 240px;
            padding: 20px;
          }

          .carousel-track {
            gap: 20px;
            padding: 20px 30px;
          }

          .card-icon-large {
            font-size: 2.5rem;
          }

          .carousel-card h4 {
            font-size: 1.1rem;
          }

          .carousel-card p {
            font-size: 0.85rem;
          }

          .carousel-header h3 {
            font-size: 1.5rem;
          }

          .carousel-header p {
            font-size: 1rem;
          }

          .progress-bar {
            width: 250px;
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

          .services-new-boxes {
            grid-template-columns: 1fr;
            gap: 20px;
          }

          .services-new-box {
            padding: 25px;
          }
        }
      `}</style>
    </div>
  );
};

export default HomePage;