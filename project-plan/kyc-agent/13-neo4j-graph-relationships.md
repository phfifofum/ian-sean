# Neo4j Graph Relationships

## Overview

Neo4j serves as the relationship and knowledge graph database for the KYC system, modeling complex relationships between customers, regulatory requirements, investigation patterns, and compliance frameworks. This graph structure enables sophisticated relationship analysis, regulatory knowledge traversal, and investigation pathway mapping.

## Graph Data Model Architecture

### Core Node Types

#### Customer Nodes
```cypher
// Individual Customer Node
CREATE (c:Customer:Individual {
    id: "uuid",
    customerNumber: "string",
    riskScore: integer,
    riskCategory: "low|medium|high",
    verificationStatus: "verified|pending|failed",
    pepStatus: boolean,
    onboardingDate: datetime,
    lastReviewDate: datetime
})

// Corporate Customer Node  
CREATE (c:Customer:Corporate {
    id: "uuid", 
    customerNumber: "string",
    companyName: "string",
    incorporationJurisdiction: "string",
    riskScore: integer,
    ownershipStructureComplexity: "simple|moderate|complex"
})
```

#### Regulatory Framework Nodes
```cypher
// Regulation Node (MLR 2017, FATCA, etc.)
CREATE (r:Regulation {
    id: "uuid",
    regulationCode: "MLR_2017",
    regulationName: "Money Laundering Regulations 2017", 
    jurisdiction: "UK",
    effectiveDate: datetime,
    lastUpdated: datetime
})

// Regulatory Requirement Node
CREATE (req:Requirement {
    id: "uuid",
    requirementCode: "CDD_INDIVIDUAL",
    requirementTitle: "Customer Due Diligence - Individual",
    description: "Identity verification requirements for individual customers",
    riskLevel: "standard|enhanced",
    mandatoryControls: ["identity_verification", "address_verification"]
})

// Compliance Control Node
CREATE (ctrl:Control {
    id: "uuid",
    controlCode: "ONFIDO_IDENTITY_CHECK",
    controlName: "Onfido Identity Verification",
    controlType: "automated|manual|hybrid",
    serviceProvider: "Onfido",
    effectiveness: "high|medium|low"
})
```

#### Transaction and Case Nodes
```cypher
// Transaction Node
CREATE (t:Transaction {
    id: "uuid",
    transactionReference: "string",
    amount: decimal,
    currency: "string",
    transactionDate: datetime,
    metalType: "gold|silver|platinum|palladium",
    transactionType: "buy|sell|storage|delivery",
    riskFlags: ["high_value", "cash_transaction", "cross_border"]
})

// Investigation Case Node
CREATE (case:Case {
    id: "uuid",
    caseNumber: "string",
    caseType: "onboarding|monitoring|investigation",
    priority: "critical|high|medium|low",
    status: "open|investigating|closed",
    createdDate: datetime,
    sarRequired: boolean
})

// Alert Node
CREATE (alert:Alert {
    id: "uuid",
    alertType: "threshold_breach|pattern_anomaly|screening_hit",
    severity: "critical|high|medium|low",
    alertDate: datetime,
    resolved: boolean,
    falsePositive: boolean
})
```

### Relationship Types

#### Customer Relationships
```cypher
// Beneficial ownership for corporate customers
CREATE (individual:Customer:Individual)-[:BENEFICIAL_OWNER {
    ownershipPercentage: 25.5,
    ownershipType: "direct|indirect",
    controlType: "voting|economic|both",
    verificationDate: datetime
}]->(corporate:Customer:Corporate)

// Family relationships for PEP analysis
CREATE (customer1:Customer)-[:FAMILY_MEMBER {
    relationshipType: "spouse|child|parent|sibling",
    pepRelevance: boolean,
    verificationSource: "string"
}]->(customer2:Customer)

// Business relationships
CREATE (customer1:Customer)-[:BUSINESS_RELATIONSHIP {
    relationshipType: "director|shareholder|partner|employee",
    startDate: datetime,
    endDate: datetime,
    active: boolean
}]->(customer2:Customer)
```

