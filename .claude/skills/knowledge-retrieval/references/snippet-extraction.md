# Snippet Extraction Patterns

Best practices for extracting readable, contextual snippets from documentation.

## Goals

1. **Readability**: Snippets should be complete thoughts, not mid-sentence cuts
2. **Context**: Include enough surrounding text to understand the answer
3. **Conciseness**: Stay within character limits (500 chars default)
4. **Formatting**: Preserve code blocks, lists, and structure
5. **Relevance**: Focus on the most relevant portion of the match

---

## Extraction Strategies

### Strategy 1: Sentence Boundary Detection

Extract complete sentences around the match point.

```python
import re
from typing import str, Tuple

def extract_by_sentences(
    content: str,
    match_position: int,
    max_chars: int = 500
) -> str:
    """
    Extract snippet by complete sentences around match position.

    Algorithm:
    1. Find sentence containing match
    2. Expand to include previous/next sentences
    3. Stop when max_chars reached
    4. Ensure complete sentences
    """
    # Split into sentences (handle ., !, ?)
    sentences = re.split(r'(?<=[.!?])\s+', content)

    # Find sentence containing match
    char_count = 0
    match_sentence_idx = 0

    for i, sentence in enumerate(sentences):
        char_count += len(sentence)
        if char_count >= match_position:
            match_sentence_idx = i
            break

    # Expand around match sentence
    snippet_sentences = [sentences[match_sentence_idx]]
    snippet_len = len(snippet_sentences[0])

    # Add previous sentences
    i = match_sentence_idx - 1
    while i >= 0 and snippet_len < max_chars:
        snippet_sentences.insert(0, sentences[i])
        snippet_len += len(sentences[i])
        i -= 1

    # Add next sentences
    i = match_sentence_idx + 1
    while i < len(sentences) and snippet_len < max_chars:
        snippet_sentences.append(sentences[i])
        snippet_len += len(sentences[i])
        i += 1

    snippet = ' '.join(snippet_sentences)

    # Trim if still too long
    if len(snippet) > max_chars:
        snippet = snippet[:max_chars - 3] + "..."

    return snippet
```

### Strategy 2: Paragraph-Based Extraction

Extract the most relevant paragraph.

```python
def extract_by_paragraph(
    content: str,
    match_position: int,
    max_chars: int = 500
) -> str:
    """
    Extract the paragraph containing the match.

    Best for:
    - Documentation with clear paragraph structure
    - When full context of a section is needed
    """
    # Split by double newlines (paragraphs)
    paragraphs = content.split('\n\n')

    # Find paragraph containing match
    char_count = 0
    for para in paragraphs:
        char_count += len(para) + 2  # +2 for \n\n
        if char_count >= match_position:
            # Found the paragraph
            if len(para) <= max_chars:
                return para.strip()
            else:
                # Paragraph too long, fall back to sentence extraction
                return extract_by_sentences(para, 0, max_chars)

    return ""
```

### Strategy 3: Semantic Chunking

Extract based on semantic boundaries (headers, lists, code blocks).

