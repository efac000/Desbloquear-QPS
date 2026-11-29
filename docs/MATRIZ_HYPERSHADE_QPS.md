# Matriz inicial de auditoria HyperShade × Desbloquear QPS

Base QPS: 29adbc1, candidata 1.0.4 r6. Referência upstream versionada: https://github.com/wangxu1428/DST-HyperSmooth-240FPS . A árvore principal consultada estava em 7da6a96. A referência upstream usa MIT com avisos de terceiros. Nenhum código upstream posterior foi importado nesta etapa.

| Referência upstream | Evidência examinada | Estado no QPS e decisão |
| --- | --- | --- |
| v2.5.0 e084aff | Base do dinput8 e Lua, histórico local | Base parcial já incorporada. Preservar divergências Workshop, EGL e preferências do QPS. |
| v2.6.0 d0faefe e alteração posterior 1f3e57f | Histórico separa o tag da mudança posterior de cache de uniformes, deduplicação de placer e de-jitter. | Câmera e interpolação existem parcialmente. Avaliar memoização e cache com invalidação própria. |
| v2.8.0 18d6cb6 | Histórico registra transição de OpenGL, VBPool, batching e QoS. | Batching e backend alternativo ainda em estudo. Agrupamento RPC rejeitado para esta etapa pelo risco de ordem e compatibilidade. |
| v2.9.0 | Sem tag exato no conjunto remoto verificado. | Revisão independente ainda sem fonte identificada. |
| v2.9.5 8f8335a, fix posterior 6f7d06f | Histórico separa recursos visuais de correções de câmera, save e deployhelper. | Avaliar correções isoladas. Efeitos visuais novos fora da prioridade de terreno. |
| v2.9.6 ac11935 | Código Lua: TestCanBuild, TestPoint, TriggerDeployHelpers e RefreshBuildGrid. | Parcialmente coberto por otimizações próprias do QPS. Ver decisão abaixo. |
| v2.9.7-beta1 0d666c1 | dinput8 mantém Time-Sliced Texture Upload e declara uma ring PBO por thread separada. sprite_batcher.h tem outra ring persistente para geometria. | QPS possui time slicing. Integração PBO, requisitos de contexto, fences e medição do custo continuam em estudo. |
| v2.9.7-beta2 4044e28 | Diff inclui gpu_driver_compat.h, native_gl_bridge.h, instalador e testes. dinput8 implementa guardas de VM externa e adaptação de ColourCube. | Prioridade futura para análise de compatibilidade por capacidade. Sem validação em ANGLE/NVIDIA/AMD/Intel nesta etapa. |
| v2.9.7-beta3 7da6a96 | Tag e histórico registram mudanças de overlay, DXGI flip e agendamento. | Triagem inicial. Auditoria de implementação e equivalência no QPS pendentes. |

## Decisão para terreno

O upstream v2.9.6 memoriza testes do cursor por tick e chaves discretizadas, agrega chamadas de TriggerDeployHelpers por proximidade e janela temporal e encapsula OnUpdate para evitar a reposição contínua da fila visual. A própria versão upstream separa o caminho dos helpers de alinhamento da deduplicação TestCanBuild. O cache de TestPoint do cursor depende de identidades de callbacks e de entidades, mas ainda pode esconder mudanças de estado dentro do mesmo tick. O wrapper de OnUpdate introduz um sentinela na fila durante o frame. Adiar incorporação até reproduzir o custo no mundo afetado e validar invalidação e composição com ActionQueue e Snapping Tills. O QPS preserva o OnUpdate de terceiros, reaproveita marcadores e limita a atualização do fundo no caminho compatível.

### Correção de diagnóstico

A telemetria r6 acumulava o tempo por ciclo e também emitia uma linha síncrona para lote lento dentro de RefreshBuildGrid. Agora o resumo por ciclo mantém o total anterior e inclui maxrefresh_batch, o maior lote concluído. A rotina de refresh atualiza o contador em memória e a saída continua no resumo existente. A disponibilidade da medida depende de completar e emitir esse resumo. Coordenadas, validação, fila, orçamento e composição de wrappers permanecem iguais. Rollback de código: reverter a alteração no modmain e o teste correspondente.

Regressão em Lua 5.1.5 apresentou falha em saída síncrona simulando lote de 9 ms. Após a correção, fixture, test_release.py e estresse passaram: 6.000 ciclos, 407.000 pontos, 121 marcadores retidos e teste de SetBuilder com APIs mockadas. Esses testes validam comportamento e telemetria. A redução de picos em jogo segue pendente.

## Reprodução do mundo afetado

Cópia isolada de superfície e cavernas: 108 arquivos de save verificados por SHA-256. Cliente iniciou usando armazenamento separado e carregou os mods de posicionamento identificados. Em 28/11, a fila de Workshop ainda processava downloads quando a interface foi inspecionada. Entre as referências de servidor extraídas, pelo menos uma dependência habilitada não apareceu em pasta extraída ou ZIP legado local. A entrada nos shards e a captura de gameplay da cópia ainda não foram confirmadas. Saves e logs locais ficam fora do Git.
