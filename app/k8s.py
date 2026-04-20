import logging
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

logger = logging.getLogger(__name__)

def get_client():
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()
    return client.CoreV1Api()

def get_pods():
    try:
        v1 = get_client()
        pods = v1.list_pod_for_all_namespaces(watch=False)
        return pods.items
    except ApiException as e:
        logger.error("K8s API error fetching pods: %s", e)
        return []
    except Exception as e:
        logger.error("Failed to fetch pods: %s", e)
        return []