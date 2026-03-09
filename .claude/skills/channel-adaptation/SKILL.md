---
name: channel-adaptation
description: Formats AI-generated responses appropriately for email, WhatsApp, or web form channels with channel-specific tone, length, and structure. This skill should be used before sending any response to ensure optimal readability and user experience for the target channel.
---

# Channel Adaptation Skill

Transform AI-generated responses into **channel-appropriate formats** with correct tone, length, structure, and formatting for email, WhatsApp, and web forms.

## What This Skill Does

- Formats responses for email (formal, detailed)
- Formats responses for WhatsApp (casual, concise)
- Formats responses for web forms (semi-formal, balanced)
- Adds appropriate greetings and closings
- Adjusts tone and length to match channel expectations
- Preserves core information while adapting presentation

## What This Skill Does NOT Do

- Generate response content (use Knowledge Retrieval Skill)
- Analyze sentiment (use Sentiment Analysis Skill)
- Make escalation decisions (use Escalation Decision Skill)
- Translate languages (assumes English input/output)
- Add information not in original response

---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing formatting logic, brand voice guidelines |
| **Conversation** | Customer name, channel type, company tone preferences |
| **Skill References** | Channel formatting rules from `references/` |
| **User Guidelines** | Project-specific style guides, signature templates |

Ensure all required context is gathered before implementing.
Only ask user for THEIR specific requirements (domain expertise is in this skill).

---

## Formatting Workflow

### Step 1: Validate Input

```
Input: response_text, target_channel, customer_name?, brand_voice?
  ↓
Validate response_text
  - Empty or None? → Return error message
  - Too short (<10 chars)? → Return error
  ↓
Validate target_channel
  - Must be: email, whatsapp, or web_form
  - Unknown channel? → Default to web_form
  ↓
Extract customer_name (if provided)
  - Use for personalized greeting
  - If missing, use generic greeting
```

### Step 2: Analyze Response Content

```
Response validated
  ↓
Analyze content characteristics
  - Word count (for length adjustments)
  - Contains code blocks? (special formatting needed)
  - Contains lists? (format appropriately)
  - Contains links? (format for channel)
  - Number of paragraphs (structure decisions)
  ↓
Determine if content needs splitting (WhatsApp only)
  - >300 characters? → Plan multi-message split
```

### Step 3: Apply Channel-Specific Formatting

```
Content analyzed
  ↓
Select formatting rules based on target_channel
  ↓
EMAIL:
  - Add formal greeting: "Hi [Name]," or "Hello [Name],"
  - Keep full content (up to 500 words)
  - Format lists as bullet points or numbered lists
  - Preserve paragraphs with blank lines
  - Add closing: "Best regards,\nFlowForge Support Team"
  ↓
WHATSAPP:
  - Add casual greeting: "Hey [Name]!" or "Hi!"
  - Condense to <300 chars (summarize if needed)
  - Use short sentences
  - Use casual contractions ("you're", "we'll")
  - Split into multiple messages if >300 chars
  - No formal signature
  ↓
WEB_FORM:
  - Add semi-formal greeting: "Hello [Name]," or "Hi [Name],"
  - Target 200-300 words
  - Format lists as bullet points
  - Keep paragraphs concise
  - Add closing: "Let us know if you need anything else!"
```

### Step 4: Apply Tone Adjustments

```
Channel formatting applied
  ↓
Adjust tone based on channel
  ↓
EMAIL (Professional):
  - Complete sentences
  - Proper grammar and punctuation
  - Formal vocabulary
  - Example: "I would be happy to assist you with this."
  ↓
WHATSAPP (Casual):
  - Contractions and informal language
  - Shorter sentences
  - Friendly tone
  - Example: "I'd be happy to help you with this!"
  ↓
WEB_FORM (Semi-formal):
  - Clear and direct
  - Friendly but professional
  - Balanced tone
  - Example: "I'll be happy to help you with this."
```

### Step 5: Handle Special Content

```
Tone adjusted
  ↓
Handle special content types
  ↓
Code blocks:
  - Email/Web: Preserve with ```code``` formatting
  - WhatsApp: Simplify or provide link to docs
  ↓
Lists:
  - Email/Web: Numbered or bulleted lists
  - WhatsApp: Simple line breaks with dashes
  ↓
Links:
  - Email/Web: Full URLs with descriptive text
  - WhatsApp: Shortened text, direct links
  ↓
Long content (>500 words):
  - Email: Keep full content
  - WhatsApp: Summarize key points, offer details
  - Web: Condense to 300 words, highlight key info
```

### Step 6: Return Formatted Response

```
All formatting applied
  ↓
Validate output
  - Length appropriate for channel?
  - Greeting and closing present?
  - Core information preserved?
  - Readable and well-structured?
  ↓
Return formatted response string
```

---

## Channel Specifications

### Email (Gmail)

**Style:** Formal, professional, detailed

**Structure:**
```
Hi [Name],

[Paragraph 1: Introduction/context]

[Paragraph 2: Main content]

[Paragraph 3: Additional details if needed]

Best regards,
FlowForge Support Team
```

**Length:** 300-500 words (no strict limit)

**Formatting:**
- Paragraphs separated by blank lines
- Bullet points for lists
- Numbered lists for steps
- Code blocks with triple backticks

**Example:**
```
Hi Sarah,

Thank you for reaching out about recurring tasks. I'd be happy to help you set this up.

To create a recurring task in FlowForge:
1. Open the task creation dialog
2. Click "Repeat" in the options menu
3. Select your desired frequency (daily, weekly, monthly)
4. Set the start date and end date (optional)

The task will automatically duplicate based on your schedule. You can modify or stop the recurrence at any time from the task settings.

Let me know if you need any clarification!

Best regards,
FlowForge Support Team
```

