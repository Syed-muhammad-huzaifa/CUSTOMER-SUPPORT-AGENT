# Channel Formatting Rules

Detailed formatting specifications for email, WhatsApp, and web form channels.

---

## Email (Gmail) Formatting

### Structure Template

```
[GREETING]

[BODY_PARAGRAPH_1]

[BODY_PARAGRAPH_2]

[BODY_PARAGRAPH_3] (if needed)

[CLOSING]
[SIGNATURE]
```

### Greeting Patterns

**With customer name:**
- "Hi [Name],"
- "Hello [Name],"
- "Dear [Name]," (very formal)

**Without customer name:**
- "Hi there,"
- "Hello,"

### Body Formatting

**Paragraphs:**
- Separate with blank lines
- 3-5 sentences per paragraph
- Start with topic sentence

**Lists:**
```
Bullet points:
- Item 1
- Item 2
- Item 3

Numbered steps:
1. First step
2. Second step
3. Third step
```

**Code blocks:**
```
Use triple backticks:
```
code here
```
```

**Links:**
- Full URLs with descriptive text
- Example: "Visit our documentation at https://docs.flowforge.com"

### Closing Patterns

**Standard:**
```
Best regards,
FlowForge Support Team
```

**Alternatives:**
```
Kind regards,
FlowForge Support Team

Sincerely,
FlowForge Support Team
```

### Length Guidelines

- Target: 300-500 words
- Minimum: 100 words
- Maximum: No strict limit, but prefer concise

---

## WhatsApp Formatting

### Structure Template

```
[BRIEF_GREETING]

[CONCISE_ANSWER]

[OPTIONAL_DETAIL]
```

### Greeting Patterns

**With customer name:**
- "Hey [Name]!"
- "Hi [Name]!"

**Without customer name:**
- "Hey!"
- "Hi!"

### Body Formatting

**Sentences:**
- Keep short (10-15 words max)
- Use casual contractions
- One idea per sentence

**Lists:**
```
Simple dashes:
- Item 1
- Item 2
- Item 3

Or arrows:
→ Step 1
→ Step 2
→ Step 3
```

**Code:**
- Avoid code blocks
- Simplify to plain text
- Or provide link to docs

**Links:**
- Direct URLs
- Or shortened text: "Check the docs for details"

### Closing Patterns

**No formal closing needed**

Optional friendly endings:
- "Let me know if you need more help!"
- "Feel free to ask if you have questions!"

### Length Guidelines

- Target: 160-300 characters per message
- If >300 chars: Split into multiple messages
- Message split indicators:
  - Message 1: "Here's how... (1/2)"
  - Message 2: "...and that's it! (2/2)"

### Message Splitting Rules

**When to split:**
- Original response >300 characters
- Natural break points (after complete thought)

**How to split:**
1. Find logical break point (end of sentence/paragraph)
2. Add indicator: "(1/2)", "(2/2)", etc.
3. Ensure each message is self-contained enough

**Example:**
```
Original (450 chars):
"To create recurring tasks in FlowForge, open the task creation dialog and click the Repeat button in the options menu. Then select your desired frequency such as daily, weekly, or monthly, and set the start date and optional end date. The task will automatically duplicate based on your schedule and you can modify or stop the recurrence at any time from the task settings."

Split version:
Message 1 (280 chars): "To create recurring tasks, open the task creation dialog and click the Repeat button. Then select your frequency (daily, weekly, or monthly) and set the dates. (1/2)"

Message 2 (180 chars): "The task will auto-duplicate on your schedule. You can modify or stop it anytime from task settings! (2/2)"
```

---

## Web Form Formatting

### Structure Template

```
[GREETING]

[DIRECT_ANSWER_PARAGRAPH]

[SUPPORTING_DETAILS_PARAGRAPH]

[CLOSING]
```

### Greeting Patterns

**With customer name:**
- "Hello [Name],"
- "Hi [Name],"

**Without customer name:**
- "Hello,"
- "Hi there,"

