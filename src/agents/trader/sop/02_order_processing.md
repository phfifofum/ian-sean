# sop: order processing

**document id**: sop-cs-002  
**version**: 1.0  
**last updated**: 2025-01-14  
**department**: customer service  

## purpose
standard procedure for processing customer orders received via email.

## scope
all customer orders from initial email confirmation through payment processing.

## step-by-step procedure

### step 1: order verification
- **confirm product details**: exact items, quantities, conditions
- **verify pricing**: ensure quoted prices are still valid (within 30 minutes)
- **check inventory**: confirm all items are in stock
- **calculate totals**: products + shipping + insurance

### step 2: customer confirmation
```
subject: order confirmation required - [order #]

dear [customer name],

please confirm your order details:

products:
- [quantity] x [product name] @ $[price] each = $[subtotal]
- [additional items if applicable]

subtotal: $[amount]
shipping: $[amount] 
insurance: $[amount]
total: $[total amount]

shipping address:
[customer address]

payment method: [wire/check/ach]

if everything looks correct, please reply "confirmed" and we'll send payment instructions.

best regards,
[name]
```

### step 3: payment instructions
once order confirmed, send payment details:
- **wire transfer**: bank routing, account, reference number
- **check**: mailing address, make payable to
- **ach**: provide ach form and instructions

### step 4: order documentation
- **assign order number**: unique identifier for tracking
- **create order record**: in crm system
- **generate paperwork**: internal processing documents
- **set payment deadline**: typically 24-48 hours

### step 5: payment monitoring
- **daily payment check**: monitor incoming payments
- **match payments**: link received funds to orders
- **payment confirmation**: notify customer when payment received

## order status communication
keep customer informed at each stage:
- order confirmed
- payment instructions sent  
- payment received
- order being prepared
- shipped with tracking

## quality standards
- **accuracy**: zero errors in product or pricing
- **timeliness**: process orders same day when possible
- **communication**: clear updates at each step
- **documentation**: complete records for all orders

## escalation triggers
- orders over $[x] amount
- payment method concerns
- inventory shortage
- customer payment delays

## compliance requirements
- maintain order records for [x] years
- document all customer communications
- verify customer identity for large orders
- include required disclaimers