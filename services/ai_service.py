from anthropic import Anthropic
from config.settings import Config
import traceback

print(f"🔑 Anthropic API Key loaded: {Config.ANTHROPIC_API_KEY[:20]}..." if Config.ANTHROPIC_API_KEY else "❌ No API Key found!")

try:
    client = Anthropic(api_key=Config.ANTHROPIC_API_KEY)
    print("✅ Anthropic client initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize Anthropic client: {e}")
    raise

# print(client.models.list())

def analyze_with_gpt(function_name, error_log, code_snippet, issue_type, similar_context=""):
    try:
        prompt = f"""
            You are a senior backend engineer. Analyze this {issue_type} and respond in EXACTLY this format:

            **Root Cause:**
            [1-2 sentences explaining what went wrong]

            **Fix Category:** [Write ONLY "OPERATIONAL" or "CODE" on this line]

            **Fix Details:**
            [Your response style depends on the Fix Category:
            
            IF OPERATIONAL:
            - Write in simple, non-technical language that end users can understand
            - Focus on WHAT the user needs to do, not HOW the code works
            - Use business terms, not technical jargon
            - Example: "Please remove shipping point 1206 from your Excel file and only include shipping point 1205"
            - DO NOT mention: code changes, functions, variables, technical implementation
            
            IF CODE:
            - Provide technical details with code examples
            - Show specific code changes needed
            - Explain the technical implementation
            - Include code snippets with proper formatting]

            **Priority:** [Write ONLY "HIGH", "MEDIUM", or "LOW" on this line]

            ---

            Fix Category Guidelines:
            - OPERATIONAL: User data issues, validation errors, permission errors, missing columns in uploaded files, duplicate data, incorrect data format, authorization issues
            - CODE: Logic bugs, error handling issues, algorithm fixes, new features, config changes, environment variables, database schema changes, package installation

            Context from similar issues:
            {similar_context}

            Function: {function_name}

            Error:
            {error_log}

            Code:
            {code_snippet}

            IMPORTANT: 
            1. You MUST include the exact headers "**Root Cause:**", "**Fix Category:**", "**Fix Details:**", and "**Priority:**" in your response.
            2. For OPERATIONAL issues, write Fix Details in simple, user-friendly language without technical jargon.
            3. For CODE issues, provide detailed technical explanations with code examples.
"""


        print(f"🤖 Calling Claude API for function: {function_name}")
        
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=2048,
            system="You are a helpful AI debugging assistant.",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        result = response.content[0].text.strip()
        print(f"✅ Claude API response received ({len(result)} chars)")
        print("="*50)
        print(result)
        print("="*50)
        
        return result
        
    except Exception as e:
        print(f"❌ Error in analyze_with_gpt: {str(e)}")
        print(traceback.format_exc())
        raise
