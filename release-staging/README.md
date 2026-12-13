# Prévia 1.0.7 R5

A página em index.html mantém desativados os quatro downloads de prévia. docs/index.html contém os destinos planejados e está somente na branch de QA. A versão pública continua em 1.0.6.

Antes de promover, exigir validação em jogo, os dois gates, autorização, assets conferidos por SHA-256 e respostas HTTP válidas. Só depois substituir o aviso de prévia e conferir a página estável. Não reutilizar o pacote R4. Para reversão, utilizar o pacote estável 1.0.6 de origem verificada e restaurar a cópia do INI pessoal.

O instalador não faz download. É preciso extrair o ZIP da DLL inteiro. A ausência de arquivo ou a divergência de hash deve interromper a instalação. Os testes Windows são feitos em pastas fictícias.