#### Transaction Relationships
```cypher
// Customer transaction history
CREATE (customer:Customer)-[:CONDUCTED {
    role: "buyer|seller|beneficiary",
    relationshipStrength: decimal // frequency-based scoring
}]->(transaction:Transaction)

// Related transactions (potential structuring)
CREATE (t1:Transaction)-[:RELATED_TO {
    relationshipType: "structured|linked|suspicious",
    timeDifference: duration,
    amountSimilarity: decimal,
    confidenceScore: decimal
}]->(t2:Transaction)

// Transaction chains for layering detection
CREATE (t1:Transaction)-[:FOLLOWED_BY {
    timeGap: duration,
    amountFlow: decimal,
    suspicionLevel: "low|medium|high"
}]->(t2:Transaction)
```

#### Regulatory Compliance Relationships
```cypher
// Regulation to requirement mapping
CREATE (regulation:Regulation)-[:MANDATES {
    complianceLevel: "required|recommended|optional",
    effectiveDate: datetime,
    applicability: "all_customers|high_risk_only|pep_only"
}]->(requirement:Requirement)

// Requirement to control implementation
CREATE (requirement:Requirement)-[:IMPLEMENTED_BY {
    controlStrength: "primary|secondary|compensating",
    automationLevel: "fully_automated|semi_automated|manual",
    effectiveness: decimal
}]->(control:Control)

// Customer compliance status
CREATE (customer:Customer)-[:COMPLIES_WITH {
    complianceStatus: "compliant|non_compliant|partial",
    lastAssessment: datetime,
    nextReview: datetime,
    assessedBy: "agent|human|system"
}]->(requirement:Requirement)
```

#### Investigation Relationships
```cypher
// Case investigation relationships
CREATE (case:Case)-[:INVESTIGATES {
    investigationScope: "primary|secondary|related",
    evidenceStrength: "strong|moderate|weak"
}]->(customer:Customer)

// Alert to case conversion
CREATE (alert:Alert)-[:TRIGGERS {
    escalationReason: "threshold_breach|pattern_detected|human_decision",
    priorityLevel: "critical|high|medium|low",
    automatedDecision: boolean
}]->(case:Case)

// Case relationships for pattern analysis  
CREATE (case1:Case)-[:RELATED_CASE {
    relationshipType: "similar_pattern|same_customer|connected_network",
    similarity: decimal,
    investigationOutcome: "confirmed_link|no_connection|inconclusive"
}]->(case2:Case)
```

## Graph Queries for Agent Operations

### Customer Risk Assessment Queries

#### Beneficial Ownership Analysis
```cypher
// Find complete beneficial ownership structure
MATCH path = (individual:Customer:Individual)-[:BENEFICIAL_OWNER*1..3]->(corporate:Customer:Corporate)
WHERE corporate.id = $corporateCustomerId
RETURN path,
       [rel in relationships(path) | rel.ownershipPercentage] as ownershipChain,
       reduce(total = 0, rel in relationships(path) | total + rel.ownershipPercentage) as totalOwnership
```

#### PEP Network Analysis
```cypher
// Identify PEP-related customers and their risk exposure
MATCH (pepCustomer:Customer {pepStatus: true})
MATCH (pepCustomer)-[:FAMILY_MEMBER|:BUSINESS_RELATIONSHIP*1..2]-(relatedCustomer:Customer)
RETURN pepCustomer.customerNumber,
       relatedCustomer.customerNumber, 
       relatedCustomer.riskScore,
       type(last(relationships(path))) as connectionType,
       length(path) as degreeOfSeparation
ORDER BY relatedCustomer.riskScore DESC
```

### Transaction Pattern Detection

