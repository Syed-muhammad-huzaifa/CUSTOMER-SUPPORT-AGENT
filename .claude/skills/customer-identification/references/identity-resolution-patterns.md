# Identity Resolution Patterns

Best practices and algorithms for matching customer identities across multiple channels.

---

## Core Principles

### 1. Deterministic Matching First

Always attempt exact matches before fuzzy matching:

```
Priority Order:
1. Exact identifier match (email, phone)
2. Normalized identifier match (phone formatting)
3. Fuzzy name matching (similarity algorithms)
4. Manual review (conflicts, duplicates)
```

### 2. Confidence Scoring

Assign confidence scores to matches:

| Match Type | Confidence | Action |
|------------|------------|--------|
| Exact email match | 1.0 | Auto-link |
| Exact phone match | 1.0 | Auto-link |
| Normalized phone match | 0.95 | Auto-link |
| Fuzzy name match (>0.9) | 0.85 | Suggest, require confirmation |
| Fuzzy name match (0.7-0.9) | 0.60 | Flag for review |
| Fuzzy name match (<0.7) | <0.50 | Treat as new customer |

### 3. Progressive Linking

Build customer profiles incrementally:

```
First Contact (Email):
  customer_id: abc-123
  identifiers: [sarah@example.com]

Second Contact (WhatsApp):
  Provide email in conversation
  → Link phone to abc-123
  identifiers: [sarah@example.com, +14155551234]

Third Contact (Web Form):
  Use same email
  → Recognize immediately
  identifiers: [sarah@example.com, +14155551234]
```

---

## Email Matching Algorithms

### Exact Match (Primary)

```python
def exact_email_match(email: str) -> Optional[str]:
    """
    Exact case-insensitive email match.

    Returns customer_id if found, None otherwise.
    """
    normalized_email = email.lower().strip()

    query = """
        SELECT customer_id
        FROM customers
        WHERE LOWER(primary_email) = %s
    """

    result = db.execute(query, (normalized_email,))
    return result.customer_id if result else None
```

### Domain Matching (Secondary)

```python
def domain_match(email: str) -> List[str]:
    """
    Find customers with same email domain.

    Use case: Corporate accounts, team members.
    """
    domain = email.split('@')[1].lower()

    query = """
        SELECT customer_id, primary_email
        FROM customers
        WHERE LOWER(primary_email) LIKE %s
    """

    results = db.execute(query, (f'%@{domain}',))
    return results
```

### Typo Detection (Tertiary)

```python
def detect_email_typo(email: str) -> Optional[str]:
    """
    Detect common email typos using Levenshtein distance.

    Common typos:
    - gmail.com → gmial.com, gmai.com
    - yahoo.com → yaho.com, yahooo.com
    - example.com → exmaple.com, exampl.com
    """
    from Levenshtein import distance

    domain = email.split('@')[1].lower()

    # Get all unique domains from database
    query = "SELECT DISTINCT LOWER(SPLIT_PART(primary_email, '@', 2)) as domain FROM customers"
    existing_domains = db.execute(query)

    # Find closest match
    closest_match = None
    min_distance = float('inf')

    for existing_domain in existing_domains:
        dist = distance(domain, existing_domain)
        if dist < min_distance and dist <= 2:  # Max 2 character difference
            min_distance = dist
            closest_match = existing_domain

    if closest_match:
        suggested_email = email.split('@')[0] + '@' + closest_match
        return suggested_email

    return None
```

---

## Phone Matching Algorithms

### E.164 Normalization

```python
import phonenumbers

def normalize_phone(phone: str) -> Optional[str]:
    """
    Normalize phone number to E.164 format.

    Input formats:
    - "+1 (415) 555-1234"
    - "415-555-1234"
    - "(415) 555-1234"
    - "+14155551234"

    Output: "+14155551234"
    """
    try:
        parsed = phonenumbers.parse(phone, "US")  # Default to US
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        pass

    return None
```

### Exact Match (Primary)

```python
def exact_phone_match(phone: str) -> Optional[str]:
    """
    Exact phone match after normalization.
    """
    normalized_phone = normalize_phone(phone)

    if not normalized_phone:
        return None

    query = """
        SELECT customer_id
        FROM customers
        WHERE primary_phone = %s
    """

    result = db.execute(query, (normalized_phone,))
    return result.customer_id if result else None
```

---

## Name Matching Algorithms

### Exact Match (Primary)

```python
def exact_name_match(name: str) -> Optional[str]:
    """
    Exact case-insensitive name match.
    """
    normalized_name = name.strip().lower()

    query = """
        SELECT customer_id
        FROM customers
        WHERE LOWER(name) = %s
    """

    result = db.execute(query, (normalized_name,))
    return result.customer_id if result else None
```