### Body Formatting

**Paragraphs:**
- 2-3 paragraphs typical
- 3-4 sentences per paragraph
- Clear and direct

**Lists:**
```
Numbered for steps:
1. First step
2. Second step
3. Third step

Bullets for options:
• Option A
• Option B
• Option C
```

**Code blocks:**
```
Use inline code or simple blocks:
`code snippet`

Or:
```
code block
```
```

**Links:**
- Descriptive text with URL
- Example: "See our guide at https://docs.flowforge.com/tasks"

### Closing Patterns

**Standard:**
- "Let us know if you need anything else!"
- "Feel free to reach out if you have questions!"
- "Happy to help if you need more information!"

### Length Guidelines

- Target: 200-300 words
- Minimum: 100 words
- Maximum: 400 words

---

## Tone Comparison Table

| Element | Email | WhatsApp | Web Form |
|---------|-------|----------|----------|
| Formality | High | Low | Medium |
| Contractions | Rare | Common | Occasional |
| Sentence length | Long (15-25 words) | Short (8-12 words) | Medium (12-18 words) |
| Vocabulary | Professional | Casual | Clear |
| Punctuation | Formal | Minimal | Standard |
| Emojis | Never | Sparingly | Never |

---

## Content Type Handling

### Technical Instructions

**Email:**
```
To configure the API:

1. Navigate to Settings > API
2. Click "Generate New Key"
3. Copy the key and store it securely
4. Add the key to your request headers:
   ```
   Authorization: Bearer YOUR_API_KEY
   ```
```

**WhatsApp:**
```
To configure the API:
→ Go to Settings > API
→ Click "Generate New Key"
→ Copy and save the key
→ Add it to your request headers

Need the exact format? Check our API docs!
```

**Web Form:**
```
To configure the API:

1. Navigate to Settings > API
2. Click "Generate New Key"
3. Copy the key and store it securely
4. Add the key to your request headers as: Authorization: Bearer YOUR_API_KEY

See our API documentation for complete examples.
```

### Explanations

**Email:**
- Full context and background
- Multiple paragraphs OK
- Include examples and edge cases

**WhatsApp:**
- Core concept only
- Skip background unless critical
- One example max

**Web Form:**
- Balanced explanation
- Key points with brief context
- One clear example

### Troubleshooting

**Email:**
- List all possible causes
- Detailed solutions for each
- Links to related docs

**WhatsApp:**
- Most common cause
- Quick fix
- "Still stuck? Let me know!"

**Web Form:**
- Top 2-3 causes
- Clear solutions
- Link to full troubleshooting guide

---

## Special Formatting Cases

### Multiple Questions in Response

**Email:**
```
Hi Sarah,

You asked about two features:

**Recurring Tasks:**
[Answer about recurring tasks]

**Task Dependencies:**
[Answer about dependencies]

Let me know if you need clarification on either!

Best regards,
FlowForge Support Team
```

**WhatsApp:**
```
Hey Sarah!

For recurring tasks: [brief answer]

For task dependencies: [brief answer]

Want more details on either?
```

**Web Form:**
```
Hello Sarah,

Here are answers to your questions:

1. Recurring Tasks: [concise answer]

2. Task Dependencies: [concise answer]

Let us know if you need more information!
```

### Error Messages

**Email:**
```
Hi [Name],

I apologize, but I wasn't able to find information about [topic] in our documentation.

This might be because:
- The feature is not yet available
- It's covered under a different name
- It requires a specific plan level

I've escalated your question to our support team, and they'll reach out within 24 hours with a detailed answer.

Best regards,
FlowForge Support Team
```

**WhatsApp:**
```
Hey [Name]!

I couldn't find info on that in our docs. I've sent your question to our support team - they'll get back to you soon!
```

**Web Form:**
```
Hello [Name],

I wasn't able to find information about [topic] in our documentation. I've escalated your question to our support team, who will reach out within 24 hours with a detailed answer.

Let us know if you have other questions in the meantime!
```