```python
def extract_semantic_chunk(
    content: str,
    match_position: int,
    max_chars: int = 500
) -> str:
    """
    Extract based on semantic structure (headers, lists, code blocks).

    Preserves:
    - Markdown headers
    - Bullet/numbered lists
    - Code blocks
    - Tables
    """
    # Find the semantic block containing the match
    lines = content.split('\n')
    char_count = 0
    match_line_idx = 0

    for i, line in enumerate(lines):
        char_count += len(line) + 1
        if char_count >= match_position:
            match_line_idx = i
            break

    # Detect block type
    block_start = match_line_idx
    block_end = match_line_idx

    # Expand to include full semantic block
    # Check if in code block
    if '```' in lines[match_line_idx] or (match_line_idx > 0 and '```' in lines[match_line_idx - 1]):
        # Find code block boundaries
        while block_start > 0 and '```' not in lines[block_start]:
            block_start -= 1
        while block_end < len(lines) - 1 and '```' not in lines[block_end + 1]:
            block_end += 1
        block_end += 1  # Include closing ```

    # Check if in list
    elif re.match(r'^[\s]*[-*\d]+\.?\s', lines[match_line_idx]):
        # Expand to include full list
        while block_start > 0 and re.match(r'^[\s]*[-*\d]+\.?\s', lines[block_start - 1]):
            block_start -= 1
        while block_end < len(lines) - 1 and re.match(r'^[\s]*[-*\d]+\.?\s', lines[block_end + 1]):
            block_end += 1

    # Check if under a header
    else:
        # Find previous header
        for i in range(match_line_idx, -1, -1):
            if re.match(r'^#{1,6}\s', lines[i]):
                block_start = i
                break

        # Find next header or end
        for i in range(match_line_idx + 1, len(lines)):
            if re.match(r'^#{1,6}\s', lines[i]):
                block_end = i - 1
                break
        else:
            block_end = len(lines) - 1

    # Extract block
    snippet = '\n'.join(lines[block_start:block_end + 1])

    # Trim if too long
    if len(snippet) > max_chars:
        # Try to keep header if present
        if re.match(r'^#{1,6}\s', lines[block_start]):
            header = lines[block_start]
            remaining_chars = max_chars - len(header) - 4
            body = '\n'.join(lines[block_start + 1:block_end + 1])
            snippet = f"{header}\n{body[:remaining_chars]}..."
        else:
            snippet = snippet[:max_chars - 3] + "..."

    return snippet.strip()
```

---

## Formatting Preservation

### Preserve Code Blocks

```python
def preserve_code_blocks(snippet: str) -> str:
    """
    Ensure code blocks are complete and properly formatted.

    Rules:
    - If snippet starts mid-code-block, add opening ```
    - If snippet ends mid-code-block, add closing ```
    - Preserve language identifier
    """
    # Count opening and closing ```
    opening_count = snippet.count('```')

    # If odd number, we have incomplete code block
    if opening_count % 2 != 0:
        # Check if we start or end mid-block
        if snippet.startswith('```'):
            # Ends mid-block, add closing
            snippet += '\n```'
        else:
            # Starts mid-block, add opening
            snippet = '```\n' + snippet

    return snippet
```

### Preserve Lists

```python
def preserve_lists(snippet: str) -> str:
    """
    Ensure lists are readable even if truncated.

    Rules:
    - If list is cut off, add "..." as last item
    - Preserve indentation
    - Keep list markers consistent
    """
    lines = snippet.split('\n')

    # Check if last line is a list item
    if lines and re.match(r'^[\s]*[-*\d]+\.?\s', lines[-1]):
        # List might be truncated, add indicator
        indent = len(lines[-1]) - len(lines[-1].lstrip())
        snippet += f"\n{' ' * indent}- ..."

    return snippet
```

---

## Context Enhancement

### Add Section Headers

```python
def add_section_context(
    snippet: str,
    full_content: str,
    match_position: int
) -> str:
    """
    Prepend section header to snippet for context.

    Example:
    "## Creating Issues\nPress `c` anywhere → type title → Enter."
    """
    lines = full_content[:match_position].split('\n')

    # Find most recent header
    header = None
    for line in reversed(lines):
        if re.match(r'^#{1,6}\s', line):
            header = line.strip()
            break

    if header and header not in snippet:
        snippet = f"{header}\n\n{snippet}"

    return snippet
```

### Add Breadcrumbs

```python
def add_breadcrumbs(
    snippet: str,
    section_hierarchy: list
) -> str:
    """
    Add breadcrumb trail for nested sections.

    Example:
    "Features > Collaboration > Notifications\n\n[snippet content]"
    """
    if section_hierarchy:
        breadcrumb = ' > '.join(section_hierarchy)
        snippet = f"**{breadcrumb}**\n\n{snippet}"

    return snippet
