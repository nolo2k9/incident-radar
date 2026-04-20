def detect_issues(pods):
    issues = []

    for pod in pods:
        name = pod.metadata.name
        namespace = pod.metadata.namespace

        if not pod.status.container_statuses:
            continue

        for c in pod.status.container_statuses:
            restarts = c.restart_count

            # CrashLoopBackOff
            if c.state.waiting and c.state.waiting.reason == "CrashLoopBackOff":
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "issue": "CrashLoopBackOff",
                    "restarts": restarts,
                    "cause": "App failing to start repeatedly",
                    "severity": "high"
                })

            # OOMKilled
            if c.last_state.terminated and c.last_state.terminated.reason == "OOMKilled":
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "issue": "OOMKilled",
                    "restarts": restarts,
                    "cause": "Container exceeded memory limit",
                    "severity": "high"
                })

            # High restarts
            if restarts > 5:
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "issue": "HighRestarts",
                    "restarts": restarts,
                    "cause": "Unstable container or dependency issue",
                    "severity": "medium"
                })

    return issues


def group_issues_into_incidents(issues):
    incidents = {}

    for issue in issues:
        pod_name = issue["pod"]

        # crude workload extraction
        workload = "-".join(pod_name.split("-")[:-2]) or pod_name

        key = f"{issue['namespace']}/{workload}"

        if key not in incidents:
            incidents[key] = {
                "workload": workload,
                "namespace": issue["namespace"],
                "issues": [],
                "severity": "low"
            }

        if issue["issue"] not in incidents[key]["issues"]:
            incidents[key]["issues"].append(issue["issue"])

        # escalate severity
        if issue["severity"] == "high":
            incidents[key]["severity"] = "critical"
        elif issue["severity"] == "medium" and incidents[key]["severity"] != "critical":
            incidents[key]["severity"] = "high"

    results = []
    for inc in incidents.values():
        unique_issues = inc["issues"]

        # determine likely cause + actions
        if "OOMKilled" in unique_issues:
            cause = "Containers are being killed due to memory limits"
            actions = [
                "Check memory limits in deployment",
                "Inspect recent deployment changes",
                "Monitor memory usage"
            ]
        elif "CrashLoopBackOff" in unique_issues:
            cause = "Application is failing to start properly"
            actions = [
                "Check container logs",
                "Verify environment variables/config",
                "Check recent deployments"
            ]
        elif "HighRestarts" in unique_issues:
            cause = "Service is unstable and restarting frequently"
            actions = [
                "Check liveness/readiness probes",
                "Inspect logs for recurring errors"
            ]
        else:
            cause = "Unknown issue"
            actions = ["Investigate pod logs"]

        inc["likely_cause"] = cause
        inc["next_actions"] = actions

        inc["likely_cause"] = cause
        inc["summary"] = f"{inc['workload']} is experiencing issues: {', '.join(unique_issues)}"

        results.append(inc)

    return results