import logging

logger = logging.getLogger(__name__)


def _get_workload(pod):
    refs = pod.metadata.owner_references
    if not refs:
        return pod.metadata.name
    owner = refs[0]
    if owner.kind == "ReplicaSet":
        # RS name is <deployment>-<template-hash> — strip the hash to get deployment name
        parts = owner.name.rsplit("-", 1)
        return parts[0] if len(parts) == 2 else owner.name
    return owner.name


def detect_issues(pods):
    issues = []

    for pod in pods:
        name = pod.metadata.name
        namespace = pod.metadata.namespace
        workload = _get_workload(pod)

        if not pod.status.container_statuses:
            continue

        for c in pod.status.container_statuses:
            restarts = c.restart_count

            if c.state.waiting and c.state.waiting.reason == "CrashLoopBackOff":
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "workload": workload,
                    "issue": "CrashLoopBackOff",
                    "restarts": restarts,
                    "severity": "high"
                })

            if c.last_state.terminated and c.last_state.terminated.reason == "OOMKilled":
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "workload": workload,
                    "issue": "OOMKilled",
                    "restarts": restarts,
                    "severity": "high"
                })

            if restarts > 5:
                issues.append({
                    "pod": name,
                    "namespace": namespace,
                    "workload": workload,
                    "issue": "HighRestarts",
                    "restarts": restarts,
                    "severity": "medium"
                })

    logger.info("Detected %d issues across %d pods", len(issues), len(pods))
    return issues


def group_issues_into_incidents(issues):
    incidents = {}

    for issue in issues:
        key = f"{issue['namespace']}/{issue['workload']}"

        if key not in incidents:
            incidents[key] = {
                "workload": issue["workload"],
                "namespace": issue["namespace"],
                "issues": [],
                "severity": "low"
            }

        if issue["issue"] not in incidents[key]["issues"]:
            incidents[key]["issues"].append(issue["issue"])

        if issue["severity"] == "high":
            incidents[key]["severity"] = "critical"
        elif issue["severity"] == "medium" and incidents[key]["severity"] != "critical":
            incidents[key]["severity"] = "high"

    results = []
    for inc in incidents.values():
        unique_issues = inc["issues"]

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
        inc["summary"] = f"{inc['workload']} is experiencing issues: {', '.join(unique_issues)}"

        results.append(inc)

    return results