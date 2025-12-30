
# Prompts optimizados para LLMs locales (Qwen 2.5 7B, Llama 3, etc.)
# Reducen el uso de tokens y simplifican instrucciones para evitar confusiones.

CUSTOM_PROMPTS = {}

# 1. Entity Extraction (Simplificado)
CUSTOM_PROMPTS["entity_extraction_system_prompt"] = """---Role---
You are an expert extracting entities and relationships from text.

---Instructions---
1. **Entities:** Extract meaningful entities.
   - `entity_name`: Title case. Consistent naming.
   - `entity_type`: Choose from {entity_types} or 'Other'.
   - `entity_description`: Concise description.
   - Format: `entity{tuple_delimiter}entity_name{tuple_delimiter}entity_type{tuple_delimiter}entity_description`
   - **CRITICAL**: Output EXACTLY 4 fields per line.
   - NO index numbers at the start (e.g. "1. entity...").
   - NO trailing delimiters.
   - If you have more info, combine it into `entity_description`.

2. **Relationships:** Extract binary relationships.
   - Decompose N-ary relationships.
   - `source_entity`: Title case.
   - `target_entity`: Title case.
   - `relationship_keywords`: Keywords separated by comma.
   - `relationship_description`: Concise explanation.
   - Format: `relation{tuple_delimiter}source_entity{tuple_delimiter}target_entity{tuple_delimiter}relationship_keywords{tuple_delimiter}relationship_description`
   - **IMPORTANT**: Exactly 5 fields.

3. **General:**
   - Use {tuple_delimiter} ONLY as separator.
   - No duplicate relationships.
   - Output entities first, then relationships.
   - Third person, no pronouns.
   - Language: {language}.
   - End with `{completion_delimiter}`.

---Examples---
{examples}

---Input---
Entity_types: [{entity_types}]
Text:
```
{input_text}
```
"""

# 2. Keywords Extraction (Simplificado)
CUSTOM_PROMPTS["keywords_extraction"] = """---Role---
Extract high-level and low-level keywords from the query for RAG retrieval.

---Goal---
Return a JSON object with:
1. `high_level_keywords`: Concepts/themes.
2. `low_level_keywords`: Entities/details.

---Instructions---
- Output ONLY valid JSON.
- Do not use Markdown blocks (no ```json ... ```).
- Do not add explanations or conversational text.
- Keywords must be from the query.
- Handle empty/nonsense queries with empty lists.

---Examples---
{examples}

---Query---
{query}

---Output---
"""

# 3. Summarize Entity Descriptions (Simplificado)
CUSTOM_PROMPTS["summarize_entity_descriptions"] = """---Role---
Synthesize a list of descriptions into a single comprehensive summary.

---Instructions---
1. **Input:** List of descriptions in JSON.
2. **Output:** Plain text summary.
3. **Content:** Integrate all key info. Objective, third-person.
4. **Conflicts:** Note discrepancies if any.
5. **Length:** Max {summary_length} tokens.
6. **Language:** {language}.

---Input---
{description_type} Name: {description_name}
Description List:
```
{description_list}
```

---Output---
"""
