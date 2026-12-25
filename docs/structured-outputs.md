# Structured output validation

The provider returns Plan, a strict Pydantic model with no extra properties. It contains classification, primary_intent, secondary_intents, priority, sentiment, explanation, extracted_fields, missing_fields, uncertainty_reasons, escalation_required, escalation_reason, recommended_action, greeting, acknowledgment and question. All keys are required. Unknown facts use null. The wire schema is generated directly from Plan.model_json_schema().

The stored Result replaces the three wording selectors with response_subject, response_body, resolved_date and review_required. See the [complete simulated example](example-ai-output.json). The server always requires human review. Spam has no reply body or subject. No numeric confidence is returned.

Categories use the original 11 UI labels. Priorities are low, normal, high and urgent. Sentiments are positive, neutral, negative, frustrated, angry and unclear. Anger and deadline indications are separate signals.

Facts cover name, email, phone, service and property type, bedrooms, bathrooms, size, original requested date, time, ZIP, address, booking reference, additional requirements, budget and neighborhood. Local parsing restores identifiers and checks numeric counts. Other model-proposed values must occur in the latest message. This is a span check and cannot prove semantic correctness. Ambiguous dates remain verbatim. Only today, tomorrow and ISO calendar dates resolve deterministically using the received instant in America/Los_Angeles.

An incomplete provider response, refusal, invalid JSON, extra field, wrong enum or rejected explanation fails validation. The previous valid revision remains visible and the failure code appears in history. The local evaluator validates the final result with a JSON round trip.
