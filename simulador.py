"""
simulador.py
------------
Implementa o paradigma PRODUTOR-CONSUMIDOR com THREADS.

Conceitos de Sistemas Operacionais demonstrados aqui:
  - Threads (threading.Thread)
  - Fila compartilhada thread-safe (queue.Queue)
  - Sincronização (Lock dentro do Worker + a própria Queue)
  - Paradigma produtor/consumidor

Fluxo:
  Produtor (thread)  -> gera Pods e coloca na fila
  Consumidor/Master  -> retira Pods da fila e escalona usando o algoritmo
  Monitor (thread)   -> imprime o estado dos Workers periodicamente
"""

import threading
import queue
import time
import random

from estruturas import Pod, Worker


# ----------------------------------------------------------------------
# PRODUTOR: cria Pods variados e os coloca na fila compartilhada.
# ----------------------------------------------------------------------
def produtor(fila, num_pods, evento_fim_producao):
    """
    Gera 'num_pods' Pods com requisitos aleatórios (mas realistas) e os
    coloca na fila. Ao terminar, sinaliza que a produção acabou.
    """
    for i in range(1, num_pods + 1):
        pod = Pod(
            pod_id=i,
            cpu=random.randint(1, 4),
            ram=random.choice([2, 4, 8, 16]),
            disco=random.choice([10, 20, 40, 80]),
            sensibilidade_latencia=round(random.uniform(0, 1), 2),
        )
        fila.put(pod)
        print(f"[PRODUTOR] criou {pod}")
        time.sleep(random.uniform(0.02, 0.08))  # simula chegada espaçada

    evento_fim_producao.set()  # avisa o consumidor que não virão mais Pods
    print("[PRODUTOR] produção finalizada.")


# ----------------------------------------------------------------------
# CONSUMIDOR / MASTER: retira Pods da fila e escalona.
# ----------------------------------------------------------------------
def consumidor(fila, workers, algoritmo, evento_fim_producao, resultado):
    """
    Atua como o Master/Scheduler. Retira Pods da fila e usa 'algoritmo'
    (função de escalonamento) para decidir o Worker. Mede o tempo de decisão.

    'resultado' é um dicionário onde guardamos estatísticas para o relatório.
    """
    nao_alocados = []
    tempos_decisao = []

    while True:
        try:
            # timeout evita travar para sempre caso a fila esvazie
            pod = fila.get(timeout=0.2)
        except queue.Empty:
            # Se a produção acabou E a fila está vazia, encerramos.
            if evento_fim_producao.is_set() and fila.empty():
                break
            continue

        inicio = time.perf_counter()
        worker_escolhido = algoritmo(pod, workers)
        fim = time.perf_counter()
        tempos_decisao.append(fim - inicio)

        if worker_escolhido and worker_escolhido.alocar(pod):
            print(f"[MASTER]   {pod} --> {worker_escolhido.nome}")
        else:
            nao_alocados.append(pod)
            print(f"[MASTER]   {pod} --> NÃO ALOCADO (sem recursos)")

        fila.task_done()

    resultado["nao_alocados"] = nao_alocados
    resultado["tempos_decisao"] = tempos_decisao
    print("[MASTER]   escalonamento finalizado.")


# ----------------------------------------------------------------------
# MONITOR: imprime o estado dos Workers em tempo real.
# ----------------------------------------------------------------------
def monitor(workers, evento_fim_producao, fila):
    """
    Thread de monitoramento. Mostra periodicamente quantos Pods cada Worker
    tem, enquanto a simulação roda.
    """
    while not (evento_fim_producao.is_set() and fila.empty()):
        time.sleep(0.5)
        estado = " | ".join(f"{w.nome}:{len(w.pods)}pods" for w in workers)
        print(f"[MONITOR]  {estado}")