### Fuzzy Match (Secondary)

```python
from fuzzywuzzy import fuzz

def fuzzy_name_match(name: str, threshold: float = 0.8) -> List[tuple]:
    """
    Fuzzy name matching using string similarity.

    Returns list of (customer_id, similarity_score) tuples.
    """
    normalized_name = name.strip().lower()

    # Get all customer names
    query = "SELECT customer_id, name FROM customers WHERE name IS NOT NULL"
    customers = db.execute(query)

    matches = []
    for customer in customers:
        similarity = fuzz.ratio(normalized_name, customer.name.lower()) / 100.0
        if similarity >= threshold:
            matches.append((customer.customer_id, similarity))

    # Sort by similarity descending
    matches.sort(key=lambda x: x[1], reverse=True)
    return matches
```

### Name Variations

```python
def generate_name_variations(name: str) -> List[str]:
    """
    Generate common name variations.

    Examples:
    - "Sarah Johnson" → ["Sarah Johnson", "S. Johnson", "S Johnson"]
    - "John Smith Jr." → ["John Smith Jr.", "John Smith", "J. Smith"]
    """
    variations = [name]

    parts = name.split()
    if len(parts) >= 2:
        # First initial + last name
        variations.append(f"{parts[0][0]}. {parts[-1]}")
        variations.append(f"{parts[0][0]} {parts[-1]}")

        # Remove suffixes (Jr., Sr., III)
        suffixes = ['jr.', 'sr.', 'ii', 'iii', 'iv']
        if parts[-1].lower() in suffixes:
            variations.append(' '.join(parts[:-1]))

    return variations
```

---

## Cross-Channel Linking

### Linking Strategy

```python
async def link_identifier(
    customer_id: str,
    identifier_type: str,
    identifier_value: str,
    verified: bool = False
) -> bool:
    """
    Link new identifier to existing customer.

    Returns True if linked successfully, False if conflict detected.
    """
    # Check if identifier already linked to different customer
    query = """
        SELECT customer_id
        FROM customer_identifiers
        WHERE identifier_value = %s AND identifier_type = %s
    """

    existing = db.execute(query, (identifier_value, identifier_type))

    if existing and existing.customer_id != customer_id:
        # Conflict: identifier already linked to different customer
        return False

    # Link identifier
    insert_query = """
        INSERT INTO customer_identifiers (customer_id, identifier_type, identifier_value, verified)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (customer_id, identifier_value) DO NOTHING
    """

    db.execute(insert_query, (customer_id, identifier_type, identifier_value, verified))
    return True
```

### Conflict Resolution

```python
def resolve_identifier_conflict(
    identifier_value: str,
    customer_id_1: str,
    customer_id_2: str
) -> str:
    """
    Resolve conflict when same identifier linked to multiple customers.

    Resolution strategies:
    1. Most recent activity wins
    2. Most conversation history wins
    3. Manual review required
    """
    # Get customer activity
    query = """
        SELECT customer_id, last_seen, total_messages
        FROM customers
        WHERE customer_id IN (%s, %s)
    """

    customers = db.execute(query, (customer_id_1, customer_id_2))

    # Strategy 1: Most recent activity
    most_recent = max(customers, key=lambda c: c.last_seen)

    # Strategy 2: Most conversation history
    most_active = max(customers, key=lambda c: c.total_messages)

    if most_recent.customer_id == most_active.customer_id:
        # Clear winner
        return most_recent.customer_id
    else:
        # Ambiguous - flag for manual review
        flag_for_manual_review(identifier_value, customer_id_1, customer_id_2)
        return None
```

---

## Deduplication

### Duplicate Detection

```python
def detect_duplicates() -> List[tuple]:
    """
    Detect potential duplicate customer records.

    Criteria:
    - Same email
    - Same phone
    - Very similar name + same domain
    """
    duplicates = []

    # Same email
    query = """
        SELECT primary_email, array_agg(customer_id) as customer_ids
        FROM customers
        WHERE primary_email IS NOT NULL
        GROUP BY primary_email
        HAVING COUNT(*) > 1
    """
    email_dupes = db.execute(query)
    duplicates.extend(email_dupes)

    # Same phone
    query = """
        SELECT primary_phone, array_agg(customer_id) as customer_ids
        FROM customers
        WHERE primary_phone IS NOT NULL
        GROUP BY primary_phone
        HAVING COUNT(*) > 1
    """
    phone_dupes = db.execute(query)
    duplicates.extend(phone_dupes)

    return duplicates
```

### Merge Customers

