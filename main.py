"""
main.py
-------
Programa principal. Orquestra tudo:

  1. Cria os Workers (1 Master implícito + 3 Workers).
  2. Roda a simulação com o ESCALONADOR PROPOSTO (produtor-consumidor + threads).
  3. Roda a simulação com o ESCALONADOR PADRÃO do Kubernetes (mesmos Pods).
  4. Mostra a alocação final, as estatísticas e a COMPARAÇÃO entre os dois.

Como rodar:
    python main.py
"""

import threading
import queue
import random
import statistics
import copy

from estruturas import Worker
from schedulers import scheduler_proposto, scheduler_kubernetes_padrao
from simulador import produtor, consumidor, monitor

NUM_PODS = 20
SEED = 42  # semente fixa => mesmos Pods nos dois cenários (comparação justa)


def criar_workers():
    """Cria 3 Workers heterogêneos (capacidades diferentes)."""
    return [
        Worker("Worker-1", cpu_total=24, ram_total=32,  disco_total=500,  latencia=15),
        Worker("Worker-2", cpu_total=16, ram_total=64,  disco_total=1000, latencia=5),
        Worker("Worker-3", cpu_total=20, ram_total=48,  disco_total=750,  latencia=20),
    ]


def rodar_simulacao(algoritmo, nome_algoritmo, usar_threads=True):
    """
    Executa uma simulação completa com o algoritmo dado.
    Retorna os Workers (com Pods alocados) e o dicionário de resultados.
    """
    print("\n" + "=" * 70)
    print(f"  SIMULAÇÃO: {nome_algoritmo}")
    print("=" * 70)

    random.seed(SEED)  # garante os MESMOS Pods em ambos os cenários
    workers = criar_workers()
    fila = queue.Queue()
    evento_fim = threading.Event()
    resultado = {}

    if usar_threads:
        t_prod = threading.Thread(target=produtor, args=(fila, NUM_PODS, evento_fim))
        t_cons = threading.Thread(target=consumidor,
                                  args=(fila, workers, algoritmo, evento_fim, resultado))
        t_mon = threading.Thread(target=monitor, args=(workers, evento_fim, fila))

        t_prod.start()
        t_cons.start()
        t_mon.start()

        t_prod.join()
        t_cons.join()
        t_mon.join()

    return workers, resultado


def mostrar_alocacao(workers):
    """Item 7: visualização de onde os Pods estão e os recursos usados."""
    print("\n--- ALOCAÇÃO FINAL DOS PODS ---")
    for w in workers:
        ids = ", ".join(f"Pod-{p.id:02d}" for p in w.pods) or "(vazio)"
        print(f"\n{w.nome}  [latência {w.latencia}ms]")
        print(f"  Pods: {ids}")
        print(f"  CPU   usada: {w.cpu_total - w.cpu_disp}/{w.cpu_total}")
        print(f"  RAM   usada: {w.ram_total - w.ram_disp}/{w.ram_total} GB")
        print(f"  Disco usado: {w.disco_total - w.disco_disp}/{w.disco_total} GB")


def calcular_estatisticas(workers, resultado, nome):
    """Item 8: estatísticas do sistema."""
    print(f"\n--- ESTATÍSTICAS ({nome}) ---")
    total_alocados = sum(len(w.pods) for w in workers)
    nao_alocados = len(resultado.get("nao_alocados", []))

    print(f"Pods alocados: {total_alocados} | Não alocados: {nao_alocados}")

    print("\nDistribuição de Pods por Worker:")
    for w in workers:
        pct = (len(w.pods) / total_alocados * 100) if total_alocados else 0
        print(f"  {w.nome}: {len(w.pods)} pods ({pct:.0f}%)")

    print("\nUtilização média de recursos:")
    for w in workers:
        uso_cpu = (1 - w.pct_cpu_livre()) * 100
        uso_ram = (1 - w.pct_ram_livre()) * 100
        uso_disco = (1 - w.pct_disco_livre()) * 100
        print(f"  {w.nome}: CPU {uso_cpu:.0f}% | RAM {uso_ram:.0f}% | Disco {uso_disco:.0f}%")

    tempos = resultado.get("tempos_decisao", [])
    if tempos:
        print(f"\nTempo médio de escalonamento: {statistics.mean(tempos)*1e6:.2f} µs")

    # Métrica de balanceamento: desvio-padrão da carga de CPU entre Workers.
    # Quanto MENOR, mais equilibrada a distribuição.
    usos_cpu = [(1 - w.pct_cpu_livre()) * 100 for w in workers]
    desvio = statistics.pstdev(usos_cpu)
    print(f"Desvio-padrão da carga de CPU (menor = mais balanceado): {desvio:.2f}")

    # Latência média ponderada pela sensibilidade dos Pods.
    # Mede se os Pods sensíveis a latência foram para Workers rápidos.
    # MENOR = melhor (Pods sensíveis em nós de baixa latência).
    soma_pond, soma_pesos = 0.0, 0.0
    for w in workers:
        for p in w.pods:
            peso = p.sensibilidade_latencia
            soma_pond += w.latencia * peso
            soma_pesos += peso
    lat_pond = soma_pond / soma_pesos if soma_pesos else 0
    print(f"Latência média ponderada por sensibilidade (menor = melhor): {lat_pond:.2f} ms")
    return desvio, lat_pond


def main():
    # Cenário A: escalonador proposto (4 métricas)
    workers_prop, res_prop = rodar_simulacao(scheduler_proposto, "ESCALONADOR PROPOSTO (4 métricas)")
    mostrar_alocacao(workers_prop)
    desvio_prop, lat_prop = calcular_estatisticas(workers_prop, res_prop, "PROPOSTO")

    # Cenário B: escalonador padrão Kubernetes (2 métricas)
    workers_k8s, res_k8s = rodar_simulacao(scheduler_kubernetes_padrao, "ESCALONADOR PADRÃO KUBERNETES (CPU+RAM)")
    mostrar_alocacao(workers_k8s)
    desvio_k8s, lat_k8s = calcular_estatisticas(workers_k8s, res_k8s, "KUBERNETES PADRÃO")

    # Item 9: comparação técnica
    print("\n" + "=" * 70)
    print("  COMPARAÇÃO TÉCNICA: PROPOSTO  vs  KUBERNETES PADRÃO")
    print("=" * 70)
    print(f"Balanceamento de CPU (desvio-padrão, menor é melhor):")
    print(f"  Proposto (4 métricas): {desvio_prop:.2f}")
    print(f"  K8s padrão (CPU+RAM) : {desvio_k8s:.2f}")
    print(f"\nLatência média ponderada (menor é melhor):")
    print(f"  Proposto (4 métricas): {lat_prop:.2f} ms")
    print(f"  K8s padrão (CPU+RAM) : {lat_k8s:.2f} ms")
    print(f"\nPods não alocados:")
    print(f"  Proposto : {len(res_prop.get('nao_alocados', []))}")
    print(f"  K8s padrão: {len(res_k8s.get('nao_alocados', []))}")
    print("\nConclusão: o escalonador proposto considera disco e latência além de")
    print("CPU/RAM. Por isso, Pods sensíveis à latência tendem a ser alocados em")
    print("Workers de rede mais rápida, reduzindo a latência média ponderada —")
    print("algo que o escalonador padrão (CPU+RAM) ignora completamente.")


if __name__ == "__main__":
    main()
