
def make_recovery_decision(
    failed_service,
    impact_count,
    failure_count=1
):
    if not failed_service:
        return {
            "decision": "NO_ACTION",
            "reason": "No failed service detected"
        }

    if failure_count >= 3:
        return {
            "decision": "MANUAL_INTERVENTION",
            "reason": "Repeated failures detected"
        }

    if impact_count >= 3:
        return {
            "decision": "MANUAL_INTERVENTION",
            "reason": "High blast radius detected"
        }

    return {
        "decision": "AUTO_RECOVERY",
        "reason": "Failure is within recovery safety limits"
    }
