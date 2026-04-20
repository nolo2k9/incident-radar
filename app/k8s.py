from kubernetes import client, config

def get_client():
    config.load_kube_config()  # works locally
    return client.CoreV1Api()

def get_pods():
    v1 = get_client()
    pods = v1.list_pod_for_all_namespaces(watch=False)
    return pods.items