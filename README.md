# Astra Starling — V0.01 (desenvolvimento)

Projeto de modificação pessoal do Starling 0.9.2 para Android ARM64, baseado em [Starling](https://github.com/starling-client/starling/tree/v0.9.2) e [Sunrise](https://github.com/sunrise-org/sunrise). Não é oficial.

## Alteração inicial
O importador local possui limites gerais de 256 MiB de entrada e 512 MiB de conteúdo descompactado, mas aplica restrições extras de 32 MiB de entrada e 64 MiB descompactados aos mods. O patch em `tools/patch_import.py` remove apenas essas duas restrições específicas. Mantém a leitura em blocos de 64 KiB, cancelamento, verificação de caminhos, limites gerais, validação do pacote e limites por arquivo. Não modifica o limite do catálogo remoto nem os limites dos pacotes de código nativo.

## Aplicação
```sh
git clone --branch v0.9.2 --depth 1 https://github.com/starling-client/starling.git upstream
python3 tools/patch_import.py upstream
git -C upstream diff --check
git -C upstream diff
```

O script verifica o texto esperado e falha se a versão do código divergir. Ele também inclui um teste de regressão para conteúdo descompactado acima de 64 MiB. O código do upstream não está copiado neste repositório; ele é obtido separadamente.

## Status
- Patch da importação local: preparado.
- Teste Rust, compilação Android e teste em dispositivo: pendentes.
- Nenhum APK modificado distribuído.
- Antes de distribuir uma versão: publicar fonte completa correspondente, preservar avisos da licença, adotar identidade/ícone próprios e revisar serviços de login, atualização, telemetria e assinatura. Consulte a [licença original](https://github.com/starling-client/starling/blob/v0.9.2/LICENSE).
