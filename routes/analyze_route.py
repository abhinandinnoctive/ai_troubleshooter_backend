from flask import Blueprint, request, jsonify
from services.ai_service import analyze_with_gpt
from services.vector_service import add_to_memory, find_similar_issues
from services.websocket_service import socketio
from services.database_service import save_analysis, get_all_analyses, get_analysis_by_id
import traceback
from config.settings import Config
from services.jira_service import create_jira_ticket

bp = Blueprint("analyze_route", __name__)

def extract_root_error(error_log):
    """
    Extract the root cause error from wrapped exceptions.
    This helps AI correctly identify operational errors that are wrapped in generic exception handlers.
    """
    lines = error_log.strip().split('\n')
    
    # Look for "During handling of the above exception, another exception occurred:"
    # This indicates a wrapped exception
    if 'During handling of the above exception' in error_log:
        # Find the original exception before the wrapper
        original_exception_lines = []
        in_original = True
        
        for line in lines:
            if 'During handling of the above exception' in line:
                in_original = False
                break
            original_exception_lines.append(line)
        
        # If we found an original exception, use that
        if original_exception_lines:
            original_error = '\n'.join(original_exception_lines).strip()
            
            # Extract just the ValidationError or other business logic errors
            if 'ValidationError:' in original_error:
                # Get the last few lines which contain the actual error message
                error_lines = [l for l in original_exception_lines if l.strip()]
                if len(error_lines) >= 2:
                    # Return the traceback line and the error message
                    return '\n'.join(error_lines[-2:]).strip()
            
            return original_error
    
    return error_log

@bp.route("/analyze_issue", methods=["POST"])
def analyze_issue():
    try:
        data = request.get_json(force=True)
        fn, log, code, typ = (
            data.get("function_name", ""),
            data.get("error_log", ""),
            data.get("code_snippet", ""),
            data.get("type", "error")
        )

        print(f"📥 Received analysis request for: {fn}")

        # Extract root error from wrapped exceptions
        cleaned_log = extract_root_error(log)
        print(f"🔍 Cleaned error log: {cleaned_log[:200]}...")

        # Find similar issues from vector DB
        similar = find_similar_issues(f"{fn} {cleaned_log} {code}")
        
        # Format similar issues context
        similar_context = ""
        if similar:
            similar_context = "\n\nSimilar past issues:\n"
            for idx, issue in enumerate(similar, 1):
                similar_context += f"{idx}. {issue.get('function_name', 'Unknown')}: {issue.get('ai_analysis', 'No analysis')}\n"
        
        # Get AI analysis with context (use cleaned log)
        ai_reply = analyze_with_gpt(fn, cleaned_log, code, typ, similar_context)
        
        # Extract fix_category and priority from AI response
        fix_category = None
        priority = None
        
        if "**Fix Category:**" in ai_reply:
            try:
                category_line = [line for line in ai_reply.split('\n') if '**Fix Category:**' in line][0]
                if 'OPERATIONAL' in category_line.upper():
                    fix_category = 'OPERATIONAL'
                elif 'CODE' in category_line.upper():
                    fix_category = 'CODE'
            except:
                pass
        
        if "**Priority:**" in ai_reply:
            try:
                priority_line = [line for line in ai_reply.split('\n') if '**Priority:**' in line][0]
                if 'HIGH' in priority_line.upper():
                    priority = 'HIGH'
                elif 'MEDIUM' in priority_line.upper():
                    priority = 'MEDIUM'
                elif 'LOW' in priority_line.upper():
                    priority = 'LOW'
            except:
                pass

        
        jira_ticket = None

        print()
        print()
        print(fix_category)
        print(priority)
        print()
        print()


        try:
            error_data = {
                "api": fn,
                "env": Config.ENV,
                "error_type": typ,
                "exception": cleaned_log,
                "stack_trace": log,
                }
            
            print('error_data', error_data)

            ai_result = {
                "root_cause": ai_reply,
                "possible_fix": ai_reply,
                "severity": priority,
                "confidence": 90
            }

            print('ai_result', ai_result)

            if fix_category == "CODE" and priority == "HIGH":
                jira_ticket_obj = create_jira_ticket(error_data, ai_result)
                jira_ticket = jira_ticket_obj.get("key")
                print("✅ Jira ticket created",jira_ticket)

            add_to_memory(cleaned_log, ai_reply, fn)

            print("✅ Analysis complete and stored in vector DB")

            save_analysis(
                function_name=fn,
                error_message=log,
                error_code=data.get("error_code"),
                code_snippet=code,
                ai_analysis=ai_reply,
                issue_type=typ,
                fix_category=fix_category,
                priority=priority,
                jira_ticket=jira_ticket
            )

            socketio.emit("ai_analysis", {
                "function_name": fn,
                "code_snippet": code,
                "issue_type": typ,
                "error_log": log,
                "ai_analysis": ai_reply,
                "fix_category": fix_category,
                "priority": priority,
                "similar_issues": similar,
                "jira_ticket": jira_ticket,
                "status": "success"
            })

        except Exception as error:
            print("❌ Side-effect failure:", error)
            return jsonify({
                "status": "partial_success",
                "ai_analysis": ai_reply,
                "warning": "AI analysis done, but NOTHING was saved (DB, Vector, Jira, FE skipped)",
                "error": str(error)
            }), 200

        return jsonify({
            "status": "success", 
            "ai_analysis": ai_reply,
            "similar_issues_count": len(similar),
            "jira_ticket": jira_ticket
        }), 200

    except Exception as e:
        socketio.emit("ai_analysis", {
            "status": "error",
            "message": str(e),
            "trace": traceback.format_exc()
        })
        return jsonify({"error": str(e)}), 500


# support apis

@bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

@bp.route("/analyses", methods=["GET"])
def get_analyses():
    """Get all analyses from database"""
    try:
        limit = request.args.get('limit', 50, type=int)
        analyses = get_all_analyses(limit=limit)
        return jsonify({
            "status": "success",
            "count": len(analyses),
            "data": analyses
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.route("/analyses/<int:analysis_id>", methods=["GET"])
def get_analysis(analysis_id):
    """Get specific analysis by ID"""
    try:
        analysis = get_analysis_by_id(analysis_id)
        if analysis:
            return jsonify({
                "status": "success",
                "data": analysis
            }), 200
        else:
            return jsonify({"error": "Analysis not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500
