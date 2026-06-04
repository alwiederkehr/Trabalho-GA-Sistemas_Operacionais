"""
schedulers.py
-------------
Contém os algoritmos de escalonamento (a "inteligência" do Master).

Implementamos DOIS escalonadores para permitir comparação (item 9):

1. scheduler_kubernetes_padrao  -> considera APENAS CPU e RAM (como o K8s real).
2. scheduler_proposto           -> considera 4 MÉTRICAS: CPU, RAM, Disco e Latência.

Cada função recebe um Pod e a lista de Workers, e retorna o melhor Worker
(ou None se nenhum Worker comporta o Pod).
"""


def _normaliza_latencia(worker, todos_workers):
    """
    Converte latência (onde MENOR é melhor) em um score de 0 a 1 (onde MAIOR
    é melhor), para entrar na mesma escala das outras métricas.
    """
    latencias = [w.latencia for w in todos_workers]
    lat_min, lat_max = min(latencias), max(latencias)
    if lat_max == lat_min:
        return 1.0
    # Quanto menor a latência, mais perto de 1 fica o score.
    return (lat_max - worker.latencia) / (lat_max - lat_min)


def scheduler_kubernetes_padrao(pod, workers):
    """
    ESCALONADOR PADRÃO (estilo Kubernetes real).
    Considera SOMENTE 2 métricas: CPU livre e RAM livre.

    Score = 50% CPU livre + 50% RAM livre
    Escolhe o Worker com maior score que ainda comporte o Pod.
    """
    melhor_worker = None
    melhor_score = -1

    for w in workers:
        if not w.cabe(pod):
            continue
        score = 0.5 * w.pct_cpu_livre() + 0.5 * w.pct_ram_livre()
        if score > melhor_score:
            melhor_score = score
            melhor_worker = w

    return melhor_worker


def scheduler_proposto(pod, workers):
    """
    ESCALONADOR PROPOSTO (a contribuição do trabalho).
    Considera 4 MÉTRICAS: CPU, RAM, Disco e Latência.

    Pesos base:
        40% CPU livre
        25% RAM livre
        20% Disco livre
        15% Latência

    DIFERENCIAL INTELIGENTE:
    Se o Pod é sensível à latência (sensibilidade_latencia alta), o peso da
    latência aumenta dinamicamente, priorizando Workers de rede mais rápida.
    """
    melhor_worker = None
    melhor_score = -1

    for w in workers:
        if not w.cabe(pod):
            continue

        score_latencia = _normaliza_latencia(w, workers)

        # Ajuste dinâmico: quanto mais sensível o Pod, mais peso para latência.
        peso_lat = 0.15 + 0.25 * pod.sensibilidade_latencia
        # Redistribui o restante entre as outras 3 métricas.
        restante = 1.0 - peso_lat
        peso_cpu = restante * 0.45
        peso_ram = restante * 0.30
        peso_disco = restante * 0.25

        score = (peso_cpu * w.pct_cpu_livre() +
                 peso_ram * w.pct_ram_livre() +
                 peso_disco * w.pct_disco_livre() +
                 peso_lat * score_latencia)

        if score > melhor_score:
            melhor_score = score
            melhor_worker = w

    return melhor_worker
