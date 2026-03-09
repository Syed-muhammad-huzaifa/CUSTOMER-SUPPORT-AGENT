# Privacy and Compliance

GDPR, CCPA, and data protection requirements for customer identification systems.

---

## Legal Framework

### GDPR (General Data Protection Regulation)

**Scope:** EU residents, regardless of where business is located

**Key Principles:**
1. Lawfulness, fairness, transparency
2. Purpose limitation
3. Data minimization
4. Accuracy
5. Storage limitation
6. Integrity and confidentiality
7. Accountability

### CCPA (California Consumer Privacy Act)

**Scope:** California residents

**Key Rights:**
1. Right to know what data is collected
2. Right to delete personal information
3. Right to opt-out of data sales
4. Right to non-discrimination

---

## Data Classification

### Personal Identifiable Information (PII)

| Data Type | Classification | Retention | Encryption |
|-----------|----------------|-----------|------------|
| Email address | PII | 90 days after last contact | At rest + in transit |
| Phone number | PII | 90 days after last contact | At rest + in transit |
| Full name | PII | 90 days after last contact | At rest + in transit |
| Customer ID (UUID) | Non-PII | Indefinite | Not required |
| Message content | PII | 90 days | At rest + in transit |
| Sentiment scores | Non-PII | 90 days | Not required |

### Sensitive Personal Information

