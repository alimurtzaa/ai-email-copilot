import os
from retell import AsyncRetell

async def trigger_retell_call(user_phone_number: str, email_summary: str):
    retell_api_key = os.getenv("RETELL_API_KEY")
    agent_id = os.getenv("RETELL_AGENT_ID")
    
    if not retell_api_key or not agent_id:
        print("WARNING: RETELL_API_KEY or RETELL_AGENT_ID not set. Skipping voice call.")
        return
        
    client = AsyncRetell(api_key=retell_api_key)
    
    # We pass the email summary as a dynamic variable to the agent prompt
    try:
        call_response = await client.call.create_phone_call(
            from_number=os.getenv("RETELL_FROM_NUMBER", "+12605996557"),  # Your purchased Retell/Twilio number
            to_number=user_phone_number,
            retell_llm_dynamic_variables={
                "email_summary": email_summary
            },
            override_agent_id=agent_id
        )
        print(f"Initiated call via Retell AI. Call ID: {call_response.call_id}")
        return call_response
    except Exception as e:
        print(f"Error triggering Retell call: {e}")
