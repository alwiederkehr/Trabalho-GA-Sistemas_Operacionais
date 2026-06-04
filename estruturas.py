"""
estruturas.py
-------------
Define as estruturas de dados fundamentais do simulador:
- Pod    : a "aplicação" que precisa ser alocada (consome recursos).
- Worker : o nó de execução que possui recursos e recebe Pods.

Atende aos itens de avaliação:
  (3) estruturas dos Workers e suas capacidades
  (4) Pods com diferentes requisitos e métricas
"""

import threading


class Pod:
    """
    Um Pod representa uma aplicação a ser escalonada.
    Cada Pod carrega QUATRO métricas de requisito:
      - cpu   : nº de vCPUs que a aplicação precisa
      - ram   : memória em GB
      - disco : disco em GB
      - sensibilidade_latencia : quão importante é a latência baixa (0 a 1)
                                 (1 = aplicação muito sensível a atraso de rede)
    """
    def __init__(self, pod_id, cpu, ram, disco, sensibilidade_latencia):
        self.id = pod_id
        self.cpu = cpu
        self.ram = ram
        self.disco = disco
        self.sensibilidade_latencia = sensibilidade_latencia

    def __repr__(self):
        return (f"Pod-{self.id:02d}(cpu={self.cpu}, ram={self.ram}GB, "
                f"disco={self.disco}GB, latSens={self.sensibilidade_latencia})")


class Worker:
    """
    Um Worker é um nó de execução com recursos TOTAIS e DISPONÍVEIS.
    Conforme os Pods são alocados, os recursos disponíveis diminuem.

    'latencia' é uma característica fixa do Worker (ms de rede). Quanto menor,
    melhor para Pods sensíveis à latência.

    Usamos um Lock por Worker para evitar condição de corrida: se duas threads
    tentarem alocar no mesmo Worker ao mesmo tempo, o Lock garante consistência.
    """
    def __init__(self, nome, cpu_total, ram_total, disco_total, latencia):
        self.nome = nome
        # Recursos totais (capacidade máxima do nó)
        self.cpu_total = cpu_total
        self.ram_total = ram_total
        self.disco_total = disco_total
        self.latencia = latencia  # ms (característica fixa)

        # Recursos disponíveis (começam iguais ao total)
        self.cpu_disp = cpu_total
        self.ram_disp = ram_total
        self.disco_disp = disco_total

        # Lista de Pods alocados neste Worker
        self.pods = []

        # Lock para sincronização ao alterar recursos
        self.lock = threading.Lock()

    def cabe(self, pod):
        """Verifica se o Pod CABE neste Worker (há recursos suficientes)."""
        return (pod.cpu <= self.cpu_disp and
                pod.ram <= self.ram_disp and
                pod.disco <= self.disco_disp)

    def alocar(self, pod):
        """
        Aloca o Pod: subtrai os recursos e adiciona à lista.
        Protegido por Lock para ser thread-safe.
        Retorna True se conseguiu, False se não coube.
        """
        with self.lock:
            if not self.cabe(pod):
                return False
            self.cpu_disp -= pod.cpu
            self.ram_disp -= pod.ram
            self.disco_disp -= pod.disco
            self.pods.append(pod)
            return True

    # --- Percentuais de uso (úteis para estatística e score) ---
    def pct_cpu_livre(self):
        return self.cpu_disp / self.cpu_total

    def pct_ram_livre(self):
        return self.ram_disp / self.ram_total

    def pct_disco_livre(self):
        return self.disco_disp / self.disco_total

    def __repr__(self):
        return (f"{self.nome} | CPU {self.cpu_disp}/{self.cpu_total} | "
                f"RAM {self.ram_disp}/{self.ram_total}GB | "
                f"Disco {self.disco_disp}/{self.disco_total}GB | "
                f"Lat {self.latencia}ms")
