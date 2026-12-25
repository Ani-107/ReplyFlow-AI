# Prompt management

The versioned source is services/intelligence/prompts.py. Version brightnest-4.1 combines ANALYZE, EXTRACT, GENERATE and QUALITY into one system instruction. The user input is a separate serialized object containing a bounded subject, latest body and at most two prior text excerpts. No evaluation answers or other tenant records enter that object.

The model selects a classification, extracts facts and chooses wording components. A deterministic renderer owns final copy. There is no second model call for quality scoring. Python validation and mandatory escalation have the final decision.

For each change, advance VERSION, review the strict schema, run the offline development cases, record behavioral differences and preserve prior results. Run the authenticated five-case smoke only after separate paid authorization. Roll back by restoring the prior templates and version while retaining AI history. A prompt change must never relax the identification, approval or escalation controls.
