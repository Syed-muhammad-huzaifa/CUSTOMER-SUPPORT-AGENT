---
name: customer-identification
description: Identifies and unifies customer identity across multiple communication channels (email, WhatsApp, web form) by matching identifiers and merging conversation history. This skill should be used at the start of every customer interaction to retrieve unified customer context and enable personalized support.
---

# Customer Identification Skill

Identify and unify customer identity across **multiple channels** by matching identifiers (email, phone, name) and retrieving merged conversation history.

## What This Skill Does

- Matches customers across channels (email, WhatsApp, web form)
- Looks up customer by identifier (email address, phone number)
- Returns unified customer_id and profile
- Retrieves merged conversation history from all channels
- Creates new customer records for first-time contacts
- Handles identifier conflicts and duplicates

## What This Skill Does NOT Do

- Analyze sentiment (use Sentiment Analysis Skill)
- Search knowledge base (use Knowledge Retrieval Skill)
- Make escalation decisions (use Escalation Decision Skill)
- Format responses (use Channel Adaptation Skill)
- Authenticate or authorize users (security concern)

---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing customer database schema, identifier matching logic |
| **Conversation** | Customer data sources, privacy requirements, identifier types |
| **Skill References** | Identity resolution patterns from `references/` |
| **User Guidelines** | Data retention policies, GDPR compliance requirements |

Ensure all required context is gathered before implementing.
Only ask user for THEIR specific requirements (domain expertise is in this skill).

---

## Identification Workflow

### Step 1: Extract Identifiers

```
Input: message metadata from channel
  ↓
Extract available identifiers based on channel
  ↓
EMAIL:
  - Primary: email address (required)
  - Secondary: sender name (optional)
  ↓
WHATSAPP:
  - Primary: phone number (required)
  - Secondary: contact name (optional)
  ↓
WEB_FORM:
  - Primary: email address (required)
  - Secondary: name field (optional)
  ↓
Validate identifier format
  - Email: RFC 5322 format
  - Phone: E.164 format (+country code)
  - Name: non-empty string
```

### Step 2: Lookup Customer

```
Identifiers extracted
  ↓
Query customer database
  ↓
Primary lookup (exact match):
  - Search by email (if available)
  - Search by phone (if available)
  ↓
If found → Return customer_id + profile
  ↓
If not found → Check for secondary matches
  - Fuzzy name matching (if name provided)
  - Similar email domains (typo detection)
  ↓
If secondary match found → Flag for verification
If no match → Proceed to Step 3 (new customer)
```

### Step 3: Handle New Customer

```
No existing customer found
  ↓
Create new customer record
  - Generate unique customer_id (UUID)
  - Store primary identifier (email or phone)
  - Store secondary identifiers (name, etc.)
  - Set created_at timestamp
  - Initialize empty conversation history
  ↓
Return new customer_id + empty profile
```

### Step 4: Retrieve Conversation History

```
Customer identified (existing or new)
  ↓
Query conversation history table
  - Filter by customer_id
  - Include all channels (email, whatsapp, web_form)
  - Order by timestamp DESC
  - Limit to last N messages (default: 10)
  ↓
Aggregate history across channels
  - Merge messages from all sources
  - Preserve channel metadata
  - Include sentiment scores (if available)
  - Include escalation events
  ↓
Return merged history with metadata
```

### Step 5: Link Identifiers (Cross-Channel Matching)

```
Customer identified on one channel
  ↓
Check for additional identifiers
  - Email customer also has phone? → Link phone to customer_id
  - WhatsApp customer provides email? → Link email to customer_id
  ↓
Update customer record with new identifiers
  - Add to identifiers table (customer_id, identifier_type, identifier_value)
  - Enable future cross-channel recognition
  ↓
Return updated customer profile
```

### Step 6: Return Unified Profile

```
All lookups and linking complete
  ↓
Construct unified customer profile
  - customer_id (UUID)
  - primary_identifier (email or phone)
  - all_identifiers (list of linked identifiers)
  - name (if available)
  - conversation_history (merged from all channels)
  - metadata (created_at, last_seen, total_messages)
  ↓
Return profile to caller
```

---

## Database Schema

Complete database schema with tables, indexes, triggers, and helper functions available in `assets/database-schema.sql`. Key tables:

- **customers**: Core profiles with primary identifiers
- **customer_identifiers**: Cross-channel identifier linking
- **conversation_history**: Message history across all channels
- **customer_consents**: GDPR/CCPA consent tracking
- **audit_log**: Compliance audit trail

See `assets/database-schema.sql` for full schema with constraints, indexes, and functions.

---

## Identifier Matching

Matching algorithms use a three-tier approach:

1. **Exact match** (primary): Case-insensitive, normalized
2. **Fuzzy match** (secondary): Levenshtein distance, similarity scoring
3. **Manual review** (tertiary): Conflicts flagged for human resolution

**Email matching**: Exact → Domain → Typo detection
**Phone matching**: Exact → Normalized (E.164) → Format variations
**Name matching**: Exact → Fuzzy (>0.8 similarity) → Name variations

See `references/identity-resolution-patterns.md` for complete algorithms, confidence scoring, and deduplication strategies.

---

## Cross-Channel Linking

Customers are linked across channels progressively:

