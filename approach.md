# Approach Document
# Approach Document

## Design

The solution is a FastAPI-based stateless conversational SHL assessment recommender. The API exposes two endpoints:

- GET /health
- POST /chat

The /chat endpoint accepts full conversation history and returns:
- reply
- recommendations
- end_of_conversation

The service does not store per-user session state. Each request is handled using the full message history.

## Catalog Grounding

The SHL product catalog is stored as JSON in data/shl_catalog.json. Each assessment includes fields such as name, link, job levels, languages, duration, remote/adaptive indicators, description, and keys.

Recommendations are generated only from this catalog. Returned URLs come directly from the scraped catalog data.

## Retrieval and Recommendation

The recommender builds a searchable text representation from assessment name, description, job levels, languages, duration, and keys.

The ranking combines:
- keyword matching
- role/skill-specific boosting
- seniority signals
- assessment type signals such as knowledge, simulation, ability, personality, and situational judgment

The system supports recommendation, clarification, refinement through full conversation history, confirmation, and comparison-style responses.

## Conversation Handling

The agent handles:
- vague queries by asking clarifying questions
- role/skill-based recommendation
- updated constraints using full message history
- confirmation using end_of_conversation=true
- comparison questions using catalog fields
- refusal for legal, off-topic, and prompt-injection requests

## Evaluation

Evaluation was performed manually using the provided public conversation traces. The checks included:

- schema compliance
- /health availability
- /chat response format
- whether recommendations come only from catalog URLs
- whether vague requests trigger clarification
- whether confirmations end the conversation
- whether legal/off-topic queries are refused
- whether recommendations are relevant to role, skill, and seniority context

The main quality metric considered was whether the top recommendations matched expected catalog items in the public traces, similar to Recall@10 behavior.

## What Did Not Work

A very simple keyword-only matcher produced noisy recommendations. The final version improves this using rule-based boosting for common role families, skills, assessment types, and seniority signals.

## AI Tool Usage

AI assistance was used for code structuring, debugging, API design, and documentation drafting. The logic was kept simple and explainable for interview discussion.