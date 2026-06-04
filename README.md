# Simulador de Escalonamento de Pods

Trabalho de **Laboratório de Sistemas Operacionais**.

Simulador de um orquestrador de Pods inspirado no Kubernetes. Um nó **Master**
escalona **Pods** entre vários **Workers** usando um algoritmo próprio com
**4 métricas** (CPU, RAM, Disco e Latência) — uma a mais que o mínimo exigido e
duas a mais que o escalonador padrão do Kubernetes (que só usa CPU e RAM).

## Conceitos de Sistemas Operacionais aplicados

- **Threads** (`threading`): produtor, consumidor (Master) e monitor rodam em
  threads separadas.
- **Paradigma Produtor-Consumidor**: o produtor gera Pods e os coloca em uma
  fila compartilhada; o Master consome essa fila e escalona.
- **Sincronização**: `queue.Queue` (fila thread-safe) + `threading.Lock` em cada
  Worker para proteger a alteração de recursos (seção crítica).
- **Sinalização entre threads**: `threading.Event` indica o fim da produção.

## Arquitetura

```
Produtor (thread)  ->  Fila compartilhada  ->  Master/Scheduler (thread)  ->  Workers
                                                                                  ^
                                              Monitor (thread) ---------------- monitora
```

## Estrutura dos arquivos

| Arquivo          | Responsabilidade                                            |
|------------------|-------------------------------------------------------------|
| `estruturas.py`  | Classes `Pod` e `Worker` (recursos e sincronização).        |
| `schedulers.py`  | Algoritmos de escalonamento (proposto e padrão Kubernetes). |
| `simulador.py`   | Threads de produtor, consumidor e monitor.                  |
| `main.py`        | Orquestra a simulação, estatísticas e comparação.           |

## Configuração do ambiente simulado

- **1 Master** (lógico, representado pelo consumidor/scheduler)
- **3 Workers** com capacidades heterogêneas
- **20 Pods** com requisitos aleatórios (semente fixa para reprodutibilidade)

## Algoritmo de escalonamento proposto

Para cada Worker que comporta o Pod, calcula-se um **score**:

```
score = peso_cpu   * CPU_livre
      + peso_ram   * RAM_livre
      + peso_disco * Disco_livre
      + peso_lat   * Latencia_normalizada
```

O peso da latência **aumenta dinamicamente** quando o Pod é sensível à latência,
priorizando Workers de rede mais rápida. O Worker com maior score recebe o Pod.

## Como executar

Requer apenas Python 3 (sem bibliotecas externas).

```bash
python main.py
```

O programa executa duas simulações com os **mesmos Pods** (semente fixa):
primeiro o escalonador proposto, depois o padrão do Kubernetes, e ao final
apresenta a comparação técnica entre os dois.

## Saídas do programa

1. Log em tempo real da criação e alocação dos Pods (produtor + Master + monitor).
2. Tabela de **alocação final** (quais Pods em cada Worker e recursos usados).
3. **Estatísticas**: distribuição de Pods, utilização de recursos, tempo médio de
   escalonamento, balanceamento e latência ponderada.
4. **Comparação técnica** entre o escalonador proposto e o padrão do Kubernetes.

## Reprodutibilidade

A semente aleatória é fixa (`SEED = 42` em `main.py`), garantindo que os mesmos
20 Pods sejam usados nos dois cenários — comparação justa e resultados
reproduzíveis.
