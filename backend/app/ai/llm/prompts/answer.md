# Answer Generation Prompt Template

Please synthesize an astrological answer for the following question:

Question: {{user_question}}

<chart_facts>
{{chart_facts}}
</chart_facts>

<active_rules>
{{active_rules}}
</active_rules>

<retrieved_sources>
{{retrieved_sources}}
</retrieved_sources>

Target Language: {{target_language}}

Respond ONLY with valid JSON following this schema:
```json
{
  "interpretation": "string",
  "time_period": "string",
  "supporting_rules": ["RULE_ID_1"],
  "sources": ["SOURCE_ID_1"],
  "limitations": ["string"],
  "follow_up_questions": ["string"],
  "confidence_notes": "string"
}
```