#### Structuring Detection
```cypher
// Find potential transaction structuring patterns
MATCH (customer:Customer)-[:CONDUCTED]->(t:Transaction)
WHERE t.transactionDate >= datetime() - duration('P7D')
  AND t.amount < 10000 // Below CTR threshold
WITH customer, collect(t) as transactions, sum(t.amount) as totalAmount
WHERE size(transactions) >= 3 AND totalAmount >= 10000
RETURN customer.customerNumber,
       size(transactions) as transactionCount,
       totalAmount,
       [t in transactions | {amount: t.amount, date: t.transactionDate}] as transactionDetails
```

#### Transaction Network Analysis
```cypher
// Identify suspicious transaction networks
MATCH path = (c1:Customer)-[:CONDUCTED]->(t1:Transaction)-[:RELATED_TO*1..3]->(t2:Transaction)<-[:CONDUCTED]-(c2:Customer)
WHERE c1 <> c2
  AND all(rel in relationships(path) WHERE type(rel) = 'RELATED_TO' OR type(rel) = 'CONDUCTED')
WITH c1, c2, collect(distinct path) as paths, 
     sum([t in nodes(path) WHERE t:Transaction | t.amount]) as totalFlow
WHERE size(paths) >= 2 AND totalFlow >= 50000
RETURN c1.customerNumber, c2.customerNumber, 
       size(paths) as connectionStrength,
       totalFlow as suspiciousAmount
```

### Regulatory Compliance Analysis

#### Compliance Coverage Assessment
```cypher
// Assess customer compliance with all applicable regulations
MATCH (customer:Customer {id: $customerId})
MATCH (regulation:Regulation)-[:MANDATES]->(requirement:Requirement)
OPTIONAL MATCH (customer)-[compliance:COMPLIES_WITH]->(requirement)
RETURN regulation.regulationName,
       requirement.requirementTitle,
       CASE 
         WHEN compliance IS NULL THEN 'not_assessed'
         ELSE compliance.complianceStatus 
       END as status,
       requirement.riskLevel
ORDER BY requirement.riskLevel DESC
```

#### Control Effectiveness Analysis
```cypher
// Evaluate control effectiveness for regulatory requirements
MATCH (requirement:Requirement)-[:IMPLEMENTED_BY]->(control:Control)
MATCH (regulation:Regulation)-[:MANDATES]->(requirement)
RETURN regulation.regulationCode,
       requirement.requirementCode,
       collect({
         controlName: control.controlName,
         effectiveness: control.effectiveness,
         automationLevel: control.automationLevel
       }) as implementedControls,
       avg(control.effectiveness) as averageEffectiveness
ORDER BY averageEffectiveness ASC
```

### Investigation Support Queries

#### Evidence Network Mapping
```cypher
// Map evidence relationships for investigation cases
MATCH (case:Case {id: $caseId})-[:INVESTIGATES]->(customer:Customer)
MATCH (customer)-[:CONDUCTED]->(transaction:Transaction)
OPTIONAL MATCH (transaction)-[:RELATED_TO]-(relatedTransaction:Transaction)
OPTIONAL MATCH (relatedTransaction)<-[:CONDUCTED]-(relatedCustomer:Customer)
RETURN case.caseNumber,
       customer.customerNumber,
       collect(distinct transaction.id) as directTransactions,
       collect(distinct relatedTransaction.id) as relatedTransactions,
       collect(distinct relatedCustomer.customerNumber) as connectedCustomers
```

#### Pattern-Based Case Similarity
```cypher
// Find similar investigation cases based on customer and transaction patterns
MATCH (targetCase:Case {id: $caseId})-[:INVESTIGATES]->(targetCustomer:Customer)
MATCH (targetCustomer)-[:CONDUCTED]->(targetTransaction:Transaction)
MATCH (similarCase:Case)-[:INVESTIGATES]->(similarCustomer:Customer)  
MATCH (similarCustomer)-[:CONDUCTED]->(similarTransaction:Transaction)
WHERE targetCase <> similarCase
  AND targetTransaction.transactionType = similarTransaction.transactionType
  AND abs(targetTransaction.amount - similarTransaction.amount) < (targetTransaction.amount * 0.1)
RETURN similarCase.caseNumber,
       similarCase.status,
       similarCustomer.customerNumber,
       count(similarTransaction) as similarTransactionCount,
       avg(similarTransaction.amount) as averageAmount
ORDER BY similarTransactionCount DESC
```