**Do NOT collect without explicit consent:**
- Government IDs (SSN, passport, driver's license)
- Financial information (credit cards, bank accounts)
- Health information
- Biometric data
- Precise geolocation

---

## GDPR Compliance

### Article 6: Lawful Basis for Processing

**Legitimate Interest:**
```
Purpose: Provide customer support across multiple channels
Necessity: Customer identification required to retrieve history and context
Balancing Test: Customer benefit (better support) outweighs privacy impact
```

**Consent (Alternative):**
```
Explicit consent required for:
- Storing conversation history beyond 90 days
- Linking identifiers across channels
- Sharing data with third parties
```

### Article 15: Right to Access

**Implementation:**
```python
async def export_customer_data(customer_id: str) -> dict:
    """
    Export all customer data in machine-readable format.

    Returns JSON with:
    - Personal identifiers
    - Conversation history
    - Sentiment scores
    - Escalation events
    - Metadata (created_at, last_seen)
    """
    customer = await db.fetch_one(
        "SELECT * FROM customers WHERE customer_id = %s",
        (customer_id,)
    )

    identifiers = await db.fetch_all(
        "SELECT * FROM customer_identifiers WHERE customer_id = %s",
        (customer_id,)
    )

    history = await db.fetch_all(
        "SELECT * FROM conversation_history WHERE customer_id = %s",
        (customer_id,)
    )

    return {
        "customer_id": customer.customer_id,
        "personal_data": {
            "email": customer.primary_email,
            "phone": customer.primary_phone,
            "name": customer.name
        },
        "identifiers": [
            {
                "type": i.identifier_type,
                "value": i.identifier_value,
                "added_at": i.added_at.isoformat()
            }
            for i in identifiers
        ],
        "conversation_history": [
            {
                "channel": h.channel,
                "message": h.message_text,
                "timestamp": h.created_at.isoformat(),
                "sentiment_score": h.sentiment_score
            }
            for h in history
        ],
        "metadata": {
            "created_at": customer.created_at.isoformat(),
            "last_seen": customer.last_seen.isoformat(),
            "total_messages": customer.total_messages
        }
    }
```

### Article 17: Right to Erasure ("Right to be Forgotten")

**Implementation:**
```python
async def delete_customer_data(customer_id: str, reason: str) -> bool:
    """
    Permanently delete all customer data.

    Process:
    1. Delete conversation history
    2. Delete linked identifiers
    3. Delete customer record
    4. Log deletion for audit trail
    """
    # Log deletion request
    await audit_log.info({
        "action": "data_deletion",
        "customer_id": customer_id,
        "reason": reason,
        "timestamp": datetime.now()
    })

    # Delete conversation history
    await db.execute(
        "DELETE FROM conversation_history WHERE customer_id = %s",
        (customer_id,)
    )

    # Delete identifiers
    await db.execute(
        "DELETE FROM customer_identifiers WHERE customer_id = %s",
        (customer_id,)
    )

    # Delete customer record
    await db.execute(
        "DELETE FROM customers WHERE customer_id = %s",
        (customer_id,)
    )

    return True
```

**Exceptions (when deletion can be refused):**
- Legal obligation to retain data
- Fraud prevention
- Ongoing dispute resolution
- Contractual obligations

### Article 20: Right to Data Portability

**Implementation:**
```python
async def export_portable_data(customer_id: str) -> bytes:
    """
    Export customer data in portable format (JSON).

    Must be:
    - Structured
    - Commonly used
    - Machine-readable
    """
    data = await export_customer_data(customer_id)

    # Export as JSON
    json_data = json.dumps(data, indent=2)

    return json_data.encode('utf-8')
```

### Article 25: Data Protection by Design

**Principles:**
1. **Data Minimization:** Only collect necessary identifiers
2. **Purpose Limitation:** Use data only for customer support
3. **Storage Limitation:** Delete after 90 days
4. **Pseudonymization:** Use UUIDs instead of direct identifiers
5. **Encryption:** Encrypt PII at rest and in transit

**Implementation:**
```python
# Bad: Store unnecessary data
customer = {
    "email": "sarah@example.com",
    "phone": "+14155551234",
    "ip_address": "192.168.1.1",  # Not necessary
    "user_agent": "Mozilla/5.0...",  # Not necessary
    "location": "San Francisco, CA"  # Not necessary
}

# Good: Store only necessary data
customer = {
    "customer_id": "abc-123",  # Pseudonymized
    "primary_email": encrypt("sarah@example.com"),  # Encrypted
    "primary_phone": encrypt("+14155551234")  # Encrypted
}
```

---

## CCPA Compliance

### Right to Know

**Implementation:** Same as GDPR Article 15 (Right to Access)

### Right to Delete

**Implementation:** Same as GDPR Article 17 (Right to Erasure)

### Right to Opt-Out

**Implementation:**
```python
async def opt_out_data_sharing(customer_id: str) -> bool:
    """
    Opt customer out of data sharing.

    Note: We don't share data with third parties,
    so this is primarily for compliance documentation.
    """
    await db.execute(
        "UPDATE customers SET opt_out_sharing = TRUE WHERE customer_id = %s",
        (customer_id,)
    )

    return True
```

### Do Not Sell My Personal Information

**Implementation:**
```
We do not sell customer data.
This is documented in our privacy policy.
No implementation required beyond policy statement.
```

---

## Data Retention Policies

### Retention Periods

| Data Type | Retention Period | Reason |
|-----------|------------------|--------|
| Conversation history | 90 days | Support quality, context |
| Customer profile | Until deletion request | Ongoing relationship |
| Audit logs | 7 years | Legal compliance |
| Anonymized analytics | Indefinite | Product improvement |

### Automated Deletion

```python
async def cleanup_expired_data():
    """
    Automatically delete data past retention period.

    Run daily via cron job.
    """
    cutoff_date = datetime.now() - timedelta(days=90)

    # Delete old conversation history
    deleted_count = await db.execute(
        "DELETE FROM conversation_history WHERE created_at < %s",
        (cutoff_date,)
    )

    # Log cleanup
    await audit_log.info({
        "action": "automated_cleanup",
        "deleted_messages": deleted_count,
        "cutoff_date": cutoff_date.isoformat()
    })

    return deleted_count
```

### Anonymization

```python
async def anonymize_customer(customer_id: str):
    """
    Anonymize customer data while preserving analytics.

    Use when:
    - Customer requests deletion but we need analytics
    - Retention period expired but analytics valuable
    """
    # Replace PII with anonymized values
    await db.execute("""
        UPDATE customers
        SET
            primary_email = 'anonymized_' || customer_id || '@example.com',
            primary_phone = NULL,
            name = 'Anonymized User'
        WHERE customer_id = %s
    """, (customer_id,))

    # Anonymize conversation content
    await db.execute("""
        UPDATE conversation_history
        SET message_text = '[ANONYMIZED]'
        WHERE customer_id = %s
    """, (customer_id,))
```

---

## Encryption

### At Rest

**Database Encryption:**
```sql
-- Enable transparent data encryption (TDE)
ALTER DATABASE customer_db SET ENCRYPTION ON;

-- Encrypt specific columns
CREATE TABLE customers (
    customer_id UUID PRIMARY KEY,
    primary_email TEXT ENCRYPTED,
    primary_phone TEXT ENCRYPTED,
    name TEXT ENCRYPTED
);
```

**Application-Level Encryption:**
```python
from cryptography.fernet import Fernet

# Generate encryption key (store in environment variable)
encryption_key = Fernet.generate_key()
cipher = Fernet(encryption_key)

def encrypt_pii(value: str) -> str:
    """Encrypt PII before storing in database."""
    return cipher.encrypt(value.encode()).decode()

def decrypt_pii(encrypted_value: str) -> str:
    """Decrypt PII when retrieving from database."""
    return cipher.decrypt(encrypted_value.encode()).decode()
```

### In Transit

**TLS/SSL:**
```python
# Database connection with SSL
DATABASE_URL = "postgresql://user:pass@host:5432/db?sslmode=require"

# API endpoints with HTTPS only
app.config['FORCE_HTTPS'] = True
```

---

## Consent Management

### Consent Types

| Consent Type | Required For | Opt-in/Opt-out |
|--------------|--------------|----------------|
| Service provision | Basic customer support | Implied (legitimate interest) |
| Cross-channel linking | Unified customer view | Opt-in |
| Extended retention | History >90 days | Opt-in |
| Marketing communications | Promotional emails | Opt-in |
| Analytics | Anonymized usage data | Opt-out |

### Consent Storage

```sql
CREATE TABLE customer_consents (
    id SERIAL PRIMARY KEY,
    customer_id UUID REFERENCES customers(customer_id),
    consent_type TEXT NOT NULL,
    granted BOOLEAN NOT NULL,
    granted_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    ip_address TEXT,
    user_agent TEXT
);
```

### Consent Verification

```python
async def check_consent(customer_id: str, consent_type: str) -> bool:
    """
    Check if customer has granted specific consent.

    Returns True if consent granted and not expired.
    """
    consent = await db.fetch_one("""
        SELECT granted, expires_at
        FROM customer_consents
        WHERE customer_id = %s AND consent_type = %s
        ORDER BY granted_at DESC
        LIMIT 1
    """, (customer_id, consent_type))

    if not consent or not consent.granted:
        return False

    if consent.expires_at and consent.expires_at < datetime.now():
        return False

    return True
```

---

## Audit Logging

### What to Log

| Event | Log Level | Retention |
|-------|-----------|-----------|
| Customer data access | INFO | 7 years |
| Customer data modification | INFO | 7 years |
| Customer data deletion | WARNING | 7 years |
| Failed access attempts | WARNING | 7 years |
| Consent changes | INFO | 7 years |
| Data exports | INFO | 7 years |

### Audit Log Implementation

```python
import logging
import json

audit_logger = logging.getLogger('audit')

async def log_data_access(
    customer_id: str,
    accessed_by: str,
    purpose: str,
    data_accessed: list
):
    """Log customer data access for audit trail."""
    audit_logger.info(json.dumps({
        "event": "data_access",
        "customer_id": customer_id,
        "accessed_by": accessed_by,
        "purpose": purpose,
        "data_accessed": data_accessed,
        "timestamp": datetime.now().isoformat(),
        "ip_address": request.remote_addr
    }))
```

---

## Privacy Policy Requirements

### Required Disclosures

**What data we collect:**
- Email addresses
- Phone numbers
- Names
- Conversation history
- Sentiment scores

**Why we collect it:**
- Provide customer support
- Maintain conversation context
- Improve support quality

**How long we keep it:**
- Conversation history: 90 days
- Customer profiles: Until deletion request

**Who we share it with:**
- We do not share customer data with third parties

**Your rights:**
- Access your data
- Delete your data
- Export your data
- Opt-out of data sharing

**How to exercise rights:**
- Email: privacy@flowforge.com
- Response time: 30 days

---

## Breach Notification

### GDPR Requirements

**Timeline:**
- Discover breach → 72 hours → Notify supervisory authority
- High risk to individuals → Notify affected customers

**What to include:**
- Nature of breach
- Data affected
- Likely consequences
- Measures taken
- Contact information

### Implementation

```python
async def handle_data_breach(
    breach_type: str,
    affected_customers: list,
    severity: str
):
    """
    Handle data breach notification.

    Process:
    1. Log breach details
    2. Assess severity
    3. Notify supervisory authority (if required)
    4. Notify affected customers (if high risk)
    """
    # Log breach
    await audit_log.critical({
        "event": "data_breach",
        "breach_type": breach_type,
        "affected_count": len(affected_customers),
        "severity": severity,
        "timestamp": datetime.now()
    })

    # Notify supervisory authority (if GDPR applies)
    if severity in ["high", "critical"]:
        await notify_supervisory_authority(breach_type, affected_customers)

    # Notify affected customers
    for customer_id in affected_customers:
        await notify_customer_of_breach(customer_id, breach_type)
```

---

## Best Practices

### 1. Privacy by Default

```python
# Bad: Opt-out model
customer.marketing_emails = True  # Default to sending

# Good: Opt-in model
customer.marketing_emails = False  # Default to not sending
```

### 2. Minimize Data Collection

```python
# Bad: Collect everything
customer = {
    "email": email,
    "phone": phone,
    "address": address,  # Not needed
    "birthday": birthday,  # Not needed
    "ip_address": ip  # Not needed
}

# Good: Collect only what's necessary
customer = {
    "email": email,
    "phone": phone
}
```

### 3. Regular Audits

```python
async def privacy_audit():
    """
    Regular privacy compliance audit.

    Check:
    - Data retention compliance
    - Encryption status
    - Consent validity
    - Access logs
    """
    # Check for expired data
    expired_data = await find_expired_data()

    # Check encryption
    unencrypted_pii = await find_unencrypted_pii()

    # Check consent
    expired_consents = await find_expired_consents()

    return {
        "expired_data": len(expired_data),
        "unencrypted_pii": len(unencrypted_pii),
        "expired_consents": len(expired_consents)
    }
```

### 4. Document Everything

- Privacy policy (public)
- Data processing agreements (internal)
- Consent records (database)
- Audit logs (secure storage)
- Breach response plan (internal)