```python
async def merge_customers(primary_id: str, duplicate_id: str) -> bool:
    """
    Merge duplicate customer records.

    Process:
    1. Move all identifiers to primary
    2. Move all conversation history to primary
    3. Update metadata (total_messages, last_seen)
    4. Delete duplicate record
    """
    # Move identifiers
    query = """
        UPDATE customer_identifiers
        SET customer_id = %s
        WHERE customer_id = %s
    """
    db.execute(query, (primary_id, duplicate_id))

    # Move conversation history
    query = """
        UPDATE conversation_history
        SET customer_id = %s
        WHERE customer_id = %s
    """
    db.execute(query, (primary_id, duplicate_id))

    # Update metadata
    query = """
        UPDATE customers
        SET total_messages = (
            SELECT COUNT(*) FROM conversation_history WHERE customer_id = %s
        ),
        last_seen = (
            SELECT MAX(created_at) FROM conversation_history WHERE customer_id = %s
        )
        WHERE customer_id = %s
    """
    db.execute(query, (primary_id, primary_id, primary_id))

    # Delete duplicate
    query = "DELETE FROM customers WHERE customer_id = %s"
    db.execute(query, (duplicate_id,))

    return True
```

---

## Performance Optimization

### Indexing Strategy

```sql
-- Primary lookups (most common)
CREATE INDEX idx_customers_email ON customers(primary_email);
CREATE INDEX idx_customers_phone ON customers(primary_phone);

-- Secondary lookups
CREATE INDEX idx_customers_name ON customers(name);
CREATE INDEX idx_identifiers_value ON customer_identifiers(identifier_value);

-- Cross-channel queries
CREATE INDEX idx_identifiers_customer ON customer_identifiers(customer_id);
CREATE INDEX idx_history_customer ON conversation_history(customer_id);

-- Time-based queries
CREATE INDEX idx_customers_last_seen ON customers(last_seen DESC);
CREATE INDEX idx_history_created ON conversation_history(created_at DESC);
```

### Caching Strategy

```python
from functools import lru_cache
import redis

# In-memory cache for frequent lookups
@lru_cache(maxsize=1000)
def cached_email_lookup(email: str) -> Optional[str]:
    """Cache email lookups in memory."""
    return exact_email_match(email)

# Redis cache for distributed systems
redis_client = redis.Redis(host='localhost', port=6379, db=0)

def cached_customer_profile(customer_id: str) -> dict:
    """Cache customer profiles in Redis."""
    cache_key = f"customer:{customer_id}"

    # Check cache
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    # Fetch from database
    profile = fetch_customer_profile(customer_id)

    # Store in cache (TTL: 5 minutes)
    redis_client.setex(cache_key, 300, json.dumps(profile))

    return profile
```

---

## Best Practices

### 1. Always Normalize Before Matching

```python
# Bad
if email == customer.email:
    return customer

# Good
if email.lower().strip() == customer.email.lower().strip():
    return customer
```

### 2. Use Confidence Scores

```python
# Bad
if fuzzy_match(name1, name2) > 0.5:
    merge_customers()

# Good
confidence = fuzzy_match(name1, name2)
if confidence > 0.95:
    auto_merge()
elif confidence > 0.8:
    suggest_merge()
else:
    treat_as_different()
```

### 3. Log All Linking Decisions

```python
def link_identifier_with_audit(customer_id, identifier, confidence):
    """Log all linking decisions for audit trail."""
    link_identifier(customer_id, identifier)

    audit_log.info({
        'action': 'link_identifier',
        'customer_id': customer_id,
        'identifier': identifier,
        'confidence': confidence,
        'timestamp': datetime.now()
    })
```

### 4. Handle Edge Cases

```python
# Empty identifiers
if not email or not email.strip():
    raise ValueError("Email cannot be empty")

# Invalid formats
if not is_valid_email(email):
    raise ValueError("Invalid email format")

# Null values
if customer.name is None:
    customer.name = "Unknown"
```

---

## Common Pitfalls

### 1. Case Sensitivity

```python
# Wrong: Case-sensitive comparison
if email == "Sarah@Example.com":  # Misses "sarah@example.com"

# Right: Case-insensitive comparison
if email.lower() == "sarah@example.com":
```

### 2. Whitespace Handling

```python
# Wrong: Doesn't trim whitespace
if phone == "+1 415 555 1234":  # Misses "+14155551234"

# Right: Normalize and trim
if normalize_phone(phone) == "+14155551234":
```

### 3. Over-Aggressive Fuzzy Matching

```python
# Wrong: Too low threshold
if fuzzy_match(name1, name2) > 0.5:  # Too many false positives

# Right: Conservative threshold
if fuzzy_match(name1, name2) > 0.9:  # High confidence only
```

### 4. Not Handling Conflicts

```python
# Wrong: Silently overwrite
link_identifier(customer_id, email)

# Right: Check for conflicts
if identifier_exists(email):
    resolve_conflict(customer_id, email)
else:
    link_identifier(customer_id, email)
```