1. First contact creates customer_id with primary identifier
2. Additional identifiers linked when discovered
3. Future contacts on any channel retrieve unified history

**Example**: Email customer provides phone → phone linked to existing customer_id → WhatsApp messages now load email history

See `references/identity-resolution-patterns.md` for linking strategies and conflict resolution.

---

## Privacy and Security

**GDPR Rights Supported**:
- Right to Access (data export)
- Right to Erasure (deletion)
- Right to Portability (JSON export)

**Data Retention**:
- Conversation history: 90 days
- Customer profiles: Until deletion request
- Audit logs: 7 years

**Encryption**: PII encrypted at rest and in transit

See `references/privacy-compliance.md` for complete GDPR/CCPA compliance implementation, consent management, and breach notification procedures.

---

## Integration Patterns

### As MCP Tool

```python
from mcp.server import Server

server = Server("customer-success-fte")

@server.tool("identify_customer")
async def identify_customer(
    channel: str,
    identifier: str,
    identifier_type: str,
    name: str = None
) -> dict:
    """Identify customer and retrieve unified profile."""
    # Implementation follows workflow above
    pass
```

### As OpenAI Agents SDK Function Tool

```python
from agents import function_tool
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"

class IdentifierType(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    NAME = "name"

class CustomerIdentificationInput(BaseModel):
    channel: Channel = Field(description="Communication channel")
    identifier: str = Field(description="Primary identifier (email or phone)")
    identifier_type: IdentifierType = Field(description="Type of identifier")
    name: Optional[str] = Field(None, description="Customer name if available")

class ConversationMessage(BaseModel):
    channel: str
    message_text: str
    message_type: str
    sentiment_score: Optional[float]
    created_at: str

class CustomerProfile(BaseModel):
    customer_id: str
    primary_identifier: str
    all_identifiers: List[str]
    name: Optional[str]
    conversation_history: List[ConversationMessage]
    total_messages: int
    created_at: str
    last_seen: str

@function_tool
async def identify_customer(input: CustomerIdentificationInput) -> CustomerProfile:
    """Identify customer and retrieve unified profile with conversation history."""
    # Implementation follows workflow above
    pass
```

---

## Error Handling

| Error | Detection | Response |
|-------|-----------|----------|
| Missing identifier | `not identifier or not identifier.strip()` | Return error: "Identifier required" |
| Invalid email format | Email regex validation fails | Return error: "Invalid email format" |
| Invalid phone format | Phone regex validation fails | Return error: "Invalid phone format" |
| Database connection error | Connection timeout or failure | Retry 3 times, then return error |
| Duplicate customer found | Multiple exact matches | Flag for manual review |
| Identifier conflict | Same identifier, different customer_id | Flag for manual resolution |

---

## Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Lookup time | <50ms | Database query latency |
| History retrieval | <100ms | Query + aggregation time |
| New customer creation | <200ms | Insert + return time |
| Accuracy | >99% | Correct customer matches |

---

## Testing Strategy

Use test cases from `assets/test-cases.json`:

```
Test Case 1: New email customer
Input: email="sarah@example.com", channel="email"
Expected: New customer_id created, empty history

Test Case 2: Existing email customer
Input: email="sarah@example.com", channel="email"
Expected: Existing customer_id returned, history loaded

Test Case 3: Cross-channel match (email → WhatsApp)
Input: phone="+14155551234", linked to sarah@example.com
Expected: Same customer_id, merged history

Test Case 4: New WhatsApp customer
Input: phone="+14155551234", channel="whatsapp"
Expected: New customer_id created, empty history

Test Case 5: Invalid email format
Input: email="invalid-email", channel="email"
Expected: Error returned

Test Case 6: Duplicate detection
Input: email="sarah@example.com" (exists twice)
Expected: Flag for manual review
```

---

## Implementation Checklist

Before deploying, verify:

- [ ] Database schema created (customers, customer_identifiers, conversation_history)
- [ ] Email validation implemented (RFC 5322)
- [ ] Phone validation implemented (E.164 format)
- [ ] Exact matching works for email and phone
- [ ] Fuzzy matching works for names
- [ ] Cross-channel linking implemented
- [ ] New customer creation works
- [ ] Conversation history retrieval works
- [ ] GDPR compliance (access, erasure, portability)
- [ ] Data retention policies enforced
- [ ] Error handling covers all edge cases
- [ ] Performance targets met (<50ms lookup)
- [ ] Test suite passes for all scenarios
- [ ] Integration tested with MCP server and OpenAI SDK

---

## Reference Files

| File | Purpose |
|------|---------|
| `references/identity-resolution-patterns.md` | Identity matching algorithms and best practices |
| `references/privacy-compliance.md` | GDPR, CCPA, and data protection requirements |
| `assets/test-cases.json` | Test cases for customer identification scenarios |
| `assets/database-schema.sql` | Complete database schema with indexes |

---

## Quick Start

When identifying customers:

1. **Extract identifiers** from message metadata (email, phone, name)
2. **Lookup customer** using primary identifier (exact match)
3. **Create new customer** if not found
4. **Retrieve history** from all channels (merged view)
5. **Link identifiers** for cross-channel recognition
6. **Return profile** with customer_id and history

**Critical**: Always validate identifier format before database lookup. Handle privacy requirements (GDPR) for all customer data operations.
