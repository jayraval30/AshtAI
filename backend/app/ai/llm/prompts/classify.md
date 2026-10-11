# Query Classification Prompt Template

Analyze the following user query regarding Vedic astrology:

User Query: "{{user_query}}"

Classify the query into:
- topic: career | marriage | finances | health | education | spirituality | timing
- intent: explanation | prediction | compatibility | remedy
- time_window: immediate | current_year | lifetime | specific_date

Respond with JSON:
```json
{
  "topic": "string",
  "intent": "string",
  "time_window": "string"
}
```