## Graph Analytics for Agent Intelligence

### Customer Behavior Analysis

#### Transaction Velocity Trends
```cypher
// Analyze customer transaction velocity changes over time
MATCH (customer:Customer {id: $customerId})-[:CONDUCTED]->(t:Transaction)
WITH customer, t.transactionDate as date, count(t) as dailyCount, sum(t.amount) as dailyAmount
ORDER BY date
WITH customer, 
     collect({date: date, count: dailyCount, amount: dailyAmount}) as timeline,
     avg(dailyCount) as avgDailyCount,
     stdev(dailyCount) as stdevCount
RETURN customer.customerNumber,
       timeline,
       avgDailyCount,
       stdevCount,
       [period in timeline WHERE period.count > (avgDailyCount + 2 * stdevCount)] as anomalousPeriods
```

#### Risk Score Propagation
```cypher
// Calculate risk propagation through customer networks
MATCH (highRiskCustomer:Customer)
WHERE highRiskCustomer.riskScore >= 70
MATCH path = (highRiskCustomer)-[:FAMILY_MEMBER|:BUSINESS_RELATIONSHIP|:BENEFICIAL_OWNER*1..2]-(connectedCustomer:Customer)
WITH connectedCustomer, 
     collect(distinct highRiskCustomer) as riskSources,
     min(length(path)) as closestConnection
RETURN connectedCustomer.customerNumber,
       connectedCustomer.riskScore as currentRiskScore,
       size(riskSources) as riskConnectionCount,
       closestConnection,
       avg([source in riskSources | source.riskScore]) as averageConnectedRisk
ORDER BY riskConnectionCount DESC, closestConnection ASC
```

### Regulatory Knowledge Graph Queries

#### Regulation Impact Assessment
```cypher
// Assess impact of regulatory changes on customer base
MATCH (regulation:Regulation {regulationCode: $regulationCode})
MATCH (regulation)-[:MANDATES]->(requirement:Requirement)
MATCH (customer:Customer)-[:COMPLIES_WITH]->(requirement)
WITH regulation, requirement, 
     count(customer) as affectedCustomers,
     count(CASE WHEN customer.riskScore >= 70 THEN 1 END) as highRiskAffected
RETURN regulation.regulationName,
       requirement.requirementTitle,
       affectedCustomers,
       highRiskAffected,
       round(100.0 * highRiskAffected / affectedCustomers, 2) as highRiskPercentage
ORDER BY highRiskPercentage DESC
```

## Performance Optimization

### Index Strategy
```cypher
// Customer identification indexes
CREATE INDEX customer_id_index FOR (c:Customer) ON (c.id);
CREATE INDEX customer_number_index FOR (c:Customer) ON (c.customerNumber);
CREATE INDEX customer_risk_index FOR (c:Customer) ON (c.riskScore);

// Transaction performance indexes  
CREATE INDEX transaction_date_index FOR (t:Transaction) ON (t.transactionDate);
CREATE INDEX transaction_amount_index FOR (t:Transaction) ON (t.amount);
CREATE INDEX transaction_reference_index FOR (t:Transaction) ON (t.transactionReference);

// Case investigation indexes
CREATE INDEX case_status_index FOR (c:Case) ON (c.status);
CREATE INDEX case_priority_index FOR (c:Case) ON (c.priority);
CREATE INDEX case_created_index FOR (c:Case) ON (c.createdDate);

// Composite indexes for common query patterns
CREATE INDEX customer_risk_status_index FOR (c:Customer) ON (c.riskScore, c.verificationStatus);
```

