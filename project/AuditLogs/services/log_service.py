from AuditLogs.models import Log

def write_log(user, ip, category, action, status="SUCCESS", details=None):
    try:
        log_entry = Log.objects.create(
            user=user,
            ip=ip,
            category=category,
            action=action,
            status=status,
            details=details
        )
        return log_entry.log_id
    
    except Exception as e:
        print(f"CRITICAL LOGGING FAILURE: {e}")
        return False