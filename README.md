# Astra Starling Universal V1.2

[Progresso, controles e testes](docs/PROGRESSO_V12.md) · [Inventário de animações](docs/CLIPES_V12.md) · [APK ARM64 1012 e modelos](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557020/artifacts/16672560762) · [Barra de poderes](docs/BARRA_1009.md) · [Extensões opcionais](docs/EXTENSOES_1009.md) · [Captura da versão 1011 no emulador](docs/android/1011-jogo.jpg)

[Veículos redesenhados e capturas do Forge](packs/README.md) · [Baixar para Forge 1.15.2](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/JoJo-Frota-1.15.2.zip) · [Baixar para Astra](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/JoJo-Frota-Astra.zip)

Projeto de modificação pessoal do Starling 0.9.2 para Android ARM64, baseado em [Starling](https://github.com/starling-client/starling/tree/v0.9.2) e [Sunrise](https://github.com/sunrise-org/sunrise). Não é oficial.

## Alteração inicial
O importador local possui limites gerais de 256 MiB de entrada e 512 MiB de conteúdo descompactado, mas aplica restrições extras de 32 MiB de entrada e 64 MiB descompactados aos mods. O patch em `tools/patch_import.py` remove apenas essas duas restrições específicas. Mantém a leitura em blocos de 64 KiB, cancelamento, verificação de caminhos, limites gerais, validação do pacote e limites por arquivo. Não modifica o limite do catálogo remoto nem os limites dos pacotes de código nativo.

## Aplicação do patch de importação isolado
```sh
git clone --branch v0.9.2 --depth 1 https://github.com/starling-client/starling.git upstream
python3 tools/patch_import.py upstream
git -C upstream diff --check
git -C upstream diff
```

O script verifica o texto esperado e falha se a versão do código divergir. Ele também inclui um teste de regressão para conteúdo descompactado acima de 64 MiB. O código do upstream não está copiado neste repositório; ele é obtido separadamente.

## Status
- A branch `astra-universal-sdk` gera o APK de teste ARM64 com a V0.12 integrada. A compilação 1008 passou na verificação de assinatura. A validação em aparelho físico continua pendente.
- Os workflows de geometria e compilação são independentes. O teste do emulador usa um artefato de compilação identificado pelo número da execução.
- Antes de distribuir uma versão: publicar fonte completa correspondente, preservar avisos da licença, adotar identidade/ícone próprios e revisar serviços de login, atualização, telemetria e assinatura. Consulte a [licença original](https://github.com/starling-client/starling/blob/v0.9.2/LICENSE).