### Query Performance Optimization
```cypher
// Optimized query with query hints for large datasets
MATCH (customer:Customer)
WHERE customer.riskScore >= 70
USING INDEX customer:Customer(riskScore)
MATCH (customer)-[:CONDUCTED]->(transaction:Transaction)
WHERE transaction.transactionDate >= datetime() - duration('P30D')  
USING INDEX transaction:Transaction(transactionDate)
RETURN customer.customerNumber, count(transaction) as recentTransactionCount
ORDER BY recentTransactionCount DESC
LIMIT 100
```

## Integration with Agent System

### Agent Query Interfaces
```python
# Python interface for agent queries
class GraphQueryService:
    def __init__(self, neo4j_driver):
        self.driver = neo4j_driver
    
    def get_customer_network(self, customer_id, max_depth=2):
        """Retrieve customer relationship network for risk assessment"""
        query = """
        MATCH path = (customer:Customer {id: $customerId})-[*1..$maxDepth]-(connected)
        WHERE connected:Customer OR connected:Transaction
        RETURN path
        """
        with self.driver.session() as session:
            return session.run(query, customerId=customer_id, maxDepth=max_depth)
    
    def detect_suspicious_patterns(self, pattern_type, threshold_params):
        """Execute pattern detection queries for monitoring agents"""
        patterns = {
            'structuring': self._get_structuring_query(),
            'layering': self._get_layering_query(),
            'circular': self._get_circular_trading_query()
        }
        query = patterns.get(pattern_type)
        with self.driver.session() as session:
            return session.run(query, **threshold_params)
```

### Real-time Graph Updates
```cypher
// Procedures for real-time graph maintenance
CREATE OR REPLACE PROCEDURE updateCustomerRiskScore(customerId STRING, newRiskScore INTEGER)
CALL {
    MATCH (customer:Customer {id: customerId})
    SET customer.riskScore = newRiskScore,
        customer.lastUpdated = datetime()
    
    // Propagate risk changes to connected customers
    MATCH (customer)-[:FAMILY_MEMBER|:BUSINESS_RELATIONSHIP]-(connected:Customer)
    SET connected.lastRiskReview = datetime()
    
    RETURN customer.customerNumber as updated
} IN TRANSACTIONS OF 100 ROWS;
```

## Data Governance and Compliance

### Access Control
```cypher
// Role-based access control for graph data
CALL dbms.security.createRole('investigation_agents');
CALL dbms.security.createRole('monitoring_agents'); 
CALL dbms.security.createRole('onboarding_agents');

// Grant appropriate permissions
CALL dbms.security.addRoleToUser('investigation_agents', 'investigation_agent_user');
GRANT MATCH {*} ON GRAPH * TO investigation_agents;
DENY WRITE ON GRAPH * TO investigation_agents; // Read-only for analysis agents
```

### Data Lineage Tracking
```cypher
// Track data source and quality for compliance
(:Customer)-[:SOURCED_FROM {
    dataSource: "onfido_verification",
    dataQuality: "high", 
    lastVerified: datetime(),
    verificationMethod: "automated"
}]->(:DataSource)
```

## Future Enhancements

### Graph Machine Learning
```cypher
// Graph algorithms for enhanced pattern detection
CALL gds.graph.project('customer_network', 
    ['Customer', 'Transaction'], 
    ['CONDUCTED', 'RELATED_TO', 'FAMILY_MEMBER'])

// Community detection for suspicious networks
CALL gds.louvain.stream('customer_network')
YIELD nodeId, communityId
WITH gds.util.asNode(nodeId) as customer, communityId
WHERE customer:Customer
RETURN communityId, collect(customer.customerNumber) as communityMembers
ORDER BY size(communityMembers) DESC
```

### Advanced Analytics Integration
```cypher
// Integration points for machine learning models
MATCH (customer:Customer)-[:CONDUCTED]->(t:Transaction)
WITH customer, 
     collect({amount: t.amount, date: t.transactionDate, type: t.transactionType}) as features
RETURN customer.id, features
// Export to ML pipeline for behavioral modeling
```