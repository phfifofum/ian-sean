import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const GraphTab = ({ data, onRefresh, isLoading }) => {
  const svgRef = useRef();

  useEffect(() => {
    console.log('GraphTab: Received data:', data);
    if (data && data.nodes && (data.links || data.relationships)) {
      console.log('GraphTab: Drawing graph with', data.nodes.length, 'nodes and', (data.relationships || data.links || []).length, 'links');
      drawGraph();
    } else {
      console.log('GraphTab: No data or missing nodes/relationships', {
        hasData: !!data,
        hasNodes: !!(data?.nodes),
        hasLinks: !!(data?.links),
        hasRelationships: !!(data?.relationships)
      });
    }
  }, [data]);

  const drawGraph = () => {
    const svg = d3.select(svgRef.current);
    svg.selectAll('*').remove(); // Clear previous graph

    // Get the container dimensions dynamically
    const parentContainer = svg.node().parentElement;
    const width = parentContainer.clientWidth;
    const height = Math.max(600, window.innerHeight - 400); // At least 600px, but use more if available

    svg
      .attr('width', width)
      .attr('height', height)
      .style('width', '100%')
      .style('height', `${height}px`);

    // Create container for all graph elements first
    const graphContainer = svg.append('g')
      .attr('class', 'graph-container');

    // Create zoom behavior
    const zoom = d3.zoom()
      .scaleExtent([0.1, 10]) // Min zoom 0.1x, max zoom 10x
      .on('zoom', (event) => {
        graphContainer.attr('transform', event.transform);
      });

    // Apply zoom to SVG
    svg.call(zoom);

    // Process nodes to have proper id and type fields
    const processedNodes = data.nodes.map((node, index) => ({
      ...node,
      id: node.node_id, // Use node_id as the primary identifier
      internal_id: node.props?.id || node.id || `node_${index}`,
      type: node.labels?.[0]?.toLowerCase() || node.type || 'unknown',
      label: node.props?.title || node.props?.name || node.label || node.props?.id || `Node ${node.node_id}`
    }));

    console.log('GraphTab: Processed nodes:', processedNodes.length, processedNodes.slice(0, 3));

    // Get valid node IDs for filtering relationships
    const validNodeIds = new Set(processedNodes.map(node => node.id));
    console.log('GraphTab: Valid node IDs:', Array.from(validNodeIds).slice(0, 10));

    // Process relationships and filter out those referencing non-existent nodes
    const allLinks = (data.relationships || data.links || []).map(link => ({
      ...link,
      source: link.source,  // These are numeric node_ids from Neo4j
      target: link.target   // These are numeric node_ids from Neo4j  
    }));

    const processedLinks = allLinks.filter(link => 
      validNodeIds.has(link.source) && validNodeIds.has(link.target)
    );

    console.log('GraphTab: All links:', allLinks.length, 'Valid links:', processedLinks.length);
    console.log('GraphTab: Sample processed links:', processedLinks.slice(0, 3));
    
    // Create simulation
    const simulation = d3.forceSimulation(processedNodes)
      .force('link', d3.forceLink(processedLinks).id(d => d.id))
      .force('charge', d3.forceManyBody().strength(-300))
      .force('center', d3.forceCenter(width / 2, height / 2));

    // Add links to graphContainer
    const link = graphContainer.append('g')
      .selectAll('line')
      .data(processedLinks)
      .enter().append('line')
      .attr('stroke', '#999')
      .attr('stroke-opacity', 0.6)
      .attr('stroke-width', d => Math.sqrt(d.value || 1));

    // Add nodes to graphContainer
    const node = graphContainer.append('g')
      .selectAll('circle')
      .data(processedNodes)
      .enter().append('circle')
      .attr('r', d => d.type === 'article' ? 8 : d.type === 'source' ? 6 : 4)
      .attr('fill', d => {
        switch(d.type) {
          case 'article': return '#667eea';
          case 'source': return '#4CAF50';
          case 'topic': return '#FF9800';
          case 'entity': return '#9C27B0';
          default: return '#999';
        }
      })
      .call(d3.drag()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended));

    // Add labels to graphContainer
    const label = graphContainer.append('g')
      .selectAll('text')
      .data(processedNodes)
      .enter().append('text')
      .text(d => d.label || d.name || d.id)
      .style('font-size', '12px')
      .style('fill', '#333')
      .attr('dx', 12)
      .attr('dy', 4);

    // Add tooltips
    node.append('title')
      .text(d => `${d.type}: ${d.label || d.name || d.id}`);

    // Function to fit graph to view
    const fitGraphToView = () => {
      // Wait for simulation to settle a bit
      setTimeout(() => {
        const bounds = graphContainer.node().getBBox();
        const parent = svg.node().getBoundingClientRect();
        const fullWidth = bounds.width;
        const fullHeight = bounds.height;
        
        if (fullWidth === 0 || fullHeight === 0) return; // Skip if no content
        
        const centerX = bounds.x + fullWidth / 2;
        const centerY = bounds.y + fullHeight / 2;
        
        // Calculate scale to fit with some padding
        const scale = Math.min(
          parent.width / (fullWidth * 1.2),   // 20% padding
          parent.height / (fullHeight * 1.2)  // 20% padding
        );
        
        const transform = d3.zoomIdentity
          .translate(parent.width / 2, parent.height / 2)
          .scale(scale)
          .translate(-centerX, -centerY);
        
        svg.transition()
          .duration(1000)
          .call(zoom.transform, transform);
      }, 1000); // Wait 1 second for initial layout
    };

    // Update positions on tick
    simulation.on('tick', () => {
      link
        .attr('x1', d => d.source.x)
        .attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x)
        .attr('y2', d => d.target.y);

      node
        .attr('cx', d => d.x)
        .attr('cy', d => d.y);

      label
        .attr('x', d => d.x)
        .attr('y', d => d.y);
    });

    // Fit graph to view after simulation settles
    simulation.on('end', fitGraphToView);
    
    // Also trigger fit immediately
    fitGraphToView();

    function dragstarted(event, d) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      d.fx = d.x;
      d.fy = d.y;
    }

    function dragged(event, d) {
      d.fx = event.x;
      d.fy = event.y;
    }

    function dragended(event, d) {
      if (!event.active) simulation.alphaTarget(0);
      d.fx = null;
      d.fy = null;
    }
  };

  if (isLoading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        Loading Neo4j graph data...
      </div>
    );
  }

  const stats = data?.statistics || {};
  const nodes = data?.nodes || [];
  const links = data?.relationships || data?.links || [];

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>{data?.total_nodes || nodes.length}</h3>
          <p>Total Nodes</p>
        </div>
        <div className="stat-card">
          <h3>{data?.total_relationships || links.length}</h3>
          <p>Relationships</p>
        </div>
        <div className="stat-card">
          <h3>{nodes.filter(n => n.labels?.includes('Article')).length}</h3>
          <p>Article Nodes</p>
        </div>
        <div className="stat-card">
          <h3>{nodes.filter(n => n.labels?.includes('Entity')).length + nodes.filter(n => n.labels?.includes('Source')).length}</h3>
          <p>Entity/Source Nodes</p>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '10px' }}>
        <button className="refresh-btn" onClick={onRefresh} disabled={isLoading}>
          {isLoading ? <div className="spinner"></div> : '🔄 Refresh Graph Data'}
        </button>
        <button 
          className="refresh-btn" 
          onClick={() => {
            const svg = d3.select(svgRef.current);
            svg.transition().duration(750).call(
              d3.zoom().transform,
              d3.zoomIdentity
            );
          }}
          style={{ background: '#4CAF50' }}
        >
          🏠 Reset Zoom
        </button>
        <button 
          className="refresh-btn" 
          onClick={() => {
            const svg = d3.select(svgRef.current);
            const graphContainer = svg.select('.graph-container');
            const zoom = d3.zoom();
            
            const bounds = graphContainer.node()?.getBBox();
            if (!bounds) return;
            
            const parent = svg.node().getBoundingClientRect();
            const fullWidth = bounds.width;
            const fullHeight = bounds.height;
            
            if (fullWidth === 0 || fullHeight === 0) return;
            
            const centerX = bounds.x + fullWidth / 2;
            const centerY = bounds.y + fullHeight / 2;
            
            const scale = Math.min(
              parent.width / (fullWidth * 1.2),
              parent.height / (fullHeight * 1.2)
            );
            
            const transform = d3.zoomIdentity
              .translate(parent.width / 2, parent.height / 2)
              .scale(scale)
              .translate(-centerX, -centerY);
            
            svg.transition().duration(750).call(zoom.transform, transform);
          }}
          style={{ background: '#2196F3' }}
        >
          📐 Fit to View
        </button>
        <div style={{ fontSize: '12px', color: '#666', marginLeft: '10px' }}>
          💡 <strong>Zoom:</strong> Mouse wheel | <strong>Pan:</strong> Click & drag | <strong>Move nodes:</strong> Drag nodes
        </div>
      </div>

      {data && data.error ? (
        <div className="error">
          Neo4j Connection Error: {data.error}
          <br />
          <small>Make sure Neo4j is running with: docker-compose -f docker-compose.dev.yml up -d</small>
        </div>
      ) : nodes.length > 0 ? (
        <div>
          <div style={{ 
            background: 'white', 
            border: '1px solid #ddd', 
            borderRadius: '8px', 
            padding: '20px', 
            margin: '20px 0' 
          }}>
            <h4>Graph Visualization</h4>
            <div style={{ marginBottom: '10px', fontSize: '14px', color: '#666' }}>
              <span style={{ color: '#667eea' }}>● Articles</span> {' | '}
              <span style={{ color: '#4CAF50' }}>● Sources</span> {' | '}
              <span style={{ color: '#FF9800' }}>● Topics</span> {' | '}
              <span style={{ color: '#9C27B0' }}>● Entities</span>
            </div>
            <svg ref={svgRef} style={{ border: '1px solid #eee' }}></svg>
          </div>

          <div>
            <h4>Recent Relationships</h4>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Relationship</th>
                  <th>Target</th>
                  <th>Type</th>
                </tr>
              </thead>
              <tbody>
                {links.slice(0, 20).map((link, index) => (
                  <tr key={index}>
                    <td>{link.source_label || link.source}</td>
                    <td>
                      <span style={{
                        background: '#667eea',
                        color: 'white',
                        padding: '2px 6px',
                        borderRadius: '4px',
                        fontSize: '12px'
                      }}>
                        {link.type || 'RELATED_TO'}
                      </span>
                    </td>
                    <td>{link.target_label || link.target}</td>
                    <td>{link.relationship_type || 'connection'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
          <h3>No Graph Data Available</h3>
          <p>No nodes or relationships found in the Neo4j database.</p>
          <p>Try processing some articles first or check if Neo4j is running.</p>
        </div>
      )}
    </div>
  );
};

export default GraphTab;