---

### WhatsApp

**Style:** Casual, conversational, concise

**Structure:**
```
Hey [Name]!

[Brief answer in 1-2 sentences]

[Optional: One more detail if needed]
```

**Length:** <300 characters per message (split if longer)

**Formatting:**
- Short sentences
- Minimal punctuation
- Casual contractions
- Emojis OK (use sparingly)
- No formal signature

**Example:**
```
Hey Sarah!

To create recurring tasks: open task creation → click "Repeat" → choose frequency (daily/weekly/monthly) → set dates.

The task will auto-duplicate on your schedule. You can change it anytime in task settings!
```

**Multi-message split (if >300 chars):**
```
Message 1: Hey Sarah! To create recurring tasks, open the task creation dialog and click "Repeat" in the options menu.

Message 2: Then select your frequency (daily, weekly, or monthly) and set the dates. The task will automatically duplicate based on your schedule!
```

---

### Web Form

**Style:** Semi-formal, clear, helpful

**Structure:**
```
Hello [Name],

[Paragraph 1: Direct answer]

[Paragraph 2: Additional context or steps]

Let us know if you need anything else!
```

**Length:** 200-300 words

**Formatting:**
- Clear paragraphs
- Bullet points for lists
- Concise but complete
- Friendly closing

**Example:**
```
Hello Sarah,

To create recurring tasks in FlowForge, follow these steps:

1. Open the task creation dialog
2. Click "Repeat" in the options menu
3. Select your desired frequency (daily, weekly, monthly)
4. Set the start date and optional end date

The task will automatically duplicate based on your schedule. You can modify or stop the recurrence anytime from the task settings.

Let us know if you need anything else!
```

---

## Content Preservation Rules

**CRITICAL: Never alter facts or add information**

✅ **Allowed:**
- Rephrase for tone (formal ↔ casual)
- Adjust sentence length
- Reorder for clarity
- Add greetings/closings
- Format lists differently

❌ **Not Allowed:**
- Add information not in original
- Remove critical details
- Change technical accuracy
- Invent examples or data
- Alter meaning

**Example:**

Original: "You can create recurring tasks by clicking the Repeat button and selecting a frequency."

✅ Email: "To create recurring tasks, click the Repeat button and select your desired frequency."
✅ WhatsApp: "Click Repeat → choose frequency to make tasks recurring!"
❌ Wrong: "You can create recurring tasks daily, weekly, or monthly by clicking Repeat." (added specific frequencies not in original)

---

## Integration Patterns

### As MCP Tool

```python
from mcp.server import Server

server = Server("customer-success-fte")

@server.tool("format_response")
async def format_response(
    response_text: str,
    target_channel: str,
    customer_name: str = None
) -> str:
    """Format response for target channel."""
    # Implementation follows formatting workflow above
    pass
```

### As OpenAI Agents SDK Function Tool

```python
from agents import function_tool
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"

class ChannelAdaptationInput(BaseModel):
    response_text: str = Field(description="Generated response to format")
    target_channel: Channel = Field(description="Destination channel")
    customer_name: Optional[str] = Field(None, description="Customer name for greeting")

@function_tool
async def format_response(input: ChannelAdaptationInput) -> str:
    """Format response appropriately for target channel."""
    # Implementation follows formatting workflow above
    pass
```

---

## Error Handling

| Error | Detection | Response |
|-------|-----------|----------|
| Empty response | `not response_text or not response_text.strip()` | Return "Error: No response content provided" |
| Unknown channel | Channel not in [email, whatsapp, web_form] | Default to web_form formatting |
| Response too long | Word count >500 for WhatsApp | Split into multiple messages with indicators |
| Invalid input type | response_text not string | Return error with type information |

---

## Testing Strategy

Use test cases from `assets/test-cases.json`:

```
Test Case 1: Email formatting
Input: "You can create tasks by clicking the + button."
Channel: email
Expected: Formal greeting + full content + signature

Test Case 2: WhatsApp condensing
Input: Long response (>300 chars)
Channel: whatsapp
Expected: Condensed version <300 chars OR split messages

Test Case 3: Web form balance
Input: Technical explanation
Channel: web_form
Expected: Clear, concise, 200-300 words

Test Case 4: Content preservation
Input: "API rate limit is 100 requests per minute."
All channels: Must preserve "100 requests per minute" exactly
```

---

## Implementation Checklist

Before deploying, verify:

- [ ] All three channels implemented (email, whatsapp, web_form)
- [ ] Greetings appropriate for each channel
- [ ] Closings/signatures correct
- [ ] Length constraints enforced
- [ ] Tone adjustments applied correctly
- [ ] Content preservation verified (no hallucination)
- [ ] Special content handled (code, lists, links)
- [ ] WhatsApp message splitting works
- [ ] Error handling covers all edge cases
- [ ] Test suite passes for all channels
- [ ] Integration tested with MCP server and OpenAI SDK

---

## Reference Files

| File | Purpose |
|------|---------|
| `references/channel-formatting-rules.md` | Detailed formatting specifications per channel |
| `references/tone-guidelines.md` | Tone adjustment patterns and examples |
| `assets/test-cases.json` | Test cases for all three channels |
| `assets/response-templates.md` | Example formatted responses |

---

## Quick Start

When formatting responses:

1. **Validate inputs** (response text, channel, customer name)
2. **Analyze content** (length, special elements, structure)
3. **Apply channel rules** from `references/channel-formatting-rules.md`
4. **Adjust tone** using patterns from `references/tone-guidelines.md`
5. **Preserve facts** - never add or remove information
6. **Return formatted response** ready to send

**Critical**: Content preservation is paramount. Format changes presentation, not facts.
