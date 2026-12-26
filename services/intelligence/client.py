import asyncio
import json
import os
from openai import AsyncOpenAI, APIConnectionError, APIStatusError, APIError, RateLimitError
from pydantic import ValidationError
from .contracts import Plan
from .prompts import SYSTEM
from .extract import minimize
from .privacy import sanitize

class EvidencePlan(Plan):
    evidence_ids:list[str]

class Failure(Exception):
    pass


async def request_plan(row,model,meter,client=None):
    if client is None:
        async with AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"],base_url="https://api.openai.com/v1",
                              timeout=15,max_retries=0) as sdk:
            return await request_plan(row,model,meter,sdk)
    schema=EvidencePlan if "_rag" in row else Plan
    for attempt in range(3):
        meter["attempts"]+=1
        try:
            response=await asyncio.wait_for(client.responses.create(
                model=model,store=False,tools=[],tool_choice="none",max_output_tokens=int(os.getenv("AI_MAX_OUTPUT_TOKENS","1800")),
                input=[{"role":"system","content":SYSTEM},{"role":"user","content":json.dumps(sanitize({**minimize(row),**({"requirements":row["_requirements"],"approved_evidence":row["_rag"]["sources"],"allowed_claims":row["_rag"]["citations"]} if "_rag" in row else {})}))}],
                text={"format":{"type":"json_schema","name":"inquiry_plan","strict":True,"schema":schema.model_json_schema()}}),timeout=16)
        except (APIConnectionError,asyncio.TimeoutError):
            # Ambiguous paid requests are not replayed.
            raise Failure("timeout_or_connection") from None
        except (RateLimitError,APIStatusError) as exc:
            if exc.status_code not in (429,502,503) or attempt==2:
                raise Failure("provider_error") from None
            await asyncio.sleep(0.5*2**attempt)
            continue
        except APIError:
            raise Failure("provider_error") from None
        if response.usage:
            meter.update(input_tokens=response.usage.input_tokens,output_tokens=response.usage.output_tokens,
                         cached_tokens=getattr(response.usage.input_tokens_details,"cached_tokens",0) or 0)
        if response.status!="completed":
            raise Failure("incomplete")
        if any(part.type=="refusal" for item in response.output if item.type=="message" for part in item.content):
            raise Failure("refused")
        try:
            plan=schema.model_validate_json(response.output_text)
            if isinstance(plan,EvidencePlan):
                expected={c["chunk_id"] for c in row["_rag"]["citations"]}
                if set(plan.evidence_ids)!=expected or len(plan.evidence_ids)!=len(expected):
                    raise Failure("invalid_citations")
                return Plan.model_validate(plan.model_dump(exclude={"evidence_ids"}))
            return plan
        except (ValueError,ValidationError):
            raise Failure("invalid_output") from None