```

---

## Quality Checks

### Readability Score

```python
def check_snippet_quality(snippet: str) -> dict:
    """
    Assess snippet quality.

    Checks:
    - Complete sentences
    - Proper formatting
    - Readable length
    - No mid-word cuts
    """
    issues = []

    # Check for mid-word cuts
    if snippet.endswith('...'):
        last_word = snippet[:-3].split()[-1] if snippet[:-3].split() else ""
        if not last_word.endswith(('.', '!', '?', '`')):
            issues.append("ends_mid_sentence")

    # Check for incomplete code blocks
    if snippet.count('```') % 2 != 0:
        issues.append("incomplete_code_block")

    # Check for very short snippets
    if len(snippet) < 50:
        issues.append("too_short")

    # Check for very long snippets
    if len(snippet) > 600:
        issues.append("too_long")

    return {
        "quality": "good" if not issues else "needs_improvement",
        "issues": issues,
        "length": len(snippet)
    }
```

---

## Complete Extraction Pipeline

```python
def extract_snippet(
    content: str,
    match_position: int,
    max_chars: int = 500,
    preserve_formatting: bool = True
) -> str:
    """
    Complete snippet extraction pipeline.

    Steps:
    1. Extract semantic chunk
    2. Preserve formatting (code, lists)
    3. Add section context
    4. Validate quality
    5. Return polished snippet
    """
    # Step 1: Extract semantic chunk
    snippet = extract_semantic_chunk(content, match_position, max_chars)

    if preserve_formatting:
        # Step 2: Preserve formatting
        snippet = preserve_code_blocks(snippet)
        snippet = preserve_lists(snippet)

        # Step 3: Add context
        snippet = add_section_context(snippet, content, match_position)

    # Step 4: Validate
    quality = check_snippet_quality(snippet)

    if quality["quality"] == "needs_improvement":
        # Try alternative extraction method
        snippet = extract_by_sentences(content, match_position, max_chars)

    # Step 5: Final cleanup
    snippet = snippet.strip()

    return snippet
```

---

## Examples

### Example 1: Simple Question

**Query**: "How to create recurring tasks?"

**Full Content** (lines 50-56):
```
### Creating Issues

**How do I create a new issue/task?**
Press `c` anywhere → type title → Enter.
To open details immediately: `c` then `e`.

**How do I create a sub-issue?**
Open parent issue → click "Add sub-issue" or press `Tab` while editing title.
```

**Extracted Snippet** (with context):
```
## Creating Issues

**How do I create a new issue/task?**
Press `c` anywhere → type title → Enter.
To open details immediately: `c` then `e`.
```

**Length**: 147 chars ✓

---

### Example 2: Code Block

**Query**: "formula field to sum sub-issue estimates"

**Full Content** (lines 112-116):
```
**Can I create calculated / formula fields?**
Yes. Examples:
- `sum(sub_issues.estimate_hours)`
- `if(status == "Done", 100, 0)`
- `estimate_hours * hourly_rate`
```

**Extracted Snippet**:
```
**Can I create calculated / formula fields?**
Yes. Examples:
- `sum(sub_issues.estimate_hours)`
- `if(status == "Done", 100, 0)`
- `estimate_hours * hourly_rate`
```

**Length**: 167 chars ✓

---

### Example 3: Integration Section

**Query**: "google calendar two-way sync"

**Full Content** (lines 100-101):
```
**Google Calendar / Outlook**
Two-way sync for issues with due dates (enable in integrations)
```

**Extracted Snippet** (with section header):
```
### Integrations

**Google Calendar / Outlook**
Two-way sync for issues with due dates (enable in integrations)
```

**Length**: 109 chars ✓

---

## Best Practices

1. **Always extract complete thoughts**
   - Don't cut mid-sentence
   - Include full code blocks
   - Complete list items

2. **Preserve structure**
   - Keep markdown formatting
   - Maintain indentation
   - Preserve code syntax

3. **Add context when needed**
   - Include section headers
   - Add breadcrumbs for nested content
   - Reference related sections

4. **Optimize for channel**
   - Email: Longer snippets OK (400-500 chars)
   - WhatsApp: Shorter snippets (200-300 chars)
   - Web: Medium length (300-400 chars)

5. **Validate quality**
   - Check readability
   - Ensure completeness
   - Test with real queries

6. **Handle edge cases**
   - Very short matches
   - Very long sections
   - Multiple matches in same section
   - Matches in tables or complex formatting
